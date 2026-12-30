"""Reproduce the width challenge on public Boston text and recount the private retest."""
import argparse
import json
from pathlib import Path
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import lamp_formats as f
import lift_reflow

audit = f.audit
study = audit.study
VERSIONS = (study.reader.predict_document, study.reader.predict)
DATA = f.DATA.with_name("reflow.json")


def read(t, weights):
    mapped = lift_reflow.unwrap(t)
    if len(mapped) != len(t) or any(x != y and (x not in "\r\n" or y != " ") for x, y in zip(t, mapped)):
        raise ValueError("Source coordinates shifted")
    before = VERSIONS[0](t, weights)
    current = VERSIONS[1](t, weights)
    for code in current["model"]:
        start, end = current["evidence"][code]
        if not 0 <= start < end <= len(t):
            raise ValueError("Evidence outside original")
    return dict(before=sorted(set(before["model"])), current=sorted(set(current["model"])))


def public():
    weights = study.reader.load()
    rows = json.loads((ROOT / "data" / "real-boston.json").read_bytes())
    if len(rows) != 196 or sum(len(r["expected"]) for r in rows) != 159:
        raise ValueError("Different Boston labels")
    for width in (None, 37, 71, 94):
        pairs, initial = [], []
        changed = 0
        for row in rows:
            text = row["header"]+"\n"+row["text"]
            fmt = text if not width else "\n".join(
                textwrap.fill(s, width=width, break_long_words=False, break_on_hyphens=False)
                for s in text.splitlines())
            changed += int(text != fmt)
            target = {"expected": sorted(row["expected"])}
            scores = read(fmt, weights)
            first = lift_reflow.unwrap(fmt, first=True)
            estimate = scores["current"] if first == lift_reflow.unwrap(fmt) else sorted(
                set(study.reader.predict_document(first, weights)["model"]))
            initial.append((target, dict(before=scores["before"], current=estimate)))
            pairs.append((target, scores))
        print("Changed inputs", changed)
        audit.measure(initial, "First pass "+str(width))
        stats = audit.measure(pairs, "Retest "+str(width))
        if stats["lost"]:
            raise ValueError("Check formerly correct links")


def collect(folder, labels):
    weights = study.reader.load()
    sources = json.loads((folder / "lamp-wording.json").read_bytes())
    old = json.loads(audit.RESULTS.read_bytes())
    earlier = json.loads(f.DATA.read_bytes())
    results = []
    for r, raw, original, saved in zip(labels, sources, old, earlier, strict=True):
        t = raw["text"]
        if audit.lamp.digest(t) != r["digest"] or raw["id"] != r["id"]:
            raise ValueError("Source changed")
        item = {"id": r["id"]}
        for name, copy in {"original": t, **f.formats(t)}.items():
            if name != "original" and copy == t:
                continue
            prior = original if name == "original" else saved[name]
            entry = read(copy, weights)
            entry["digest"] = audit.lamp.digest(copy)
            if entry["digest"] != prior["digest"] or entry["before"] != prior["current"]:
                raise ValueError("Preprocessing baseline changed")
            item[name] = entry
        results.append(item)
    return results


def verify(labels, readings):
    if [q["id"] for q in readings] != [q["id"] for q in labels]:
        raise ValueError("Check retest rows")
    prior = json.loads(f.DATA.read_bytes())
    original = json.loads(audit.RESULTS.read_bytes())
    for name in ("original", *f.formats("")):
        pairs = []
        for r, item, first, saved in zip(labels, readings, original, prior, strict=True):
            reference = first if name == "original" else saved.get(name)
            if reference is None:
                if name in item:
                    raise ValueError("Unexpected line")
                continue
            got = item[name]
            if reference["digest"] != got["digest"] or reference["current"] != got["before"]:
                raise ValueError("Invalid baseline")
            pairs.append((r, got))
        audit.measure(pairs, name)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    labels = json.loads(audit.LABELS.read_bytes())
    print("Previously untested widths on familiar Boston messages")
    public()
    if args.captures:
        observed = collect(args.captures, labels)
        if args.record:
            with DATA.open("x", encoding="utf-8", newline="\n") as out:
                out.write("[\n"+",\n".join(json.dumps(x, separators=(",", ":")) for x in observed)+"\n]\n")
        if observed != json.loads(DATA.read_bytes()):
            raise ValueError("Rerun changed")
    print("Format retest on the same 151 notices")
    verify(labels, json.loads(DATA.read_bytes()))
