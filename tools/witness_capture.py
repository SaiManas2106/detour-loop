"""Bounded input-only Pinecone comparison. Never load the local scoring key."""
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

PIN = "2e8319d3ce85a7715858046807b40b9b8e159f8808fe31f6d0ffbdb658b4cc11"
BUNDLE = ROOT / "artifacts/witness-inputs.json"


def prepare():
    from tools.shift_capture import prepare as original
    from evidence_chain import separate
    data = original()
    questions = {}
    raw = json.loads((ROOT / "data/witness-questions.json").read_bytes())
    for q in raw:
        key = q["id"]
        questions[key] = q
        parts = separate(q["query"]).parts
        require(len(parts) == 2, "Unrecognized question " + key)
        for i, part in enumerate(parts, 1):
            name = f"{key}.{i}"
            questions[name] = dict(q, id=name, query=part)
    return validate(dict(pools=data["pools"], questions=questions))


def validate(bundle):
    require(digest(bundle) == PIN and len(bundle["questions"]) == 60, "Unexpected input edition")
    return bundle


def collect(path, bundle, mode, provider):
    validate(bundle)
    require(not path.exists(), "Use a fresh review book")
    hits = {}
    with FactDesk(path, mode=mode, **bundle) as desk:
        for key in sorted(bundle["questions"]):
            origin, found = desk.retrieve(key, provider)
            require(origin == "loaded", "Unexpected cache hit")
            hits[key] = found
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
        views = {k: desk.review(k) for k in desk.groups}
        require(len(views) == 20 and all(v["status"] == "open" and v["comparison"]
                                       for v in views.values()), "Retrieval changed review state")
        return dict(reused=len(hits), ranking_digest=digest(hits),
                    comparison_digest=digest({k: v["comparison"] for k, v in views.items()}))


def live():
    require(os.getenv("DETOUR_PINECONE") == "hybrid", "Private connector required")
    result = dict(inputs=PIN)
    with tempfile.TemporaryDirectory(prefix="desk-") as work:
        for stage in ("collect", "resume"):
            env = dict(os.environ, DETOUR_PINECONE="hybrid" if stage == "collect" else "")
            command = [sys.executable, "-B", str(Path(__file__).resolve()), "--live",
                       "--stage", stage, "--book", str(Path(work) / "facts.sqlite")]
            p = subprocess.run(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=520)
            require(p.returncode == 0, "Stopped during " + stage + ". Do not retry.")
            result[stage] = json.loads(p.stdout)
        require(digest(result["collect"]) == result["resume"]["ranking_digest"], "Changed on resume")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--prepare", action="store_true")
    modes.add_argument("--live", action="store_true", help="Private, separately approved 60 searches only")
    parser.add_argument("--stage", choices=("collect", "resume"), help=argparse.SUPPRESS)
    parser.add_argument("--book", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.prepare:
        BUNDLE.parent.mkdir(exist_ok=True, parents=True)
        BUNDLE.write_text(json.dumps(prepare(), sort_keys=True), encoding="utf-8")
        print("Prepared 20 questions and 40 component facts offline.")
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
