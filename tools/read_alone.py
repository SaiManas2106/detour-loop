"""Private, read-only experimental passage review. No network, editor changes or automatic approval."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evidence_parts import parts
from single_passage import inspect, verify
from tools import inspect_gaps as trial
from tools import review_question as editor


def review(q, lines, selected, scores, read, *, include_parts=True):
    """Preserve the complete original review even if the extra local readers fail."""
    report = dict(review=editor.decision(q, lines, selected, scores, coverage=True),
                  experimental=True, manual_review_required=True, status="unavailable")
    try:
        spans, checks = read(q, lines, scores)
        d, evidence = inspect(q, lines, scores, spans, checks)
        control = trial.compact(q, lines, scores, spans) if len(lines) >= 2 else None
        part_views = []
        for fragment in (parts(q) if include_parts else ()):
            # Score fragments as context only. A partial match never answers the full question.
            part_scores, part_spans, part_checks = read(fragment, lines, None)
            part_views.append({k: verify(fragment, t, part_scores[k], part_spans[k], part_checks[k]).status
                               for k, t in lines.items()})
    except Exception:
        return report
    report.update(status="compared", whole={k: v.status for k, v in evidence.items()},
                  previous=trial.outcome(control) if control else None, candidate=trial.outcome(d),
                  fragments=part_views, compare_together=bool(part_views),
                  guidance="read_together" if part_views else d.status)
    return report


def local(q, lines, selected, folder):
    model = trial.Verifier.open(folder)
    scores = model.scores(q, lines)
    reader, judge = None, None

    def read(text, passages, current):
        nonlocal reader, judge
        if reader is None:
            from answerability import Reader
            reader, judge = Reader(folder), trial.Judge(folder)
        spans = {k: reader(text, t) for k, t in passages.items()}
        checks = {k: judge(text, t) for k, t in passages.items()}
        if current is None:
            return model.scores(text, passages), spans, checks
        return spans, checks

    return review(q, lines, selected, scores, read)


def recorded(name, omit=False):
    q, lines, selected, scores, spans = trial.practice.example(name, omit)
    checks = editor.locked("gap-demo", trial.DEMO)[name]
    def read(text, passages, current):
        if text != q or current is None:
            raise ValueError("Unrecorded question")
        return spans, {k: checks[k] for k in passages}
    return review(q, lines, selected, scores, read)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=trial.practice.CASES)
    source.add_argument("--stdin", action="store_true", help="Read private draft JSON. Return IDs and review fields only.")
    parser.add_argument("--omit-answer", action="store_true")
    parser.add_argument("--models", type=Path)
    args = parser.parse_args()
    if args.stdin and (not args.models or args.omit_answer):
        parser.error("Use --models for drafts. Only practice cases permit omission.")
    try:
        if args.stdin:
            result = local(*editor.private(sys.stdin.buffer), args.models)
        else:
            q, lines, selected, *_ = trial.practice.example(args.example, args.omit_answer)
            result = local(q, lines, selected, args.models) if args.models else recorded(args.example, args.omit_answer)
    except Exception:
        parser.exit(2, "Check input and installed models. Review manually.\n")
    if args.stdin:
        print(json.dumps(result))
    else:
        print("Fictional practice ·", q)
        editor.present(result["review"], selected, lines)
        if result["status"] == "compared":
            for k, t in lines.items():
                print(k, "·", result["whole"][k], "·", t)
            d = result["candidate"]
            print("Experimental suggestion ·", d["suggestion"] or "None")
            print(trial.practice.MESSAGES[d["status"]])
        else:
            print("Comparison unavailable. Review manually.")
    if result["status"] != "compared":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
