"""Review follow-up questions one fact at a time. No network, publication or saved edits."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from linked_review import LocalScores, compare, digest, requests, score_one
from tools.review_question import private
from reading_list import ordered

VARIANTS = ROOT / "data" / "linked-stations.json"
EXAMPLES = tuple(f"W{j:02}" for j in range(1, 21))


def practice():
    """Use the same recorded three results per fact. No answer key or new retrieval."""
    from tools.witness_panel import capture, rank, RESULT
    from tools.witness_eval import STATION
    from tools.alignment_review import STATIONS

    data = capture.prepare()
    hits = json.loads(RESULT.read_bytes())["collect"]
    base = json.loads(STATION.read_bytes())
    columns = json.loads(STATIONS.read_bytes())
    variants = json.loads(VARIANTS.read_bytes())
    batch = {}
    needed = set()
    for name in EXAMPLES:
        q = data["questions"][name]
        pool = data["pools"][q["station"]][0]
        parts = []
        for i, req in enumerate(requests(q["query"]), 1):
            part = f"{name}.{i}"
            ids = rank(hits[part], pool).meaning[:3]
            lines = {k: pool[k]["text"] for k in ids}
            texts = list(lines.values())
            raw = dict(base[part], alignment=columns[part])
            if digest([req.original, texts]) != raw["input"] or len(lines) != 3:
                raise ValueError("Check the original station records")
            extra = raw
            if req.original != req.variant:
                needed.add(part)
                row = variants[part]
                if row["input"] != digest([req.variant, texts]):
                    raise ValueError("Check the reformulated question and texts")
                extra = row["raw"]
            parts.append((req, lines, raw, extra))
        if len(parts) != 2:
            raise ValueError("Expected two facts")
        batch[name] = q["query"], parts
    if variants.keys() != needed:
        raise ValueError("Unexpected reformulations")
    return batch


def local(question, lines, reader):
    texts = list(lines.values())
    parts = []
    for req in requests(question):
        raw = reader(req.original, texts)
        extra = reader(req.variant, texts) if req.variant != req.original else raw
        parts.append((req, lines, raw, extra))
    return parts


def decide(part, withdraw=None):
    req, lines, raw, extra = part
    texts = list(lines.values())
    current = {k: text for k, text in lines.items() if k != withdraw}
    if not current:
        raise ValueError("No passages left")

    def values(q, row):
        scores = score_one(q, texts, row)
        return {k: z for k, z in zip(lines, scores, strict=True) if k in current}

    return compare(req, current, values(req.original, raw), values(req.variant, extra))


def present(question, parts, withdraw=None, emit=print, *, show_all=False):
    if withdraw is not None and not any(withdraw in p[1] for p in parts):
        raise ValueError("Unknown passage ID")
    emit("Editor review only. Each passage needs its own check.")
    emit(question)
    if withdraw:
        emit("Withheld from every part in this replay / " + withdraw)
    for i, part in enumerate(parts, 1):
        req, lines, _, extra = part
        res = decide(part, withdraw)
        emit(f"\n{i}. {req.original}")
        if req.unresolved:
            emit("Clarify what the reference means before relying on any match.")
        elif req.variant != req.original:
            emit("Check this interpretation / " + req.variant)
        if res.earlier != res.proposed:
            emit("Original reading / " + (res.earlier or "No suggestion"))
        if res.proposed is not None:
            emit("Inspect / " + res.proposed + " / " + lines[res.proposed])
        else:
            emit("Leave open. Check the source or ask the operator.")
        emit("Reason / " + res.reason.replace("_", " "))
        if show_all:
            emit("All remaining passages in reading order. Even the first can be unrelated.")
            for k in ordered(req.variant, lines, extra, withdraw):
                emit("  " + k + " / " + lines[k])
    emit("\nNo evidence approved. No review state changed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=EXAMPLES)
    source.add_argument("--stdin", action="store_true", help="JSON with question and lines")
    parser.add_argument("--models", type=Path)
    parser.add_argument("--withdraw", help="Ignore this line ID across both parts, without searching again")
    parser.add_argument("--show-all", action="store_true", help="Also list all current texts for manual review")
    args = parser.parse_args()
    if args.example:
        if args.models:
            parser.error("Use --models with private input only")
        print("Fictional practice / recorded Pinecone results / local review")
        q, parts = practice()[args.example]
    else:
        if not args.models:
            parser.error("Specify the local model folder")
        q, lines, _ = private(sys.stdin)
        parts = local(q, lines, LocalScores(args.models))
    try:
        present(q, parts, args.withdraw, show_all=args.show_all)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
