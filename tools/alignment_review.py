"""Show independent passage evidence for an editor. No automatic citation, request or travel advice."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aligned_evidence import assess, Alignment
from complete_answer import read_all
from tools.review_question import private
from tools.review_replacement import recorded
from tools.alignment_panel import DATA, cpu
from tools.fare_eval import pinned

STATIONS = DATA / "alignment-stations.json"


def explain(q, lines, signals, labels, alignment, compare=False, emit=print):
    """IDs and model decisions only. Never print unpublished passenger text."""
    old, proposal, scores = assess(q, lines, signals, labels, alignment)
    emit("Each score uses one passage. Scores are not probabilities.")
    for key in sorted(scores):
        emit(f"{key} / alignment {scores[key]:+.2f} / independent reading {labels[key]}")
    emit("Earlier reader / "+old.status+" "+(old.line or "-"))
    if compare:
        emit("Experiment only / "+proposal.status+" "+(proposal.line or "-")+" / "+proposal.basis)
    emit("Read the entire source, including conditions. No citation changed or request sent.")
    return old, proposal, scores


def example(part, withdrawn=None, compare=False, emit=print):
    check_station_file()
    q, lines, signals, labels, lead = recorded(part)
    alignment = dict(zip(lines, json.loads(STATIONS.read_bytes())[part], strict=True))
    if withdrawn is not None:
        if withdrawn not in lines:
            raise ValueError("Choose a recorded source from "+", ".join(lines))
        for table in (lines, *signals, labels, alignment):
            del table[withdrawn]
    emit("Fictional practice / recorded Pinecone candidates / local passage scores")
    if lead:
        emit("Preceding question for the editor / "+lead)
    emit("Question scored on its own / "+q)
    for k, text in lines.items():
        emit(k+" / "+text)
    return explain(q, lines, signals, labels, alignment, compare, emit)


def check_station_file():
    pinned({"data/alignment-stations.json": "21973dee985075f6d25bda90f098fd905d083c8dc63f3b8aba533ef642c6308e"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=[f"W{n:02}.{i}" for n in range(1,21) for i in (1,2)])
    source.add_argument("--stdin", action="store_true", help="JSON with question and current lines")
    parser.add_argument("--withdraw", help="Remove one named fictional line before scoring")
    parser.add_argument("--models", type=Path)
    parser.add_argument("--compare", action="store_true", help="Include the research-only decision")
    args = parser.parse_args()
    if args.stdin:
        if not args.models or args.withdraw:
            parser.error("Use --stdin with --models and the current set of lines only")
        q, lines, _ = private(sys.stdin)
        if len(lines) < 2:
            parser.error("Provide at least two sources")
        labels = read_all(q, lines)
        signals = cpu.Cpu(args.models)(q, lines)
        columns = Alignment(args.models).read(q, list(lines.values()))
        explain(q, lines, signals, labels, dict(zip(lines, columns, strict=True)), args.compare)
    else:
        if args.models:
            parser.error("Recorded examples do not use model files")
        example(args.example, args.withdraw, args.compare)


if __name__ == "__main__":
    main()
