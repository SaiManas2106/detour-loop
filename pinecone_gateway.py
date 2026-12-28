"""Retrieve candidate editor drafts via the Sprites 2 Pinecone connector.

The public application only calls search. Setup actions require a private CLI.
No API key, direct provider host, shell, proxy, redirect or network fallback.
"""

import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

INDEX = "detour-loop-bulletins-v1"
NAMESPACE = "bulletins"
DOCS = f"/indexes/{INDEX}/namespaces/{NAMESPACE}/documents"
VERSION = "2026-10"
MODEL = "llama-text-embed-v2"
STATIONS = ("maverick", "quincy-adams", "assembly", "chinatown", "wonderland")
BULLETINS = Path(__file__).resolve().parent / "data" / "bulletins.json"
DEPLOYMENT = {"deployment_type": "managed", "cloud": "aws", "region": "us-east-1"}


class GatewayError(RuntimeError):
    """Sanitized failure. An unavailable search must never imply clearance."""


class _InterruptedRead(GatewayError):
    """An early transport interruption on a read-only document search."""


class _Forbidden(GatewayError):
    pass


def _mode() -> str:
    mode = os.getenv("DETOUR_PINECONE", "")
    if mode not in ("bm25", "hybrid"):
        raise GatewayError("Pinecone search is disabled or misconfigured.")
    return mode


def _discover() -> str:
    _mode()
    try:
        proc = subprocess.run(
            ["sprite-env", "connectors", "find", "pinecone"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            check=True, timeout=4,
        )
        info = json.loads(proc.stdout)
        if info["match"] == "connected" and len(info.get("candidates") or []) <= 1:
            url = info["connector"]["gateway_base_url"]
            match = re.fullmatch(
                r"http://sprite\.internal(/v1/gateway/pinecone/[A-Za-z0-9_-]+)/?", url
            )
            if match:
                return match[1]
    except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError):
        pass
    raise GatewayError("A single connected Sprites 2 Pinecone gateway is required.")


def is_configured() -> bool:
    """True for an enabled, connected gateway. Use verify to test the index."""
    try:
        _discover()
    except GatewayError:
        return False
    return True


def _request(path: str, payload: dict | None = None) -> dict:
    prefix = _discover()
    conn = http.client.HTTPConnection("sprite.internal", timeout=8)
    headers = {"Content-Type": "application/json", "X-Pinecone-Api-Version": VERSION}
    body = None if payload is None else json.dumps(payload).encode()
    try:
        conn.request("GET" if body is None else "POST", prefix + path, body, headers)
        response = conn.getresponse()
        if response.status == 403:
            raise _Forbidden("Connector or provider refused the request (403).")
        if response.status not in (200, 201, 202):
            raise GatewayError(f"Connector request failed (HTTP {response.status}).")
        raw = response.read(256 * 1024 + 1)
        if len(raw) > 256 * 1024:
            raise GatewayError("Oversized gateway response.")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise GatewayError("Unexpected gateway response.")
        return data
    except (ConnectionError, http.client.IncompleteRead):
        if path == DOCS + "/search":
            raise _InterruptedRead("Document search connection interrupted.") from None
        raise GatewayError("Connector unavailable or invalid response.") from None
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        raise GatewayError("Connector unavailable or invalid response.") from None
    finally:
        conn.close()


def _corpus() -> tuple[dict, str]:
    # Pin a search to exactly this draft set. Stale rows from an older upsert,
    # incident revisions, reviewer decisions and evaluation labels are excluded.
    try:
        rows = json.loads(BULLETINS.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        raise GatewayError("Cannot read the editor drafts.") from None
    if not isinstance(rows, list) or not 1 <= len(rows) <= 64:
        raise GatewayError("Expected 1 to 64 editor drafts.")
    drafts = {}
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {"id", "station", "text"}
                or not isinstance(row["id"], str)
                or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}", row["id"])
                or row["id"] in drafts or row["station"] not in STATIONS
                or not isinstance(row["text"], str) or not row["text"].strip()
                or len(row["text"]) > 1500):
            raise GatewayError("Invalid editor draft or duplicate identifier.")
        drafts[row["id"]] = row
    canonical = json.dumps(drafts, sort_keys=True, separators=(",", ":")).encode()
    return drafts, "editor-" + hashlib.sha256(canonical).hexdigest()


def _rank(clause) -> int | None:
    if clause is None:
        return None
    rank = clause.get("rank") if isinstance(clause, dict) else None
    if type(rank) is not int or rank < 1:
        raise GatewayError("Invalid ranking evidence.")
    return rank


def search(query: str, station: str, limit: int = 8) -> list[dict]:
    """Return candidate IDs and their ranks. No provider text reaches the UI."""
    hybrid = _mode() == "hybrid"
    if (station not in STATIONS or type(limit) is not int or not 1 <= limit <= 64
            or not isinstance(query, str) or not query.strip() or len(query) > 2048):
        raise GatewayError("Invalid search parameters.")
    drafts, source = _corpus()
    # Only retry a dropped connection on the original read-only search.
    # Do not retry status codes, quota refusals, timeouts, invalid data or writes.
    started = time.monotonic()
    try:
        return _rank_documents(query, station, limit, drafts, source, hybrid)
    except _InterruptedRead:
        if time.monotonic() - started > 1.0:
            raise
        time.sleep(0.2)
        return _rank_documents(query, station, limit, drafts, source, hybrid)


