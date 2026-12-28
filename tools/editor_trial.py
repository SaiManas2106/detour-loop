"""Build a local, counterbalanced human task. Never counts a run as a field result."""
import json
import hashlib
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from language import canonical, references
from tools.language_eval import load


def plan():
    rows=load("passenger-eval")
    pools=[]
    for group in [rows[:40],rows[40:]]:
        for positive in [True,False]:
            # Exclude the worked example. Selection uses no prediction outcomes.
            items=[r for r in group if bool(r["expected"])==positive and r["id"]!="ride-048"]
            pools.append(sorted(items,key=lambda r:hashlib.sha256(("desk-1|"+r["id"]).encode()).digest())[:4])
    cases=[]
    # Within each group, two of four messages per condition. Rotate groups so
    # positivity does not alternate predictably. Reverse the arm for form B.
    for i,order in enumerate(((0,3,2,1),(3,1,0,2),(1,2,3,0),(2,0,1,3))):
        for j in order:
            row=pools[j][i]
            own=canonical(row["lift"],row["lift"])
            proposed=sorted({e["to"] for e in references(row["text"],own)}-{own})
            expected=sorted({canonical(a,own) for a in row["expected"]}-{own})
            cases.append(dict(id=row["id"],source=own,text=row["text"],proposed=proposed,
                              expected=expected,hard=j>=2,assistA=bool((i+j//2+j)%2)))
    if len({c["id"] for c in cases})!=16:
        raise ValueError("Missing or repeated trial example")
    for hard in (True,False):
        for positive in (True,False):
            group=[c for c in cases if c["hard"]==hard and bool(c["expected"])==positive]
            if len(group)!=4 or sum(c["assistA"] for c in group)!=2:
                raise ValueError("Unbalanced conditions")
    return cases


def build():
    template=(ROOT/"web"/"trial.html").read_text(encoding="utf-8")
    payload=json.dumps(plan(),ensure_ascii=True,separators=(",",":")).replace("<",r"\u003c")
    if template.count("__NOTICES__")!=1:
        raise ValueError("Unexpected trial template.")
    target=ROOT/"artifacts"/"Editor-check.html"
    target.parent.mkdir(exist_ok=True)
    target.write_text(template.replace("__NOTICES__",payload),encoding="utf-8",newline="\n")


if __name__=="__main__":
    build()
    print("Built two balanced forms of 16 synthetic notices. No human trials run.")
