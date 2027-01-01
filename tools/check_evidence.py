"""Experimental comparison only. Keep the existing editor and its warnings unchanged."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evidence_pointer import locate
from passage_support import compare
from semantic_review import Verifier
from tools import review_question as editor
from tools.try_pointer import installed

DEMO = "6efb516385cf96ff3348f4b4d2a7876fc4c4e02c9ed51ccca932289156ae57c7"
CASES = {"assist": "booking", "bike": "rack", "receipt": "change"}
MESSAGES = {
    "ask": "No strong evidence found. Ask the operator to confirm the answer before using this draft.",
    "abstain": "Uncertain. Review the passages manually. No recommendation.",
    "inspect": "Inspect the suggested line. Verify the wording and every condition before using it.",
    "need_two_lines": "At least two passages are needed for comparison. Review manually.",
    "reader_unavailable": "Reader unavailable. Review all passages manually.",
}


def example(name, omit=False):
    data = editor.locked("absence-demo", DEMO)[name]
    if omit:
        for field in ("lines", "scores", "margins"):
            del data[field][CASES[name]]
    return data["question"], data["lines"], data["selected"], data["scores"], data["margins"]


def check(question, lines, chosen, scores, reader):
    review = editor.decision(question, lines, chosen, scores, coverage=True)
    result = dict(review=review, manual_review_required=True, status="need_two_lines", suggestion=None)
    if len(lines) < 2:
        return result
    try:
        margins = reader(question, lines)
        old = locate(question, lines, scores, margins)
        trial = compare(question, lines, scores, margins)
    except Exception:
        result["status"] = "reader_unavailable"
        return result
    result.update(status=trial.status, suggestion=trial.line, basis=trial.basis,
                  previous_suggestion=old.line if old else None)
    return result


def appeared_after_removal(before, after):
    """A changed rank is a review cue, never a judgment about the replacement."""
    return after is not None and before != after


def minus_one(question, lines, chosen, scores, reader, removed):
    """Preview a withdrawal locally. Never delete or silently replace a selected line."""
    if removed not in lines or removed in chosen or len(lines) < 3:
        raise ValueError("Compare at least two remaining lines and keep every selected line")
    remaining = {k: v for k, v in lines.items() if k != removed}
    current = {k: scores[k] for k in remaining}
    before = check(question, lines, chosen, scores, reader)
    after = check(question, remaining, chosen, current, reader)
    if "basis" not in before or "basis" not in after:
        after["withdrawal"] = dict(removed=removed, comparison_available=False)
        return after
    new = appeared_after_removal(before["suggestion"], after["suggestion"])
    after["withdrawal"] = dict(removed=removed, comparison_available=True,
                               prior_suggestion=before["suggestion"], newly_suggested=new)
    return after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=CASES, help="Fictional practice with recorded scores")
    source.add_argument("--stdin", action="store_true", help="Read private JSON, print review fields and IDs only")
    parser.add_argument("--omit-answer", action="store_true", help="Remove the relevant passage in a practice case")
    parser.add_argument("--withdraw", metavar="ID", help="Preview removing one unselected line from a private draft")
    parser.add_argument("--models", type=Path, help="Local models for private drafts or fresh example scores")
    args = parser.parse_args()
    if args.stdin and (not args.models or args.omit_answer):
        parser.error("Provide --models. Omission is only available for fictional examples.")
    if args.example and args.withdraw is not None:
        parser.error("Use --omit-answer for examples.")
    removed = CASES[args.example] if args.omit_answer else args.withdraw
    try:
        if args.example:
            q, lines, chosen, scores, spans = example(args.example)

            def reader(question, texts):
                return {k: spans[k] for k in texts}
        else:
            q, lines, chosen = editor.private(sys.stdin.buffer)
        if args.models:
            scores = Verifier.open(args.models).scores(q, lines)
            reader = installed(args.models)
        if removed is not None:
            result = minus_one(q, lines, chosen, scores, reader, removed)
            lines = {k: v for k, v in lines.items() if k != removed}
        else:
            result = check(q, lines, chosen, scores, reader)
        result["experimental"] = True
        result["guidance"] = MESSAGES[result["status"]]
        if result.get("withdrawal", {}).get("newly_suggested"):
            result["guidance"] = ("This line became a suggestion only after another line was removed. "
                                  "Confirm that it answers the question before relying on it.")
    except Exception:
        parser.exit(2, "Comparison unavailable. Check the draft and models. Review manually.\n")
    if args.stdin:
        print(json.dumps(result))
        return
    print("Fictional example ·", "Local CPU" if args.models else "Recorded scores")
    print(q)
    print("Selected ·", ", ".join(chosen))
    for k, text in lines.items():
        print(f"  {k} · {text}")
    print("\nOriginal editorial review")
    editor.present(result["review"], chosen, lines)
    print("\nExperimental comparison · No changes to the draft")
    if removed is not None:
        change = result["withdrawal"]
        print("Withdrawn in preview ·", removed)
        if change["comparison_available"]:
            print("Candidate before removal ·", change["prior_suggestion"] or "None")
        else:
            print("Withdrawal comparison unavailable. Check the original draft.")
    if "previous_suggestion" in result:
        print("Earlier method on this draft ·", result["previous_suggestion"] or "None")
    print("Candidate suggestion ·", result["suggestion"] or "None")
    print(result["guidance"])
    print("Manual review is required. The experiment can miss an answer or recommend an unrelated line.")


if __name__ == "__main__":
    main()
