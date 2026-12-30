"""Format perturbations of the locked Boston messages. These are correlated diagnostics."""
import argparse
import json
from pathlib import Path
import re
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import lamp_audit as audit

DATA = audit.LABELS.with_name("lamp-formats.json")
ORDER = re.compile(r"\b(Elevator|Lift)\s+#?(\d{3})\b(?!\s*(?:or|and|/|&|,)\s*#?\d)", re.I)
WIDE = str.maketrans("0123456789", "０１２３４５６７８９")


def formats(t):
    return {
        "single_line": " ".join(t.split()),
        "mail": "\n".join(textwrap.fill(line, width=58, break_long_words=False, break_on_hyphens=False)
                          for line in t.splitlines()),
        "wide_digits": t.translate(WIDE),
        "id_before_noun": ORDER.sub(r"#\2 \1", t),
    }


def collect(labels, originals, folder):
    sources = json.loads((folder / "lamp-wording.json").read_bytes())
    weights, results = audit.study.reader.load(), []
    for row, out, raw in zip(labels, originals, sources, strict=True):
        t = raw["text"]
        if audit.lamp.digest(t) != row["digest"] or row["id"] != out["id"]:
            raise ValueError("Check original source selection")
        item = {"id": row["id"]}
        for name, changed in formats(t).items():
            if changed == t:
                continue
            entry = {"digest": audit.lamp.digest(changed)}
            for v, fn in (("before", audit.study.reader.predict_closures), ("current", audit.study.reader.predict_document)):
                entry[v] = sorted(set(fn(changed, weights)["model"]))
            item[name] = entry
        results.append(item)
    return results


def verify(labels, readings):
    if [q["id"] for q in readings] != [q["id"] for q in labels]:
        raise ValueError("Missing or reordered cases")
    for name in formats(""):
        rows = [(r, x[name]) for r, x in zip(labels, readings, strict=True) if name in x]
        if not rows or any(r["digest"] == x["digest"] for r, x in rows):
            raise ValueError("Unmodified input in diagnostic")
        audit.measure(rows, name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    labels = json.loads(audit.LABELS.read_bytes())
    if args.captures:
        original = json.loads(audit.RESULTS.read_bytes())
        observed = collect(labels, original, args.captures)
        if args.record:
            with DATA.open("x", encoding="utf-8", newline="\n") as out:
                out.write("[\n"+",\n".join(json.dumps(x, separators=(",", ":")) for x in observed)+"\n]\n")
        if observed != json.loads(DATA.read_bytes()):
            raise ValueError("Format retest drift")
    verify(labels, json.loads(DATA.read_bytes()))
