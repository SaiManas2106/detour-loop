"""Inspect a separate passage suggestion alongside the full local review. Nothing is selected automatically."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from answerability import Reader
from evidence_pointer import locate
from semantic_review import Verifier
from tools import review_question as editor
from tools.try_response import CASES, example

DEMO = "2ba709019c48b35752a85b26e05869cfd137eb501d0789f05fd5240b702e5451"


def inspect(question, lines, chosen, scores, margins):
    # Compute the editorial review before requesting any experimental hint.
    result = editor.decision(question, lines, chosen, scores, coverage=True)
    choice = None
    status = "need_two_lines"
    if len(lines) > 1:
        try:
            choice = locate(question, lines, scores, margins(question, lines))
            status = "inspect" if choice else "abstain"
        except Exception:
            # Missing reader, changed weights or invalid scores must never discard the existing review.
            status = "reader_unavailable"
    return dict(review=result, status=status, suggestion=choice.line if choice else None,
                votes=choice.votes if choice else (), manual_review_required=True)


def installed(directory):
    def margins(question, lines):
        reader = Reader(directory)
        return {k: reader(question, text) for k, text in lines.items()}
    return margins


def recorded(case):
    return lambda question, lines: editor.locked("pointer-demo", DEMO)[case]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=CASES, help="Fictional questions with recorded scores")
    source.add_argument("--stdin", action="store_true", help="Private JSON in, IDs and review fields out")
    parser.add_argument("--models", type=Path, help="Local CPU model directory")
    args = parser.parse_args()
    if args.stdin and not args.models:
        parser.error("Provide the installed --models directory.")
    try:
        if args.example:
            q, lines, chosen, scores = example(args.example)
        else:
            q, lines, chosen = editor.private(sys.stdin.buffer)
        if args.models:
            scores = Verifier.open(args.models).scores(q, lines)
            margins = installed(args.models)
        else:
            margins = recorded(args.example)
        result = inspect(q, lines, chosen, scores, margins)
    except Exception:
        parser.exit(2, "Review unavailable. Check your input and installed models. Inspect the draft manually.\n")
    if args.stdin:
        print(json.dumps(result))
        return
    print("Fictional practice ·", "Local CPU" if args.models else "Recorded scores")
    print(q)
    editor.present(result["review"], chosen, lines)
    print("\nExperimental reading aid · Selection and warnings unchanged")
    key = result["suggestion"]
    if key is not None:
        print("Inspect ·", key, lines[key])
        print("First choice of", ", ".join(result["votes"]))
        print("Even unanimous models can pick a related passage that leaves the question open.")
    elif result["status"] == "reader_unavailable":
        print("Reader unavailable. The original review is above.")
    else:
        print("No suggestion. Check all passages before deciding.")
    print("Check the exact requirement and conditions. Ask the operator if the answer is missing.")


if __name__ == "__main__":
    main()
