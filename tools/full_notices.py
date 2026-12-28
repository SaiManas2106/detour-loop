"""Evaluate complete announcements without revealing any structured lift ID."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.agency_eval import score, report, DATA, frozen, DIGESTS
from language import RX

FIFTH={k:re.compile(v,re.I) for k,v in json.loads(
    (ROOT/"tools"/"fifth_language.json").read_text(encoding="utf-8")).items()}
DIGESTS.update({
    "real-network":"8e91565f778cc6a8796522ea8feef9308fc578a46ad5951222d8064d623a1d60",
    "real-whole":"11af36e1f49448302a59e81f53247e84dc6aea8334f1c9610e57ff3c63132dee",
})


def evaluate(name, rules):
    samples=frozen(name)
    earlier=["real-boston","real-recent"]
    if name!="real-network":
        earlier.append("real-network")
    prior_ids={str(r["id"]) for k in earlier for r in frozen(k)}
    seen=set()
    for r in samples:
        key=str(r["id"])
        if key in prior_ids or key in seen or r["lift"] is not None:
            raise ValueError("Repeated alert or structured identity")
        text="\n\n".join(s for s in [r["header"],r["description"]] if s)
        if r["text"]!=text:
            raise ValueError("Combined notice differs from source fields")
        seen.add(key)
    details=[score(r,rules) for r in samples]
    return {"summary":report(details),"details":details}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    for name,rules,target in [
        ("real-network",FIFTH,"network-first"),
        ("real-network",RX,"network-rerun"),
        ("real-whole",RX,"whole-first"),
    ]:
        out=evaluate(name,rules)
        path=DATA/(target+".json")
        if args.record and not path.exists():
            with path.open("x",encoding="utf-8",newline="\n") as f:
                json.dump(out,f,indent=2)
                f.write("\n")
        if json.loads(path.read_bytes())!=out:
            raise SystemExit("Results differ. Preserve the recorded report.")
        m=out["summary"]["metrics"]["reader"]
        print(target,out["summary"]["cases"],"notices",m["tp"],"correct",m["fp"],"extra",m["fn"],"missed")


if __name__=="__main__":
    main()
