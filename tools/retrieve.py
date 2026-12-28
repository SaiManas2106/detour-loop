"""Evaluate bulletin review candidates separately from advisory conflicts.

The default run checks the recorded offline baseline. Only --live invokes the
private Sprite gateway, once per scenario, without using the desk cache.
"""

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import engine  # noqa: E402
import pinecone_gateway as gateway  # noqa: E402

RESULTS = ROOT / "data" / "retrieval.json"
CORPUS = "editor-8b93db2db51a52b22b76e6c3b451b8a1d6e7750a37a1aec3e2cac9ad472f5b91"

# Hand-read the second snapshot and the 22 synthetic drafts before scoring.
# Positives include ambiguous references worth showing to an editor.
LABELS = {
    "maverick": (1770372300, {"m01", "m03", "m05"}),
    "wonderland": (1769251500, {"w01", "w03"}),
    "assembly": (1772299800, {"a01", "a03", "a04"}),
    "quincy-adams": (1773751200, {"q01", "q03"}),
    "chinatown": (1760521800, {"c01", "c03"}),
}
AMBIGUOUS = {"m05", "a04", "q03"}


def metrics(selected, expected, all_ids):
    tp, fp, fn = len(selected & expected), len(selected - expected), len(expected - selected)
    return {
        "status": "measured", "tp": tp, "fp": fp, "fn": fn,
        "tn": len(all_ids - (selected | expected)),
        "precision": round(tp / len(selected), 4) if selected else None,
        "recall": round(tp / len(expected), 4),
        "false_positives": sorted(selected - expected), "misses": sorted(expected - selected),
    }


def evaluate(live=False):
    drafts, tag = gateway._corpus()
    if tag != CORPUS or set(LABELS) != set(engine.CASES):
        raise ValueError("The benchmark changed. Review the labels before scoring.")
    rows = json.loads((ROOT / "data" / "advisories.json").read_text(encoding="utf-8-sig"))
    stations = {}
    selected = {"id_only": set(), "id_alias": set()}
    if live:
        selected["pinecone_top2_union"] = set()
    expected = set()
    for station, (at, labels) in LABELS.items():
        notes = [d for d in drafts.values() if d["station"] == station]
        if at != engine.CASES[station]["times"][1] or not labels <= {d["id"] for d in notes}:
            raise ValueError("Mismatched snapshot or draft IDs.")
        expected.update(labels)
        view = engine.inspect([r for r in rows if r["station"] == station], at)
        annotated = engine.annotate(view, station, notes)
        numeric = sorted(d["id"] for d in annotated if d["basis"] == "number")
        aliases = sorted(d["id"] for d in annotated if d["basis"])
        selected["id_only"].update(numeric)
        selected["id_alias"].update(aliases)
        detail = {
            "at": at, "total": len(notes), "expected": sorted(labels),
            "id_only": numeric, "id_alias": aliases,
        }
        if live:
            # Same search depth and top-two *overall* rule as the application.
            # No labels, later advisories or author decisions go into the query.
            hits = gateway.search(engine.query_for(view), station)
            union = sorted(d["id"] for d in engine.annotate(view, station, notes, hits)
                           if d["action"] != "unchanged")
            selected["pinecone_top2_union"].update(union)
            detail.update(top_two=hits[:2], pinecone_top2_union=union)
        stations[station] = detail
    methods = {key: metrics(ids, expected, set(drafts)) for key, ids in selected.items()}
    if live:
        added = selected["pinecone_top2_union"] - selected["id_alias"]
        methods["pinecone_top2_union"].update(
            mode=os.environ["DETOUR_PINECONE"], gained=sorted(added & expected),
            extra_false_positives=sorted(added - expected),
        )
    else:
        methods["pinecone_top2_union"] = {
            "status": "unavailable", "reason": "Offline run. No Sprite query attempted."
        }
    return {
        "unit": "Synthetic draft sentence meriting human review at the second snapshot",
        "limitations": "Small authored development set. No independent holdout or rider outcomes.",
        "corpus": tag, "total": len(drafts), "expected": len(expected),
        "ambiguous_review": sorted(AMBIGUOUS), "methods": methods, "stations": stations,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--write", action="store_true", help="Save the offline baseline")
    options.add_argument("--live", action="store_true", help="Run five authorized Sprite searches")
    args = parser.parse_args()
    try:
        report = evaluate(args.live)
    except (ValueError, gateway.GatewayError) as exc:
        raise SystemExit(f"No complete benchmark. {exc}") from None
    data = json.dumps(report, indent=2) + "\n"
    if args.live:
        print(data, end="")
        return
    print(json.dumps(report["methods"], indent=2))
    if args.write:
        RESULTS.write_text(data, encoding="utf-8", newline="\n")
    elif data != RESULTS.read_text(encoding="utf-8"):
        raise SystemExit("Results differ. Inspect the changes before updating the recorded run.")
    else:
        print("Results match data/retrieval.json.")


if __name__ == "__main__":
    main()
