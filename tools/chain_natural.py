"""Supplementary check on naturally split questions. No constructed pairs or added passenger count."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import chain_eval as test
from tools.wording_panel import require
from evidence_chain import separate, trace

# One triple per part. These project judgments concern only the split requests.
# camp 9 covers species and a limit on guarantees. A time-of-day comparison supplies neither.
# stu 6 addresses bar and snack service. Rules about personal food do not address sales.
# vww 4 gives clothing and supplies. Wet-weather layers alone are uncertain on general clothing.
PARTS = {"camp.9": ["DII", "DII"], "stu.6": ["DII", "DII"], "vww.4": ["DUI", "DII"]}
RECORD = test.panel.DATA / "chain-natural.json"


def evaluate(groups, cpu=None, saved=None):
    records = {}
    for site, batch in groups.items():
        for i, (q, texts) in enumerate(batch, 1):
            parts = separate(q).parts
            if not parts:
                continue
            code = f"{site}.{i}"
            require(len(parts) == len(PARTS[code]), "Natural split changed")
            rows = ([test.base.numbers(t, texts, cpu) for t in parts] if cpu else saved[code]["rows"])

            def run(order):
                keys = test.mapping(order)
                lines = {k: texts[j] for k, j in keys.items()}

                def read(t, current):
                    return test.select_values(rows[parts.index(t)], keys)

                removed = next(k for k in keys if keys[k] == 0)
                view = trace(q, lines, read, removed)
                return {stage: [keys.get(k) for k in view[stage]["suggestions"]]
                        for stage in ("current", "after")}

            result = run(range(3))
            require(result == run(reversed(range(3))), "Order dependence")
            records[code] = dict(rows=rows, **result)
    require(records.keys() == PARTS.keys(), "Missing split")
    return records


def report(records):
    require(records.keys() == PARTS.keys(), "Unexpected natural examples")
    for code, labels in PARTS.items():
        for stage in ("current", "after"):
            out = records[code][stage]
            require(all(k in (1, 2, None) or stage == "current" and k == 0 for k in out), "Missing source")
            print(code, stage, [row[k] if k is not None else "unresolved"
                                for row, k in zip(labels, out, strict=True)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    parser.add_argument("--models", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    require(not args.record or args.local and args.models and not RECORD.exists(), "Keep original results")
    require(not args.models or args.local, "Missing source directory")
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.local:
        groups = test.select(test.locked()[0], args.local)
        data = evaluate(groups, test.Cpu(args.models) if args.models else None, values)
        if args.record:
            with RECORD.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(data, out, indent=1)
                out.write("\n")
            values = data
        else:
            require(all(data[n][k] == values[n][k] for n in PARTS for k in ("current", "after")),
                    "Check natural replay")
    report(values)
