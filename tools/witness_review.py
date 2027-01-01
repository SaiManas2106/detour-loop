"""Show what supports a suggestion, and what an editor must recheck after withdrawal."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fact_desk import FactDesk
from sentence_witness import compare
from tools import witness_panel as panel
from tools.witness_eval import STATION, evaluate
from tools.review_question import private


def inspect(question, lines, signals, labels, experimental=False):
    """For local use, report source IDs and offsets. Keep unpublished passages off stdout."""
    current, candidate, spans = compare(question, lines, signals, labels)
    print("Review", current.status, current.line or "-")
    if current.line is not None:
        w = spans[current.line]
        print(current.line, w.kind, list(w.span))
    if experimental:
        print("Experimental only / failed holdout", candidate.status, candidate.line or "-")
    print("Offsets refer to the original passage, end excluded. An editor must confirm any inference.")


def explain(desk, parent, signals, emit=print):
    """Never use historical scores on different candidates. A recheck cannot propose a replacement."""
    review = desk.review(parent)
    station = desk.questions[parent]["station"]
    pool = desk.pools[station][0]
    emit(review["whole"]["query"])
    emit("Editor status / " + review["status"])
    if review["status"] == "open":
        for method, ids in review["comparison"]["meaning"].items():
            emit("Semantic " + method + " / " + ", ".join(ids))
    actions = {}
    for part in review["facts"]:
        name = part["id"]
        emit("\n" + name + " / " + part["query"])
        if part["state"] == "recheck":
            emit("Recheck this fact. The previous citation changed. No replacement selected.")
            continue
        if part["state"] == "cited":
            emit("Already cited / " + ", ".join(part["evidence"]))
            continue
        ids = part["order"]["meaning"][:3]
        texts = [pool[k]["text"] for k in ids]
        if panel.digest([part["query"], texts]) != signals[name]["input"]:
            emit("Candidates changed. Read the current source again.")
            continue
        outcome = evaluate(part["query"], texts, signals[name], [0, 1])
        # The clause-based override failed the public holdout. Only annotate the frozen prior.
        j, status, _ = outcome["actions"][0]
        if j is None:
            emit("Ask for evidence." if status == "ask" else "Undecided. Read the draft.")
            emit("Unverified first search result / " + ids[0] + " / " + texts[0])
        else:
            actions[name] = (ids[j], part["token"])
            emit("Inspect " + ids[j] + " / " + texts[j])
            kind, *bounds = outcome["evidence"][str(j)]
            if bounds:
                a, b = bounds
                emit("Check " + kind.replace("_", " ") + f" at characters [{a}, {b}).")
            else:
                emit("Read the entire passage. No specific clause identified.")
    if review != desk.review(parent):
        raise ValueError("A source changed during review. Reload the evidence.")
    return actions


def example(parent, withdraw=None, emit=print):
    data = panel.capture.prepare()
    panel.main.pinned(panel.PINS)
    signals = json.loads(STATION.read_bytes())
    hits = json.loads(panel.RESULT.read_bytes())["collect"]
    emit("Recorded Pinecone ranks. Fictional drafts. No publishing.")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "edition"
        panel.capture.collect(path, data, "recorded", lambda q, *_: hits[q["id"]])
        with FactDesk(path, mode="recorded", **data) as desk:
            actions = explain(desk, parent, signals, emit)
            if not withdraw:
                return
            if withdraw not in [line for line, _ in actions.values()]:
                raise ValueError("Choose one of the proposed line IDs")
            emit("\nExercise only. Simulating an editor citing the proposals and withdrawing " + withdraw)
            for name, (line, token) in actions.items():
                desk.cite(name, [line], token)
            desk.event("gone", withdraw, 0, False)
        with FactDesk(path, mode="recorded", **data) as desk:
            explain(desk, parent, signals, emit)
            desk.event("return", withdraw, 1, True)
            emit("After restoration the editor must still check " + ", ".join(desk.pending()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", choices=[f"W{i:02}" for i in range(1, 21)])
    parser.add_argument("--withdraw")
    parser.add_argument("--stdin", action="store_true", help="Read one question and current lines from JSON")
    parser.add_argument("--models", type=Path)
    parser.add_argument("--experimental", action="store_true", help="Show the rejected decision for research")
    args = parser.parse_args()
    if args.stdin:
        if not args.models or args.withdraw or args.question:
            parser.error("Use --stdin with --models only")
        from complete_answer import read_all
        q, lines, _ = private(sys.stdin)
        if len(lines) < 2:
            parser.error("This comparison needs at least two passages")
        inspect(q, lines, panel.cpu.Cpu(args.models)(q, lines), read_all(q, lines), args.experimental)
    elif args.models or args.experimental:
        parser.error("Use --models with --stdin")
    else:
        example(args.question or "W07", args.withdraw)
