"""Run one citation withdrawal across two processes. Offline unless --live is explicit."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_search import search, rank
from citation_watch import ReviewBook, digest

BUNDLE = ROOT / "artifacts" / "citation-inputs.json"
INPUT = "f31715f66c9133b9c4ab16cd06f3dc2362ac5e4882b3a983fccfbe40584bccaa"
IDS = ("pierQ01", "pierQ05", "pierQ07", "forgeR01", "pierR02")


def check(ok):
    if not ok:
        raise ValueError("Check the station draft, evidence and review transitions")


def inputs():
    from tools.citation_audit import material
    pools, questions, hits, _, _ = material()
    draft = dict(pools={s: pools[s] for s in ("pier", "forge")}, questions={k: questions[k] for k in IDS})
    check(digest(draft) == INPUT)
    return draft, {k: hits[k] for k in IDS}


def run_step(stage, path, live):
    if live:
        bundle = json.loads(BUNDLE.read_bytes())
        check(digest(bundle) == INPUT)
        lookup = search
    else:
        bundle, captures = inputs()

        def lookup(q, *_):
            return captures[q["id"]]

    pools, questions = bundle["pools"], bundle["questions"]
    check(set(questions) == set(IDS))
    with ReviewBook(path, pools, questions, "sprite" if live else "recorded") as book:
        if stage == "collect":
            evidence = {}
            for key in IDS:
                origin, hits = book.retrieve(key, lookup)
                check(origin == "loaded")
                r = rank(hits, pools[questions[key]["station"]][0])
                evidence[key] = dict(text=r.text[:2], meaning=r.meaning[:2], hybrid=r.combined[:2],
                                     shown=r.first_read, count=len(hits), digest=digest(hits))
            # Scripted editor choices are separate from discovery. No relevance key is
            # sent to search. Nothing in the draft gives the width of the passenger lift.
            for k, ids in (("pierQ07", ["pier07", "pier08"]), ("pierR02", ["pier07", "pier08"]),
                           ("pierQ01", ["pier04"]), ("forgeR01", ["forge01", "forge03"])):
                book.cite(k, ids, book.view(k)["token"])
            return dict(evidence=evidence, scripted_citations=4)

        def no_search(*_):
            raise ValueError("Restart attempted to query again")

        before = {k: book.view(k) for k in IDS}
        for k in IDS:
            result, _ = book.retrieve(k, no_search)
            check(result == "reused")
        affected = book.event("remove-ferry", "pier07", 0, False)
        check(affected == ["pierQ07", "pierR02"] and book.pending() == {k: ["pier07"] for k in affected})
        check(not book.event("remove-ferry", "pier07", 0, False))
        blocked = 0
        for key in affected:
            view = book.view(key)
            check("pier07" not in view["available"] and "pier07" not in view["first_read"])
            try:
                book.cite(key, ["pier08"], before[key]["token"])
            except ValueError as exc:
                check(str(exc) == "Stale review")
                blocked += 1
        check(blocked == 2 and book.view("pierQ05")["state"] == "open")
        for key in ("pierQ01", "forgeR01"):
            view = book.view(key)
            check(view["state"] == "cited" and view["revision"] == before[key]["revision"])
        book.event("restore-ferry", "pier07", 1, True)
        check(book.pending() == {k: [] for k in affected})
        return dict(reused=len(before), reopened=affected, stale_refused=blocked,
                    duplicate_reminders=0, unrelated_citations_retained=2, unanswered=["pierQ05"],
                    still_open_after_restore=sorted(book.pending()))


def exercise(live=False):
    """Use a fresh private directory and actually exit before resuming the book."""
    mode = "sprite" if live else "recorded"
    if live and os.getenv("DETOUR_PINECONE") != "hybrid":
        raise ValueError("Private hybrid connector required")
    report = dict(mode=mode, input_digest=INPUT)
    with tempfile.TemporaryDirectory(prefix="citations-") as work:
        for stage in ("collect", "resume"):
            env = dict(os.environ, DETOUR_PINECONE="hybrid" if live and stage == "collect" else "")
            command = [sys.executable, "-B", str(Path(__file__).resolve()), "--stage", stage,
                       "--book", str(Path(work) / "private.sqlite")]
            if live:
                command.append("--live")
            result = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL,
                                    capture_output=True, timeout=60, env=env)
            if result.returncode:
                raise ValueError("Private review stopped at " + stage + ". No automatic retry.")
            report.update(json.loads(result.stdout))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--live", action="store_true", help="Five private connector searches on a Sprite")
    modes.add_argument("--prepare", action="store_true", help="Write only fixed public inputs for the private run")
    parser.add_argument("--stage", choices=("collect", "resume"), help=argparse.SUPPRESS)
    parser.add_argument("--book", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.prepare:
        bundle, _ = inputs()
        BUNDLE.parent.mkdir(exist_ok=True)
        BUNDLE.write_text(json.dumps(bundle, sort_keys=True), encoding="utf-8")
        print("24 public lines, five fixed questions, no relevance labels")
        return
    if args.stage:
        check(args.book is not None)
        data = run_step(args.stage, args.book, args.live)
    else:
        data = exercise(args.live)
    print(json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    main()
