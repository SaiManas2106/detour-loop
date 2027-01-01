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


def explain(question, active, selected, show, comparing=False):
    """Keep warnings separate from citations and use no relevance key."""
    check = assess(question, active, selected)
    if check.missing:
        show("Ask the operator · No matching detail in this draft for " + ", ".join(check.missing) + ".")
    for label in check.outside:
        show("Check more of the draft for " + label + ".")
        for line in check.cues[label]:
            show(line + "  " + active[line])
    if not check.cues:
        if comparing:
            show("Manual review · No matching detail rule. Verify every requested fact.")
        else:
            show("Manual review · No automated check applies. Verify every requested fact.")
    elif check.action == "review":
        show("Possible evidence · Verify the scope and wording for " + ", ".join(check.cues) + ".")
    return check


def condition_notes(result, active, show):
    """Return whether the editor needs to reconsider, without adding any source to their selection."""
    for k in result.contextual:
        show("Related text only · Keep checking the requested fact.")
        show(k + "  " + active[k])
    for k, labels in result.differences.items():
        show(k + " · Check " + ", ".join(labels) + " against the question.")
    if result.preferred is not None:
        show("Inspect " + result.preferred + " for the matching condition. Verify all other facts.")
    if result.compare is not None:
        if result.compare == result.original.compare:
            show("Both models favor another line. Compare it before citing.")
        show(result.compare + "  " + active[result.compare])
    if result.prompts:
        show("Check the proposed evidence for " + ", ".join(result.prompts) + ".")
    if result.compare is None and not result.prompts and not result.differences and not result.contextual:
        show("No clear alternative. The comparison cannot confirm an answer.")
    # Keep one existing confirmation, not a second prompt for a passage that cannot supply a missing fact.
    return (result.compare is not None or bool(result.prompts)) and result.original.action == "review"


def compare(verifier, question, active, selected, show, conditions=False):
    """Offer an advisory check. A model failure must not bypass a detail warning."""
    if verifier is None or not selected:
        return None
    try:
        original = verifier.check(question, active, selected)
        if conditions:
            from condition_review import review
            return condition_notes(review(question, active, original), active, show)
        hint = original.compare
        if hint is not None and (hint in selected or hint not in active):
            raise ValueError("Invalid comparison")
    except Exception:
        show("Comparison unavailable. Check the full draft manually.")
        return None
    if hint is None:
        show("No clear alternative. The comparison cannot confirm an answer.")
    else:
        show("Both models favor another line. Compare it before citing. Any missing facts still need checking.")
        show(hint + "  " + active[hint])
    return hint is not None


def present(verifier, question, active, selected, show, conditions=False, intent=False, booking=False, coverage=False):
    """Render a single advisory and preserve the ordinary detail check if scoring fails."""
    if not (intent or booking or coverage) or verifier is None or not selected:
        check = explain(question, active, selected, show, comparing=verifier is not None)
        return check, compare(verifier, question, active, selected, show, conditions)

    from tools.review_question import intent_notes, intent_view, missing_note
    try:
        advice, scoped, expanded = intent_view(question, active, selected, verifier.scores(question, active),
                                               booking=booking, coverage=coverage)
    except Exception:
        show("Comparison unavailable. Check the full draft manually.")
        return explain(question, active, selected, show), False

    check = advice.checks
    intent_notes(advice.request.kinds, {k: advice.matches.get(k, ()) for k in advice.visible}, advice.explained, show)
    if check.missing:
        show(missing_note(advice.request.kinds, check.missing))
    if check.outside:
        show("Check the additional lines for " + ", ".join(check.outside) + ".")
    for line in expanded:
        if line != scoped.compare:
            show(line + "  " + active[line])
    condition_notes(scoped, active, show)
    return check, (scoped.compare is not None or bool(scoped.prompts)) and check.action == "review"


def choices(book, key, lookup, read, show, verifier=None, conditions=False, intent=False, booking=False, coverage=False):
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
    # Only reuse an identical selection in this open question and this one version.
    # A rejected or changed snapshot can never pass the original citation token check.
    previous = tuple(first)
    last = present(verifier, question["query"], current, first, show, conditions, intent, booking, coverage)
    if view["cited"]:
        show("Prior citations · " + ", ".join(view["cited"]) + " · " + view["state"])
    while True:
        action = read("Cite line IDs separated by spaces, * for all active lines, Enter to leave unchanged > ").strip()
        if not action:
            return
        if action == "*":
            for line in sorted(active):
                show(line + "  " + docs[line]["text"])
            continue
        lines = action.split()
        if not set(lines) <= active or len(set(lines)) != len(lines):
            raise ValueError("Cite distinct current lines at this station")
        # A top result might be absent from the actual selection. Preserve the same
        # version token across the intervention so a concurrent withdrawal wins.
        if not (intent or booking or coverage) or tuple(lines) != previous:
            last = present(verifier, question["query"], current, lines, show, conditions, intent, booking, coverage)
            previous = tuple(lines)
        check, reconsider = last
        if reconsider:
            response = read("Type edit to choose again, Enter to keep these IDs, or defer to cancel > ").strip()
            if response == "edit":
                continue
            if response:
                show("Deferred. No citation changed.")
                return
        if check.action != "review":
            confirmation = read("Enter to defer, or type VERIFIED if you checked every detail yourself > ")
            if confirmation.strip() != "VERIFIED":
                show("Deferred. No citation changed.")
                return
        book.cite(key, lines, view["token"])
        show("Citations saved. The editor decides what to publish.")
        return


def session(book, lookup, read=input, show=print, verifier=None, conditions=False, intent=False, booking=False, coverage=False):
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
                choices(book, cmd, lookup, read, show, verifier=verifier, conditions=conditions,
                        intent=intent, booking=booking, coverage=coverage)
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
    comparison = parser.add_mutually_exclusive_group()
    comparison.add_argument("--semantic", action="store_true", help="Replay two local scorers on fictional drafts")
    comparison.add_argument("--models", type=Path, help="Compare the current draft with two installed CPU models")
    parser.add_argument("--conditions", action="store_true", help="Check trip conditions with saved scores or --models")
    parser.add_argument("--intent", action="store_true", help="Check requested facts and trip conditions")
    parser.add_argument("--coverage", action="store_true", help="Include booking and missing condition checks")
    parser.add_argument("--booking", action="store_true", help="Include local reservation and booking evidence checks")
    args = parser.parse_args()
    if args.booking or args.coverage:
        args.intent = True
    if args.intent:
        args.conditions = True
    if args.conditions and not args.models:
        args.semantic = True
    if args.live and args.semantic:
        parser.error("Use recorded comparisons only with recorded searches")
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
    verifier = None
    if args.models or args.semantic:
        from semantic_review import Verifier
        from tools.semantic_practice import Recorded
        try:
            verifier = Verifier.open(args.models) if args.models else Recorded()
            if args.conditions:
                print("Trip conditions · Check direction, service, time and access before saving.")
            print("Second opinion · " + ("Local CPU" if args.models else "Recorded scores") + " · Advice only")
        except Exception:
            print("Comparison unavailable. Continue with detail checks and manual review.")
    with ReviewBook(db, data["pools"], data["questions"], mode) as book:
        if verifier is None:
            session(book, lookup)
        else:
            session(book, lookup, verifier=verifier, conditions=args.conditions, intent=args.intent,
                    booking=args.booking, coverage=args.coverage)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("Closed without publishing.")
