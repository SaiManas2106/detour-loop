"""Show what a withdrawn source changes. This tool cannot cite, send or approve a line."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from selected_context import compare
from tools import witness_panel as panel, witness_audit
from tools.witness_eval import STATION
from tools.review_question import private


def recorded(part):
    """Match the exact recorded order, wording and scores without reading an answer key."""
    panel.main.pinned(panel.PINS)
    panel.main.pinned(witness_audit.PINS)
    data = panel.capture.prepare()
    question = data["questions"][part]
    pool = data["pools"][question["station"]][0]
    hits = json.loads(panel.RESULT.read_bytes())["collect"][part]
    ids = panel.rank(hits, pool).meaning[:3]
    lines = {k: pool[k]["text"] for k in ids}
    q = question["query"]
    row = json.loads(STATION.read_bytes())[part]
    panel.require(len(lines) == 3 and row["input"] == panel.digest([q, list(lines.values())]),
                  "The saved candidates changed. Read the new text again.")
    lead = data["questions"][part[:-1]+"1"]["query"] if part.endswith(".2") else ""
    scores = panel.cpu.select_values(row, {k: i for i, k in enumerate(ids)})
    return q, lines, scores, dict(zip(ids, row["proof"], strict=True)), lead


CHECKS = {
    "opposite_direction": "An exit rule cannot establish entry, or vice versa.",
    "lost_referent": "Check which place or service the previous question meant.",
    "time_scope": "The stated hours miss the requested time.",
    "service_variant": "Check that the same service is covered.",
    "lost_context": "The new line omits details shared by the old line and the question.",
    "wrong_detail": "Check that the passage supplies the requested detail.",
    "weak_replacement": "The independent readings give little support to this candidate.",
}


def explain(q, lines, scores, votes, removed, lead="", *, fictional=False, experimental=False, emit=print):
    if removed not in lines or len(lines) < 3:
        raise ValueError("Withdraw one named line and retain at least two others")
    review, guarded = compare(q, lines, scores, votes, removed, lead)
    if fictional:
        emit("Recorded fictional candidates / local withdrawal")
        if lead:
            emit("Earlier question / "+lead)
        emit("Question / "+q)
        for k, text in lines.items():
            emit(("Withdrawn" if k == removed else "Remaining")+" / "+k+" / "+text)
    else:
        emit("Withdrawal / "+removed)
    for title, action in (("Before", review.prior), ("After", review.current)):
        emit(title+" / "+action.status+(" "+action.line if action.line else ""))
    if review.current.line and review.current.line != review.prior.line:
        if review.prior.line != removed:
            emit("The withdrawn line was not selected. Check this new candidate independently.")
        for flag in review.reasons:
            emit(CHECKS.get(flag, "Check the requested "+flag.removeprefix("missing_").replace("_", " ")+"."))
    if experimental:
        emit("Research only / "+("defer replacement" if guarded != review.current else "no intervention"))
    emit("No citation changed. An editor must confirm any replacement against the remaining lines.")
    return review, guarded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=[f"W{n:02}.{i}" for n in range(1, 21) for i in (1, 2)])
    source.add_argument("--stdin", action="store_true", help="Local JSON containing question and lines")
    parser.add_argument("--withdraw", required=True, help="ID to withdraw from the original three or more lines")
    parser.add_argument("--models", type=Path)
    parser.add_argument("--compare", action="store_true", help="Also show the experimental deferral")
    args = parser.parse_args()
    if args.stdin:
        if not args.models:
            parser.error("Provide local weights with --models")
        from complete_answer import read_all
        q, lines, _ = private(sys.stdin)
        if args.withdraw not in lines or len(lines) < 3:
            parser.error("Include the named source and at least two other lines")
        scores = panel.cpu.Cpu(args.models)(q, lines)
        votes = read_all(q, lines)
        lead = ""
    else:
        if args.models:
            parser.error("Recorded examples do not use model files")
        q, lines, scores, votes, lead = recorded(args.example)
    if args.withdraw not in lines:
        parser.error("Choose a recorded candidate from "+", ".join(lines))
    explain(q, lines, scores, votes, args.withdraw, lead, fictional=bool(args.example), experimental=args.compare)


if __name__ == "__main__":
    main()
