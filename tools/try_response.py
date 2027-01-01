"""Compare a booking review and the frozen response reader without changing the saved draft."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from semantic_review import Verifier
from tools import review_question as editor
from response_review import expand

DEMO = "61e9889fcd6d5e29328170b43dd17263f763b5f08c9aead5bf5275cac535a39a"
CASES = ("arrival", "window", "print", "adult", "sunday")


def example(case):
    data = editor.locked("response-demo", DEMO)[case]
    return data["question"], data["lines"], data["selected"], data["scores"]


def compare(question, lines, chosen, scores):
    before, scoped, extra = editor.intent_view(question, lines, chosen, scores, booking=True)
    after = expand(before, question, lines, scores)
    if after.visible != before.visible or after.scoped != before.scoped:
        raise ValueError("Source context changed")
    result = editor.intent_result(before, scoped, extra)
    # Only return fixed descriptions and source IDs. Keep all earlier warnings inspectable.
    finding = None
    if after is not before:
        finding = after.checks.missing[0] if after.paired else after.request.form
    return dict(booking=result, booking_warning=before.paired, response_warning=after.paired,
                finding=finding, selected=after.scoped.original.selected, visible=after.visible,
                manual_review_required=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=CASES, help="Fictional practice with recorded local scores")
    source.add_argument("--stdin", action="store_true", help="Read one private draft and return review fields only")
    parser.add_argument("--models", type=Path, help="Installed CPU models for new text or a local rerun")
    parser.add_argument("--select", nargs="+", help="Select other line IDs for the practice question")
    args = parser.parse_args()
    if args.stdin and (not args.models or args.select):
        parser.error("Provide --models and choose any selection inside the JSON.")
    try:
        if args.example:
            q, lines, chosen, scores = example(args.example)
            chosen = args.select or chosen
        else:
            q, lines, chosen = editor.private(sys.stdin.buffer)
        if args.models:
            scores = Verifier.open(args.models).scores(q, lines)
        result = compare(q, lines, chosen, scores)
    except Exception:
        parser.exit(2, "Comparison unavailable. Check your input and installed models. Review the draft manually.\n")
    if args.stdin:
        print(json.dumps(result))
        return
    print("Fictional practice ·", "Local CPU" if args.models else "Recorded scores")
    print(q)
    print("Booking review")
    editor.present(result["booking"], chosen, lines)
    print("\nResponse check · Same selection")
    if result["finding"] and result["response_warning"]:
        print("Check for " + result["finding"] + ". The selected line may concern another situation.")
    elif result["finding"]:
        print("Possible evidence ·", result["finding"])
        print("Verify that this applies to the passenger and the trip in the question.")
    else:
        print("No additional evidence identified. Keep the booking review.")
    for name in ("booking", "response"):
        print(name.title(), "·", "Check the selection" if result[name+"_warning"] else "No prompt")
    print("Manual review is still required. Nothing has been saved or approved.")


if __name__ == "__main__":
    main()
