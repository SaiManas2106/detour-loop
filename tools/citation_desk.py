"""An editor can cite lines, withdraw one and resume after quitting. No publishing."""
import argparse
import json
import os
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_search import gateway, rank, search
from citation_watch import ReviewBook, digest
from evidence_check import assess
from tools import citation_run


def explain(question, active, selected, show):
    """Keep warnings separate from citations and use no relevance key."""
    check = assess(question, active, selected)
    if check.missing:
        show("Ask the operator · No matching detail in this draft for " + ", ".join(check.missing) + ".")
    for label in check.outside:
        show("Check more of the draft for " + label + ".")
        for line in check.cues[label]:
            show(line + "  " + active[line])
    if not check.cues:
        show("Manual review · No automated check applies. Verify every requested fact.")
    elif check.action == "review":
        show("Possible evidence · Verify the scope and wording for " + ", ".join(check.cues) + ".")
    return check


def choices(book, key, lookup, read, show):
    question = book.questions[key]
    docs = book.pools[question["station"]][0]
    show(question["query"])
    try:
        origin, hits = book.retrieve(key, lookup)
    except (ValueError, gateway.GatewayError):
        show("Search unavailable. Check the full draft manually. No suggestions were saved.")
        hits = []
    view = book.view(key)
    active = set(view["available"])
    if hits:
        order = rank(hits, docs)
        show("Ranking " + origin + ". Results are suggestions. Verify the wording.")
        for label, keys in (("Text", order.text[:2]), ("Meaning", order.meaning[:2]),
                            ("Combined including ties", order.first_read)):
            show(label + " · " + ", ".join(i for i in keys if i in active))
    first = view["first_read"]
    for key_id in first:
        show(key_id + "  " + docs[key_id]["text"])
    current = {i: doc["text"] for i, doc in docs.items() if i in active}
    explain(question["query"], current, first, show)
    if view["cited"]:
        show("Prior citations · " + ", ".join(view["cited"]) + " · " + view["state"])
    while True:
        action = read("Cite line IDs separated by spaces, * for all active lines, Enter to leave unchanged > ").strip()
        if action != "*":
            break
        for line in sorted(active):
            show(line + "  " + docs[line]["text"])
    if action:
        lines = action.split()
        if not set(lines) <= active or len(set(lines)) != len(lines):
            raise ValueError("Cite distinct current lines at this station")
        # A top result might be absent from the actual selection. Preserve the same
        # version token across the intervention so a concurrent withdrawal wins.
        check = explain(question["query"], current, lines, show)
        if check.action != "review":
            confirmation = read("Enter to defer, or type VERIFIED if you checked every detail yourself > ")
            if confirmation.strip() != "VERIFIED":
                show("Deferred. No citation changed.")
                return
        book.cite(key, lines, view["token"])
        show("Citations saved. The editor decides what to publish.")


def session(book, lookup, read=input, show=print):
    show("Fictional practice station drafts · No live travel information")
    while True:
        outstanding = book.pending()
        show("\nCheck again · " + (", ".join(outstanding) or "none"))
        for key, q in book.questions.items():
            state = book.view(key)
            show(f'{key} [{state["state"]}] {q["query"]}')
        try:
            cmd = read("Question ID, withdraw ID, restore ID, or quit > ").strip()
            if cmd == "quit":
                return
            if cmd in book.questions:
                choices(book, cmd, lookup, read, show)
                continue
            parts = cmd.split()
            if len(parts) != 2 or parts[0] not in ("withdraw", "restore"):
                show("Choose a question or a draft line ID.")
                continue
            verb, line = parts
            version = book.source_version(line)
            if read("Apply this change to your private copy only? [y/N] ").strip().lower() == "y":
                changed = book.event(uuid.uuid4().hex, line, version, verb == "restore")
                show("New checks · " + (", ".join(changed) or "none"))
        except ValueError as exc:
            show(str(exc))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--live", action="store_true", help="Private Sprite only. Search each opened question once.")
    options.add_argument("--shift", metavar="STATION", help="Open six saved questions at one station, e.g. maverick")
    parser.add_argument("--book", type=Path, help="Local SQLite path for this edition")
    args = parser.parse_args()
    if args.live:
        if os.getenv("DETOUR_PINECONE") != "hybrid":
            parser.error("Private hybrid connector required")
        data = json.loads(citation_run.BUNDLE.read_bytes())
        citation_run.check(digest(data) == citation_run.INPUT)
        lookup = search
        mode = "sprite"
    elif args.shift:
        from hashlib import sha256
        from tools import shift_capture
        from tools.shift_demo import RECEIPT
        data = shift_capture.prepare()
        if args.shift not in data["pools"]:
            parser.error("Choose " + ", ".join(sorted(data["pools"])))
        data["pools"] = {args.shift: data["pools"][args.shift]}
        data["questions"] = {k: row for k, row in data["questions"].items() if row["station"] == args.shift}
        raw = (ROOT / "data/shift-run.json").read_bytes().replace(b"\r\n", b"\n")
        citation_run.check(sha256(raw).hexdigest() == RECEIPT)
        saved = json.loads(raw)["collect"]

        def lookup(q, *_):
            return saved[q["id"]]

        mode = "recorded"
    else:
        data, saved = citation_run.inputs()

        def lookup(q, *_):
            return saved[q["id"]]

        mode = "recorded"
    edition = "shift-" + args.shift if args.shift else mode
    db = args.book or ROOT / ".state" / ("citations-" + edition + ".sqlite")
    db.parent.mkdir(exist_ok=True, parents=True)
    print("Pinecone · " + ("Private connector" if args.live else "Recorded results · Offline"))
    with ReviewBook(db, data["pools"], data["questions"], mode) as book:
        session(book, lookup)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("Closed without publishing.")
