"""Paired retrieval and partial invalidation on a fixed fictional station edition."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_watch import digest
from fact_desk import FactDesk
from tools.shift_capture import lookup, require

PIN = "3e40cc7ec203e73fee497dc2fe37faf9356d54a3f2432e46267325ac00ffb289"
BUNDLE = ROOT / "artifacts" / "desk-inputs.json"
# Scripted citations, entered only after retrieval. Never labels for the search.
SCRIPT = {"N49.1": "m01", "N49.2": "m06", "N53.1": "m01", "N53.2": "m04"}


def validate(bundle):
    require(digest(bundle) == PIN and len(bundle["questions"]) == 12, "Unexpected input edition")
    return bundle


def prepare():
    from tools.shift_capture import prepare as original
    from evidence_chain import separate
    data = original()
    questions, pools = {}, {}
    for parent in ("N01", "N04", "N49", "N53"):
        q = questions[parent] = data["questions"][parent]
        pools[q["station"]] = data["pools"][q["station"]]
        for n, part in enumerate(separate(q["query"]).parts, 1):
            key = f"{parent}.{n}"
            questions[key] = dict(q, id=key, query=part)
    return validate(dict(questions=questions, pools=pools))


def collect(path, bundle, mode, provider):
    validate(bundle)
    require(not path.exists(), "Use a fresh review book")
    hits = {}
    with FactDesk(path, mode=mode, **bundle) as desk:
        for key in sorted(bundle["questions"]):
            origin, found = desk.retrieve(key, provider)
            require(origin == "loaded", "Unexpected cache hit")
            hits[key] = found
        for key, line in SCRIPT.items():
            desk.cite(key, [line], desk.view(key)["token"])
    return hits


def resume(path, bundle, mode):
    validate(bundle)
    require(path.is_file(), "Missing saved book")

    def denied(*_):
        raise ValueError("Unexpected search on resume")

    with FactDesk(path, mode=mode, **bundle) as desk:
        hits = {}
        for key in sorted(bundle["questions"]):
            origin, found = desk.retrieve(key, denied)
            require(origin == "reused", "Unexpected fresh result")
            hits[key] = found
        parents = ("N49", "N53")
        before = {p: desk.review(p) for p in parents}
        require(all(v["status"] == "complete" for v in before.values()), "Missing saved decisions")
        cited = {row["id"]: row for v in before.values() for row in v["facts"]}
        require({k: r["evidence"] for k, r in cited.items()} == {k: [v] for k, v in SCRIPT.items()},
                "Wrong citations")
        reopened = desk.event("withdraw", "m01", 0, False)
        require(not desk.event("withdraw", "m01", 0, False), "Event replay caused duplicate work")
        retained, blocked = {}, []
        for parent in parents:
            review = desk.review(parent)
            require(review["status"] == "recheck", "Incomplete answer still marked complete")
            for row in [review["whole"], *review["facts"]]:
                require(all("m01" not in v for v in row["order"].values()), "Stale search result")
            for row in review["facts"]:
                key = row["id"]
                if row["evidence"]:
                    retained[key] = row["evidence"]
                    continue
                try:
                    desk.cite(key, ["m02"], cited[key]["token"])
                except ValueError as exc:
                    require(str(exc) == "Stale review", "Wrong reason for rejection")
                    blocked.append(key)
        require(reopened == blocked == ["N49.1", "N53.1"] and
                retained == {"N49.2": ["m06"], "N53.2": ["m04"]}, "Wrong recheck scope")
        desk.event("restore", "m01", 1, True)
        require(desk.pending() == {k: [] for k in reopened}, "Restoration cleared an open review")
        for p in parents:
            v = desk.review(p)
            require(v["status"] == "recheck" and not v["facts"][0]["evidence"], "Silent reapproval")
        return dict(reused=len(hits), ranking_digest=digest(hits), reopened=reopened,
                    retained=retained, blocked=blocked, after_restore=sorted(desk.pending()))


def live():
    require(os.getenv("DETOUR_PINECONE") == "hybrid", "Private connector required")
    result = dict(inputs=PIN)
    with tempfile.TemporaryDirectory(prefix="desk-") as work:
        for stage in ("collect", "resume"):
            env = dict(os.environ, DETOUR_PINECONE="hybrid" if stage == "collect" else "")
            command = [sys.executable, "-B", str(Path(__file__).resolve()), "--live",
                       "--stage", stage, "--book", str(Path(work) / "facts.sqlite")]
            p = subprocess.run(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=150)
            require(p.returncode == 0, "Stopped during " + stage + ". Do not retry.")
            result[stage] = json.loads(p.stdout)
        require(digest(result["collect"]) == result["resume"]["ranking_digest"], "Changed on resume")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--prepare", action="store_true")
    modes.add_argument("--live", action="store_true", help="Private, separately approved 12 searches only")
    parser.add_argument("--stage", choices=("collect", "resume"), help=argparse.SUPPRESS)
    parser.add_argument("--book", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.prepare:
        BUNDLE.parent.mkdir(exist_ok=True, parents=True)
        BUNDLE.write_text(json.dumps(prepare(), sort_keys=True), encoding="utf-8")
        print("Prepared four questions and eight component facts offline.")
    elif not args.stage:
        print(json.dumps(live(), sort_keys=True))
    else:
        bundle = validate(json.loads(BUNDLE.read_bytes()))
        if args.stage == "collect":
            output = collect(args.book, bundle, "sprite", lookup)
        else:
            require(not os.getenv("DETOUR_PINECONE"), "Disable search on resume")
            output = resume(args.book, bundle, "sprite")
        print(json.dumps(output, sort_keys=True))
