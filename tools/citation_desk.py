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
from tools import citation_run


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
    if view["cited"]:
        show("Prior citations · " + ", ".join(view["cited"]) + " · " + view["state"])
    while True:
        action = read("Cite line IDs separated by spaces, * for all active lines, Enter to leave unchanged > ").strip()
        if action != "*":
            break
        for line in sorted(active):
            show(line + "  " + docs[line]["text"])
    if action:
        book.cite(key, action.split(), view["token"])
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
    parser.add_argument("--live", action="store_true", help="Private Sprite only. Search each opened question once.")
    parser.add_argument("--book", type=Path, help="Local SQLite path for this edition")
    args = parser.parse_args()
    if args.live:
        if os.getenv("DETOUR_PINECONE") != "hybrid":
            parser.error("Private hybrid connector required")
        data = json.loads(citation_run.BUNDLE.read_bytes())
        citation_run.check(digest(data) == citation_run.INPUT)
        lookup = search
        mode = "sprite"
    else:
        data, saved = citation_run.inputs()

        def lookup(q, *_):
            return saved[q["id"]]

        mode = "recorded"
    db = args.book or ROOT / ".state" / ("citations-" + mode + ".sqlite")
    db.parent.mkdir(exist_ok=True, parents=True)
    print("Pinecone · " + ("Private connector" if args.live else "Recorded results · Offline"))
    with ReviewBook(db, data["pools"], data["questions"], mode) as book:
        session(book, lookup)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("Closed without publishing.")