def _rank_documents(query, station, limit, drafts, source, hybrid):
    """Use only with locally validated, versioned draft collections."""
    clauses = [{"type": "text", "fields": ["text"], "query": query}]
    payload = {
        "filter": {"station": {"$eq": station}, "source": {"$eq": source}},
        "score_by": clauses,
        "include_fields": ["source", "station", "text"],
        "top_k": limit,
    }
    if hybrid:
        clauses.append({"type": "embed", "fields": ["text"], "query": query})
        payload["fusion"] = {"type": "rrf", "include_scores": True, "window": 64}
    result = _request(DOCS + "/search", payload)
    matches = result.get("matches")
    if (not isinstance(matches, list) or len(matches) > limit
            or result.get("namespace", NAMESPACE) != NAMESPACE):
        raise GatewayError("Invalid search results.")
    candidates = []
    seen = set()
    for hit in matches:
        if not isinstance(hit, dict):
            raise GatewayError("Unexpected search result.")
        key, score = hit.get("_id"), hit.get("_score")
        if (not isinstance(key, str) or key in seen or key not in drafts
                or hit.get("source") != source or hit.get("station") != station
                or drafts[key]["station"] != station or hit.get("text") != drafts[key]["text"]
                or type(score) not in (int, float) or not -1e100 < score < 1e100):
            raise GatewayError("Search result failed the editor corpus check.")
        seen.add(key)
        candidate = {"id": key, "score": score}
        if hybrid:
            scores = hit.get("_clauses")
            if not isinstance(scores, list) or len(scores) != 2 or not any(scores):
                raise GatewayError("Missing hybrid ranking evidence.")
            candidate["ranks"] = {"bm25": _rank(scores[0]), "semantic": _rank(scores[1])}
        candidates.append(candidate)
    return candidates


def _check_index() -> None:
    index = _request("/indexes/" + INDEX)
    try:
        fields = index["schema"]["fields"]
        field = fields["text"]
        embed = field.get("embed")
        if (index["name"] == INDEX and index["status"]["ready"] is True
                and all(index["deployment"][k] == v for k, v in DEPLOYMENT.items())
                and index["read_capacity"]["mode"] == "OnDemand"
                and set(fields) == {"text"} and field["type"] == "string"
                and isinstance(field.get("full_text_search"), dict)
                and not field.get("sparse_embed") and field.get("store_text", True)
                and ((embed is None and _mode() == "bm25")
                     or (_mode() == "hybrid" and isinstance(embed, dict)
                         and embed.get("model") == MODEL))):
            return
    except (KeyError, TypeError, AttributeError):
        pass
    raise GatewayError("Index is not ready or does not match the expected schema.")


def _create() -> dict:
    listing = _request("/indexes")
    indexes = listing.get("indexes")
    if not isinstance(indexes, list) or listing.get("incompatible_indexes"):
        raise GatewayError("Could not verify an isolated Starter project.")
    if indexes:
        if len(indexes) != 1 or not isinstance(indexes[0], dict) or indexes[0].get("name") != INDEX:
            raise GatewayError("Use a dedicated project with no other indexes.")
        _check_index()
        return {"index": "already ready"}
    field = {"type": "string", "full_text_search": {}}
    if _mode() == "hybrid":
        field["embed"] = {"model": MODEL, "dimension": 512}
    _request("/indexes", {
        "name": INDEX, "deployment": DEPLOYMENT,
        "schema": {"fields": {"text": field}}, "read_capacity": {"mode": "OnDemand"},
    })
    return {"index": "creation requested", "next": "Wait for readiness before seeding."}


def _seed() -> dict:
    drafts, source = _corpus()
    _check_index()
    docs = [{"_id": k, "source": source, "station": d["station"], "text": d["text"]}
            for k, d in drafts.items()]
    result = _request(DOCS + "/upsert", {"documents": docs})
    if type(result.get("upserted_count")) is not int or result["upserted_count"] != len(docs):
        raise GatewayError("Draft count was not confirmed.")
    return {"accepted": len(docs), "next": "Allow indexing time, then verify."}


def _verify() -> dict:
    # Exercise search itself after revoking setup paths. A connected flag or
    # index listing is insufficient evidence of an operational connector.
    drafts, _ = _corpus()
    checks = []
    for station in sorted({d["station"] for d in drafts.values()}):
        draft = next(d for d in drafts.values() if d["station"] == station)
        matches = search(draft["text"], station)
        hit = next((h for h in matches if h["id"] == draft["id"]), None)
        if not hit:
            raise GatewayError("Known draft missing. Check indexing and the active corpus.")
        checks.append({"station": station, **hit})
    return {"mode": _mode(), "known_draft_checks": checks}


def _probe() -> dict:
    _verify()
    try:
        _request("/indexes")
    except _Forbidden:
        return {"search": "ok", "index_list": "refused (403)"}
    raise GatewayError("Index listing is still allowed. Restrict the connector policy.")


def main(argv=None) -> int:
    actions = {"create": _create, "seed": _seed, "verify": _verify, "probe": _probe}
    parser = argparse.ArgumentParser(description="Private Sprite connector checks.")
    parser.add_argument("action", choices=actions)
    parser.add_argument("--confirm", action="store_true", help="Confirm an authorized Starter write.")
    args = parser.parse_args(argv)
    if args.action in {"create", "seed"} and not args.confirm:
        parser.error("Confirm the isolated Starter project and authorized write with --confirm.")
    try:
        _mode()
        print(json.dumps(actions[args.action]()))
    except GatewayError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
