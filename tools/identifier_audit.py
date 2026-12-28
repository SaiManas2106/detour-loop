"""Change literal numeric lift labels, with all other characters left intact.

This is a robustness check on known wording. It is never a new operator result.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import context_reader
import location_reader
from tools import context_eval

DATA = Path(__file__).resolve().parents[1]/"data"
READERS = {"baseline":context_reader,"release":location_reader}
WEIGHTS = context_reader.load()
# Bijections. Keep leading zeros and digit count. Never permute words or a
# range endpoint. A number printed as a floor or route must remain untouched.
TABLES = [str.maketrans("0123456789",s) for s in ("0567891234","0987654321")]
NUMBER = re.compile("[0-9]{1,6}")


def change(t, labels, table):
    """Return one transformation or a declared exclusion. No classifier decisions."""
    if not labels:
        return "no reference"
    if not all(NUMBER.fullmatch(x) for x in labels):
        return "non-numeric target"
    positions = {}
    seen = set()
    for m in context_reader.contextualize(t):
        for key,a,b in m.codes:
            if key not in labels:
                continue
            if t[a:b] != key or not NUMBER.fullmatch(key):
                return "non-literal"
            if (t[max(0,a-1):a] in {"–","-","—"} or t[b:b+1] in {"–","-","—"}):
                return "range or compound"
            positions[a] = (b,key)
            seen.add(key)
    if seen != set(labels):
        return "missing literal"
    # Preserve identity across repeated mentions and reject collisions with
    # every standalone number in the passage, including dates and platforms.
    wanted = sorted(k.translate(table) for k in labels)
    if set(wanted) & set(re.findall(r"[0-9]+",t)):
        return "number collision"
    result = t
    for a,(b,key) in sorted(positions.items(),reverse=True):
        result = result[:a] + key.translate(table) + result[b:]
    if len(result) != len(t) or result == t:
        raise ValueError("Invalid transformation")
    return result,wanted


def paired(rows):
    results = []
    skipped = Counter()
    for item in rows:
        t = item["text"]
        for n,table in enumerate(TABLES):
            sample = change(t,item["expected"],table)
            if isinstance(sample,str):
                skipped[sample]+=1
                continue
            new,wanted = sample
            results.append(dict(id=item["id"],variant=n,
                sha256=hashlib.sha256(new.encode()).hexdigest(),expected=wanted,
                **{name:r.predict(new,WEIGHTS)["model"] for name,r in READERS.items()}))
    return dict(rows=results,skipped=dict(skipped),sources=len(rows))


def summarize(result):
    rows = result["rows"]
    if not rows or len(rows)+sum(result["skipped"].values()) != result["sources"]*len(TABLES):
        raise ValueError("Incomplete swap audit")
    if len({(r["id"],r["variant"]) for r in rows}) != len(rows):
        raise ValueError("Repeated swap")
    summary = {}
    for key in READERS:
        summary[key]=context_eval.metrics((set(r["expected"]),set(r[key])) for r in rows)
    lost = [r["id"] for r in rows if (set(r["baseline"]) & set(r["expected"]))-set(r["release"])]
    if lost:
        raise ValueError("Earlier correct ID lost on changed input")
    return dict(passages=len({r["id"] for r in rows}),variants=len(rows),**summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",action="store_true")
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    if args.record and not args.captures:
        parser.error("Recording requires local texts")
    if args.captures:
        from tools.map_study import sources
        changed = paired([x for s in sources() for x in s])
        changed["metrics"]=summarize(changed)
        if args.record:
            with (DATA/"id-swaps.json").open("x", encoding="utf-8",newline="\n") as f:
                json.dump(changed,f,indent=2)
                f.write("\n")
        if changed != context_eval.read("id-swaps"):
            raise ValueError("Original swap results changed")
    saved = context_eval.read("id-swaps")
    if saved["metrics"] != summarize(saved):
        raise ValueError("Totals differ")
    # Also execute the transformation in a public checkout without raw text.
    for table in TABLES:
        t = "At exit 6, lift 43 is closed. Use lift 28 near platform 2."
        actual, expected = change(t,["28"],table)
        if actual != t.replace("28","28".translate(table)) or location_reader.predict(actual,WEIGHTS)["model"] != expected:
            raise ValueError("Changed the wrong number")
    print("Counterfactual ID swaps on familiar language",saved["metrics"])


if __name__ == "__main__":
    main()
