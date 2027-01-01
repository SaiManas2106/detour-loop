"""Compare requests for missing evidence locally. Leave every existing editorial warning in place."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from answer_gap import assess, compact
from passage_judge import Judge
from passage_support import compare
from semantic_review import Verifier
from tools import check_evidence as practice
from tools import review_question as editor
from tools.try_pointer import installed

DEMO = "7d9b95da14fe8ad6802e6892b01e21b1f202c2ea1aec0dc0d2c20fb3cae2afc1"


def outcome(d):
    return dict(status=d.status, suggestion=d.line, basis=d.basis)


def inspect(q, lines, chosen, scores, read_spans, read_checks):
    """Treat missing scores and short drafts as unavailable. Never turn a failure into evidence."""
    result = dict(review=editor.decision(q, lines, chosen, scores, coverage=True),
                  experimental=True, manual_review_required=True, comparisons={})
    if len(lines) < 2:
        result["status"] = "need_two_lines"
        return result
    try:
        spans = read_spans(q, lines)
        earlier = compare(q, lines, scores, spans)
        light = compact(q, lines, scores, spans)
        result["comparisons"].update(previous=outcome(earlier), compact=outcome(light))
        if read_checks is not None:
            full = assess(q, lines, scores, spans, read_checks(q, lines))
            result["comparisons"]["full"] = outcome(full)
        result["status"] = "compared"
    except Exception:
        result["status"] = "reader_unavailable"
    return result


def preview(q, lines, chosen, scores, read_spans, read_checks, removed):
    """Reuse only passage-local scores. Recompute ranking and the entire review after withdrawal."""
    if removed not in lines or removed in chosen or len(lines) < 3:
        raise ValueError("Withdraw one unselected line and leave at least two others")

    def memoize(read):
        if read is None:
            return None
        values = {}

        def subset(question, current):
            if not values:
                got = read(question, lines)
                if got.keys() != lines.keys():
                    raise ValueError("Incomplete scores")
                values.update(got)
            return {k: values[k] for k in current}
        return subset

    readers = (memoize(read_spans), memoize(read_checks))
    prior = inspect(q, lines, chosen, scores, *readers)
    current = {k: text for k, text in lines.items() if k != removed}
    remaining = {k: scores[k] for k in current}
    available = prior["status"] == "compared"
    if available:
        result = inspect(q, current, chosen, remaining, *readers)
        available = result["status"] == "compared"
    else:
        result = dict(review=editor.decision(q, current, chosen, remaining, coverage=True),
                      experimental=True, manual_review_required=True, comparisons={}, status="reader_unavailable")
    change = dict(removed=removed, comparison_available=available, newly_suggested={})
    if available:
        change["before"] = prior["comparisons"]
        for name, d in result["comparisons"].items():
            new = d["suggestion"]
            old = change["before"][name]["suggestion"]
            if new is not None and new != old:
                change["newly_suggested"][name] = new
    result["withdrawal"] = change
    return result


def recorded(name, omit=False, light=False):
    q, lines, chosen, scores, spans = practice.example(name, omit)

    def checks(question, passages):
        values = editor.locked("gap-demo", DEMO)[name]
        return {k: values[k] for k in passages}

    return inspect(q, lines, chosen, scores, lambda *_: spans, None if light else checks)


def local(q, lines, chosen, folder, light=False, removed=None):
    scores = Verifier.open(folder).scores(q, lines)

    def checks(question, passages):
        judge = Judge(folder)
        return {k: judge(question, t) for k, t in passages.items()}

    readers = (installed(folder), None if light else checks)
    if removed is not None:
        return preview(q, lines, chosen, scores, *readers, removed)
    return inspect(q, lines, chosen, scores, *readers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=practice.CASES, help="Fictional practice with recorded scores")
    source.add_argument("--stdin", action="store_true", help="Read private JSON, return review fields and line IDs")
    parser.add_argument("--omit-answer", action="store_true", help="Remove the relevant passage in a practice case")
    parser.add_argument("--withdraw", metavar="ID", help="Preview retiring an unselected source in a private draft")
    parser.add_argument("--compact", action="store_true", help="Skip the fourth model and show only the control")
    parser.add_argument("--models", type=Path, help="Local model directory for new texts or new scores")
    args = parser.parse_args()
    if args.example and args.withdraw is not None:
        parser.error("Use --omit-answer for practice cases.")
    if args.stdin and (not args.models or args.omit_answer):
        parser.error("Use --models for private drafts. Only fictional examples support omission.")
    try:
        if args.stdin:
            q, lines, chosen = editor.private(sys.stdin.buffer)
        else:
            q, lines, chosen, *_ = practice.example(args.example, args.omit_answer)
        if args.models:
            result = local(q, lines, chosen, args.models, args.compact, args.withdraw)
        else:
            result = recorded(args.example, args.omit_answer, args.compact)
    except Exception:
        parser.exit(2, "Comparison unavailable. Check inputs and model files. Review manually.\n")
    if args.stdin:
        print(json.dumps(result))
    else:
        print("Fictional question ·", q)
        print("Selected ·", ", ".join(chosen))
        for k, text in lines.items():
            print(f"  {k} · {text}")
        print("\nOriginal editorial review")
        editor.present(result["review"], chosen, lines)
        print("\nExperimental comparison ·", "Local CPU" if args.models else "Recorded scores")
        for method, d in result["comparisons"].items():
            print(method.capitalize(), "·", d["suggestion"] or "No line", "·", practice.MESSAGES[d["status"]])
        if result["status"] != "compared":
            print(practice.MESSAGES[result["status"]])
        print("Check every condition manually. A suggestion can be unrelated. No draft was changed.")
    if result["status"] != "compared":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
