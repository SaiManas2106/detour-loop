"""Reproduce the separately labeled 2025 archive challenge without network calls."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import engine
from tools import evaluate,watch

SAMPLE='627cff7c3bf67d586a490252f9e373e76db7a0a34fbe416c614f2fbb8d8f1277'
FIRST=ROOT/'data/transfer.json'
TARGET=ROOT/'data/transfer-retest.json'

def load():
    raw=(ROOT/'data/new_sample.json').read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(raw).hexdigest()!=SAMPLE:
        raise ValueError('Frozen 2025 sample changed.')
    cases=json.loads(raw)
    known=json.loads((ROOT/'data/advisories.json').read_text(encoding='utf-8-sig'))
    prior=json.loads((ROOT/'data/holdout.json').read_text(encoding='utf-8-sig'))
    seen={r['id'] for r in known}|{r['id'] for c in prior for r in c['rows']}
    for case in cases:
        ids={r['id'] for r in case['rows']}
        if len(ids)!=2 or ids & seen or any(r['modified']>case['at'] for r in case['rows']):
            raise ValueError('Overlapping or invalid case.')
        seen.update(ids)
    return cases

def metrics(rows,method):
    tp=fp=fn=exact=0
    disagreements=[]
    for row in rows:
        wanted={tuple(e) for e in row['expected']}
        found={tuple(e) for e in row[method]}
        tp+=len(found & wanted)
        fp+=len(found-wanted)
        fn+=len(wanted-found)
        exact+=int(found==wanted)
        if found!=wanted:
            disagreements.append(dict(id=row['id'],extra=sorted(found-wanted),missed=sorted(wanted-found)))
    return dict(tp=tp,fp=fp,fn=fn,exact=exact,precision=evaluate.ratio(tp,tp+fp),
                recall=evaluate.ratio(tp,tp+fn),disagreements=disagreements)

def compare(cases, *, use_headers=True):
    details=[]
    for case in cases:
        rows,at=case['rows'],case['at']
        simple=evaluate.baselines(rows,at)
        result=engine.inspect(rows,at,use_headers=use_headers)
        bounded=evaluate.edges(result['conflicts'])
        possible=evaluate.edges(result['possible'])
        triage=watch.review(rows,at,{'lift':rows[0]['lift']},use_headers=use_headers)
        states={r['lift']:r['state'] for r in result['notices']}
        target={tuple(e) for e in case['expected']}
        strict={e for e in target if all(states[k]=='active' for k in e)}
        details.append(dict(id=case['id'],expected=sorted(target),expected_bounded=sorted(strict),
                            review=sorted(bounded|possible),bounded=sorted(bounded),possible=sorted(possible),
                            number=sorted(simple['number']),number_as_of=sorted(simple['number_as_of']),
                            watch=sorted(evaluate.edges(triage['conflicts']+triage['possible']))))
    methods=['number','number_as_of','review','watch']
    strict=[dict(d,expected=d['expected_bounded']) for d in details]
    clear=[d for d in details if d['id']!='Y25-37']
    return dict(sample=SAMPLE,cases=len(details),positives=sum(bool(d['expected']) for d in details),
                links=sum(len(d['expected']) for d in details),
                metrics={m:metrics(details,m) for m in methods},bounded=metrics(strict,'bounded'),
                without_ambiguous_pair={m:metrics(clear,m) for m in methods},details=details)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true',help='Create a new record only if absent')
    args=parser.parse_args()
    saved=FIRST.read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(saved).hexdigest()!='0b08f6b4c10d4f86b321cb075001ad5fbbcc03ef38aeb806e543cc11c1f10006':
        raise ValueError('The original measurement changed.')
    report=compare(load())
    output=json.dumps(report,indent=2)+'\n'
    if args.record:
        with TARGET.open('x',encoding='utf-8',newline='\n') as f: f.write(output)
    elif output!=TARGET.read_text(encoding='utf-8'):
        raise SystemExit('Predictions changed. Preserve the first run, inspect discrepancies separately.')
    for method,score in {**report['metrics'],'bounded':report['bounded']}.items():
        print(method,score)
    print(f"Reproduced {report['cases']} regression pairs. First run had two extra review flags. See data/transfer.json.")

if __name__=='__main__': main()
