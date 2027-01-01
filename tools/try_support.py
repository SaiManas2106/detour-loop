"""Compare an experimental missing-answer warning with the installed editor. Never writes or sends a draft."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from answerability import Reader
from semantic_review import Verifier
from subject_review import expand
from tools import review_question as editor

DEMO = "cfa015fa650dcaad9d1cafec9912e72dcc6fc5262ef283b82f76d3bdee7b83d6"
CASES = ("bicycle", "rack", "card", "wifi")


def example(case):
    demo = editor.locked("support-demo", DEMO)
    q, chosen = demo["questions"][case]
    lines = dict(demo["lines"])
    if case == "rack":
        lines.update(demo["extra"])
    return q, lines, [chosen], demo["scores"][case], demo["margins"][case]


def recorded(question, lines, margins):
    # This adapter is for the pinned examples and archived replay only.
    if lines.keys() != margins.keys() or len(set(lines.values())) != len(lines):
        raise ValueError("Check recorded evidence")
    by_text = {v: margins[k] for k, v in lines.items()}

    def read(q, text):
        if q != question:
            raise ValueError("The question changed")
        return by_text[text]
    return read


def compare(q, lines, chosen, scores, read):
    base, scoped, extra = editor.intent_view(q, lines, chosen, scores)
    outcome = editor.intent_result(base, scoped, extra)
    if read is None:
        return outcome, dict(available=False, editor_warning=base.paired, trial_warning=None, added=None)
    try:
        proposal = expand(base, q, lines, scores, read)
    except Exception:
        # Keep the original result intact. Never expose exceptions that may contain private text.
        return outcome, dict(available=False, editor_warning=base.paired, trial_warning=None, added=None)
    if base.visible != proposal.visible or base.scoped != proposal.scoped or base.paired and not proposal.paired:
        raise ValueError("Evidence changed")
    changed = proposal.paired and not base.paired
    return outcome, dict(available=True, editor_warning=base.paired, trial_warning=proposal.paired,
                         added=proposal.checks.missing if changed else ())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=CASES, help="Fictional practice with recorded CPU scores")
    source.add_argument("--stdin", action="store_true", help="Read one private draft and return IDs and checks only")
    parser.add_argument("--models", type=Path, help="Installed CPU models for a new question or local rerun")
    parser.add_argument("--select", nargs="+", help="Select one or more example IDs")
    args = parser.parse_args()
    if args.stdin and (not args.models or args.select):
        parser.error("Use --models with --stdin and supply any selection inside the JSON.")
    try:
        if args.example:
            q, lines, chosen, scores, margins = example(args.example)
            chosen = args.select or chosen
            read = recorded(q, lines, margins)
        else:
            q, lines, chosen = editor.private(sys.stdin.buffer)
        if args.models:
            scores = Verifier.open(args.models).scores(q, lines)
            try:
                read = Reader(args.models)
            except Exception:
                read = None
        current, trial = compare(q, lines, chosen, scores, read)
    except Exception:
        parser.exit(2, "Check the input, selection and local model files. Review manually.\n")
    if args.stdin:
        print(json.dumps(dict(editor=current, experiment=trial)))
    else:
        print("Fictional practice ·", "Local CPU" if args.models else "Recorded scores")
        print(q)
        print("Current editor")
        editor.present(current, chosen, lines)
        print("\nExperimental comparison · Manual review required")
        if not trial["available"]:
            print("Answer reader unavailable. Check the original draft and model files.")
        elif trial["added"]:
            topics = ", ".join(trial["added"]).removeprefix("support for ")
            print("The selection may leave this unanswered · " + topics)
            print("Look for a source that answers the question or ask the operator.")
        else:
            print("No additional prompt. A quiet result cannot confirm the answer.")
        print("The selection is unchanged. Nothing was approved or saved.")
    return 0 if trial["available"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
