"""An input-only Sprite run. Never send relevance labels, review actions or draft queries from visitors."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pinecone_gateway as gateway
from citation_watch import ReviewBook, digest

PIN = "41d8a19c767534efb28c9dbd0e81c06fc6524f3aa9eda726dfa06c9a15e00d2a"
BUNDLE = ROOT / "artifacts" / "shift-inputs.json"
# These are fictional places the editor reused the draft. They never enter retrieval or scoring.
USES = {"poster": ("Entrance poster", ["m01", "m02"]),
        "phone": ("Access helpline", ["m01", "m05"]),
        "bus": ("Bus transfer card", ["m03"]),
        "safety": ("Platform reminder", ["m04", "m02"])}
EVENTS = ("m01", "m03", "m05", "m02", "m04", "m06")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(bundle):
    require(digest(bundle) == PIN and len(bundle["questions"]) == 60, "Unexpected question or edition")
    require(all(set(q) == {"station", "id", "query"} for q in bundle["questions"].values()),
            "Only public search inputs may reach the gateway")
    return bundle


def prepare():
    # Build locally. Only the public station drafts and the new question file are exported.
    from tools import followup
    pools, _ = followup.groups()
    corpus, source = gateway._corpus()
    pools["maverick"] = ({k: d for k, d in corpus.items() if d["station"] == "maverick"}, source)
    questions = json.loads((ROOT / "data/shift-questions.json").read_bytes())
    require(len(questions) == 60, "Expected 60 questions")
    return validate(dict(pools=pools, questions={q["id"]: q for q in questions}))


def open_book(path, data, mode):
    tasks = dict(data["questions"])
    tasks.update({key: dict(id=key, station="maverick", query=name) for key, (name, _) in USES.items()})
    return ReviewBook(path, data["pools"], tasks, mode)


def lookup(q, pool, source):
    require(gateway._mode() == "hybrid", "Only the private hybrid connector is supported")
    # Use the same one-request adapter on both published editions. No automatic retries.
    return gateway._rank_documents(q["query"], q["station"], len(pool), pool, source, True)


def collect(path, bundle, mode, provider):
    validate(bundle)
    require(not path.exists(), "Use a fresh private book")
    hits = {}
    with open_book(path, bundle, mode) as book:
        for key in sorted(bundle["questions"]):
            origin, found = book.retrieve(key, provider)
            require(origin == "loaded", "Unexpected cache hit")
            hits[key] = found
        # The four reuse decisions take place only after all searches are complete.
        for key, (_, ids) in USES.items():
            book.cite(key, ids, book.view(key)["token"])
    return hits


def resume(path, bundle, mode):
    """Cold process. Inspect actual citations, even with no search service."""
    validate(bundle)
    require(path.is_file(), "No book to resume")

    def denied(*_):
        raise ValueError("A resumed view attempted a new search")

    hits, trials = {}, {}
    with open_book(path, bundle, mode) as book:
        for key in sorted(bundle["questions"]):
            kind, found = book.retrieve(key, denied)
            require(kind == "reused", "Unexpected lookup")
            hits[key] = found
        original = {key: book.view(key) for key in USES}
        require(all(v["state"] == "cited" and v["cited"] == sorted(USES[k][1])
                    for k, v in original.items()), "Missing saved citations")
    for line in EVENTS:
        # Independent what-if exercises, all starting from the same saved book.
        copy = path.with_name(line + ".sqlite")
        shutil.copyfile(path, copy)
        with open_book(copy, bundle, mode) as book:
            actual = book.event("withdraw", line, 0, False)
            require(actual == sorted(k for k, (_, ids) in USES.items() if line in ids), "Wrong dependency set")
            require(not book.event("withdraw", line, 0, False), "Duplicate event reopened the same answer")
            blocked = []
            for key, snapshot in original.items():
                current = book.view(key)
                if key not in actual:
                    require(current["state"] == "cited" and current["revision"] == snapshot["revision"],
                            "Unrelated citation disturbed")
                    continue
                try:
                    book.cite(key, snapshot["cited"], snapshot["token"])
                except ValueError as exc:
                    require(str(exc) == "Stale review", "Wrong reason for blocking save")
                    blocked.append(key)
            require(sorted(blocked) == actual, "Old confirmation accepted")
            require(all(line not in book.view(k)["first_read"] for k, q in bundle["questions"].items()
                        if q["station"] == "maverick"), "Withdrawn evidence still visible")
            book.event("restore", line, 1, True)
            require(book.pending() == {k: [] for k in actual}, "Restoration cleared an open review")
            trials[line] = dict(reopened=actual, stale=len(blocked), after_restore=sorted(book.pending()))
    return dict(reused=len(hits), ranking_digest=digest(hits), trials=trials)


def worker(path, stage):
    data = validate(json.loads(BUNDLE.read_bytes()))
    if stage == "collect":
        return collect(path, data, "sprite", lookup)
    require(not os.getenv("DETOUR_PINECONE"), "Disable search on resume")
    return resume(path, data, "sprite")


def live():
    require(os.getenv("DETOUR_PINECONE") == "hybrid", "Private connector required")
    with tempfile.TemporaryDirectory(prefix="station-book-") as work:
        result = {"inputs": PIN}
        for stage in ("collect", "resume"):
            env = dict(os.environ, DETOUR_PINECONE="hybrid" if stage == "collect" else "")
            command = [sys.executable, "-B", str(Path(__file__).resolve()), "--live",
                       "--stage", stage, "--book", str(Path(work) / "station.sqlite")]
            p = subprocess.run(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=160)
            require(p.returncode == 0, "Stopped during " + stage + ". Do not retry.")
            result[stage] = json.loads(p.stdout)
        require(digest(result["collect"]) == result["resume"]["ranking_digest"], "Changed result on restart")
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--prepare", action="store_true")
    modes.add_argument("--live", action="store_true", help="Requires explicit approval for 60 searches")
    parser.add_argument("--stage", choices=("collect", "resume"), help=argparse.SUPPRESS)
    parser.add_argument("--book", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.prepare:
        bundle = prepare()
        BUNDLE.parent.mkdir(exist_ok=True, parents=True)
        BUNDLE.write_text(json.dumps(bundle, sort_keys=True), encoding="utf-8")
        print("Pinned 60 unlabeled questions and 114 fictional lines. No requests sent.")
    else:
        print(json.dumps(worker(args.book, args.stage) if args.stage else live(), sort_keys=True))
