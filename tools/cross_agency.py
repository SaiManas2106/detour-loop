"""Audit new agency results without embedding archived text in the repository."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from language import RX, references
from tools.agency_eval import interval
from tools.language_eval import metrics

SIXTH={k:re.compile(v,re.I) for k,v in json.loads(
    (ROOT/"tools"/"sixth_language.json").read_bytes()).items()}
SEVENTH={k:re.compile(v,re.I) for k,v in json.loads(
    (ROOT/"tools"/"seventh_language.json").read_bytes()).items()}
EIGHTH={k:re.compile(v,re.I) for k,v in json.loads(
    (ROOT/"tools"/"eighth_language.json").read_bytes()).items()}
LOCKS={
    "confirm":("23e8cf3a6d40c44964f2ea3a0d6b760d2c99035be71ac6919c410ba3fd01e5ce",
               "8da29ef1f0535f3782ba2d9b68132bb3023eeda781b238de58eecf687818177b"),
    "dev":("244bbe1d8b48ad288de3a2eee55b0275045307a6bfdee4346220626a198cc253",
           "913b440214700d1b19c3f12544063baea31a56dcc6df7473b5d5132d714d480c"),
    "test":("3b2593180612819963e421abf5d52ecc4e0b10548cb4c002d6ca2474cf8b8448",
            "fa66ef2eff9335a32f69f13c8b63d8b2529c4f7c0eaede4fc20279797e6c61c9"),
    "sydney":("4f58de75c3ebe0511fe53ee3d60bf8a7c6c62866c3998c9242fb3f5744dce886",)
}
DATA=ROOT/"data"
PRIVATE=ROOT/"artifacts"


def read(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name} differs from first collection")
    return raw


def inputs(part):
    locks=LOCKS[part]
    if part=="sydney":
        rows=json.loads(read(PRIVATE/"intl-sydney.json",locks[0]))["records"]
        for r in rows:
            yield r["id"],r["url"],r["station"],r["text"],r["alternative_ids"]
        return
    other=json.loads(read(PRIVATE/f"north-second-{part}.json",locks[1]))
    for raw in read(PRIVATE/"north-stlive"/(part+".jsonl"),locks[0]).splitlines():
        r=json.loads(raw)
        expected=sorted(set(r["expected"]+r["expected_alphanumeric"]))
        if expected!=sorted(other.pop(r["id"])):
            raise ValueError("Second reading differs on "+r["id"])
        if hashlib.sha256(r["text"].encode()).hexdigest()!=r["sha256"]:
            raise ValueError("Source changed on "+r["id"])
        yield r["id"],r["source_url"],r["station"],r["text"],expected
    if other:
        raise ValueError("Additional second readings")


def summary(rows):
    measures={}
    for name in ("baseline","revised"):
        m=metrics(rows,name)
        for key,d in [("precision",m["fp"]),("recall",m["fn"])]:
            m[key+"_interval"]=interval(m["tp"],m["tp"]+d)
        measures[name]=m
    lost={r["id"]:sorted((set(r["expected"])&set(r["baseline"]))-set(r["revised"])) for r in rows}
    return dict(cases=len(rows),stations=len({r['station'] for r in rows}),
                positives=sum(bool(r['expected']) for r in rows),
                positive_stations=len({r['station'] for r in rows if r['expected']}),
                lost={k:v for k,v in lost.items() if v},metrics=measures)


def evaluate(part,grammar=RX):
    rows=[]
    samples=[]
    for key,url,station,text,expected in inputs(part):
        def extract(grammar):
            refs=list(references(text,"",False,grammar))
            for r in refs:
                token=text[r["offset"]:r["offset"]+r["length"]]
                if re.sub(r"[\s-]","",token).upper()!=r["to"]:
                    raise ValueError("Invalid evidence span")
            return sorted({r["to"] for r in refs})
        baseline,revised=extract(SIXTH),extract(grammar)
        rows.append(dict(id=key,url=url,station=station,sha256=hashlib.sha256(text.encode()).hexdigest(),
                         expected=expected,baseline=baseline,revised=revised))
        samples.append([text,revised])
    script=r"""const fs=require('node:fs');require('./web/inspect.js');
    const data=JSON.parse(fs.readFileSync(0,'utf-8'));
    for (const [text,expected] of data) {
        const refs=[...globalThis.DetourAudit.references(text,'')];
        require('node:assert/strict').deepEqual([...new Set(refs.map(r=>r.to))].sort(),expected);
        for (const r of refs) if (text.slice(r.offset,r.offset+r.length).replace(/[\\s-]/g,'').toUpperCase()!==r.to) throw Error('Invalid span');
    }"""
    if grammar is RX:
        subprocess.run(["node","-e",script],cwd=ROOT,input=json.dumps(samples).encode(),check=True)
    return dict(batch=part,hashes=list(LOCKS[part]),summary=summary(rows),details=rows)


def verify(doc,prior):
    if doc["hashes"]!=list(LOCKS[doc["batch"]]) or doc["summary"]!=summary(doc["details"]):
        raise ValueError("Report totals or input commitments changed")
    for field in ("sha256","id"):
        ids={r[field] for r in doc["details"]}
        if len(ids)!=len(doc["details"]) or ids & {r[field] for r in prior}:
            raise ValueError("Duplicate case")
    if doc["batch"]=="test" and {r["station"] for r in doc["details"]}&{r["station"] for r in prior}:
        raise ValueError("Overlapping stations")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs",action="store_true",help="Recompute from the original private snapshots")
    parser.add_argument("--record",choices=[*LOCKS,"rerun","corrected"],help="Create a score once from the original inputs")
    args=parser.parse_args()
    prior=[]
    found=0
    for label in ("dev","sydney","test","rerun","confirm","corrected"):
        part={"rerun":"test","corrected":"confirm"}.get(label,label)
        grammar={"test":SEVENTH,"confirm":EIGHTH}.get(label,RX)
        path=DATA/f"cross-{label}.json"
        if label==args.record:
            if path.exists():
                raise ValueError("First score already recorded")
            doc=evaluate(part,grammar)
            verify(doc,prior)
            with path.open("x",encoding="utf-8",newline="\n") as f:
                json.dump(doc,f,indent=2)
                f.write("\n")
        if not path.exists():
            continue
        doc=json.loads(path.read_bytes())
        verify(doc,prior)
        if args.inputs and evaluate(part,grammar)!=doc:
            raise ValueError("Stored results differ from the original snapshot")
        if label=="dev":
            prior=doc["details"]
        if label=="rerun":
            prior=prior+doc["details"]
        found+=1
        print(label,json.dumps(doc["summary"]))
    if not args.record and found!=6:
        raise ValueError("Missing reports")
    print("Verified",found,"agency batches", "with source rerun" if args.inputs else "from stored predictions")


if __name__=="__main__":
    main()
