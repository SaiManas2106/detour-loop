"""Measure draft search separately from the evidence that supports a hold."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pinecone_gateway as gateway
from retrieval_guard import suggestions
from draft_match import select

QUERY_HASH='bb6f14341579ae728d89bceb4409ac49fded1436435ef49b28beb1a4b1638802'
QUERIES=ROOT/'data/editor-queries.json'
REPORT=ROOT/'data/search-transfer.json'
HARD=ROOT/'data/editor-challenge.json'
CHALLENGE=ROOT/'data/search-challenge.json'
HARD_HASH='a269c452ce7dcdf184e8595a22fc6848e6640af6ab5aea685511ab5127a3e7fb'
CORPUS='editor-8b93db2db51a52b22b76e6c3b451b8a1d6e7750a37a1aec3e2cac9ad472f5b91'
METHODS=('bm25','semantic','hybrid')

def questions(hard=False):
    raw=(HARD if hard else QUERIES).read_bytes().replace(b'\r\n',b'\n')
    if hashlib.sha256(raw).hexdigest()!=(HARD_HASH if hard else QUERY_HASH):
        raise ValueError('The original questions changed.')
    docs,tag=gateway._corpus()
    rows=json.loads(raw)
    if tag!=CORPUS or len({q['id'] for q in rows})!=20 or len(rows)!=20:
        raise ValueError('Changed index or prompt IDs.')
    for q in rows:
        if q['station'] not in gateway.STATIONS or any(docs[k]['station']!=q['station'] for k in q['expected']):
            raise ValueError('Invalid draft label.')
    return rows,docs

def ranking(hits,method):
    if method=='hybrid':
        return [r['id'] for r in hits]
    pairs=sorted((r['ranks'][method],r['id']) for r in hits if r['ranks'][method] is not None)
    if [rank for rank,_ in pairs]!=list(range(1,len(pairs)+1)):
        raise ValueError('Incomplete clause ranking.')
    return [doc for _,doc in pairs]

def score(rows,docs,hits,hard=False):
    if set(hits)!={q['id'] for q in rows}:
        raise ValueError('Incomplete result set.')
    results=[]
    for q in rows:
        returned=hits[q['id']]
        if len(returned)!=len({r['id'] for r in returned}) or any(
                docs[r['id']]['station']!=q['station'] for r in returned):
            raise ValueError('Unexpected search result set.')
        ranks={}
        for name in METHODS:
            ids=ranking(returned,name)
            ranks[name]=dict(first_match=next((i for i,k in enumerate(ids,1) if k in q['expected']),None),
                             returned=len(ids),top=ids[:2])
        group='control' if not q['expected'] else 'numbered' if re.search(r'\d',q['query']) else 'wording'
        results.append(dict(id=q['id'],group=group,ranking=ranks))
    summary={}
    for group in ('answerable','wording','numbered','control'):
        subset=[r for r in results if (r['group']!='control' if group=='answerable' else r['group']==group)]
        if not subset: continue
        scores={'n':len(subset)}
        for name in METHODS:
            if group=='control':
                scores[name]=dict(any_result=sum(bool(r['ranking'][name]['returned']) for r in subset))
                continue
            positions=[r['ranking'][name]['first_match'] for r in subset]
            scores[name]=dict(top1=positions.count(1),top2=sum(p in (1,2) for p in positions),
                              mrr=round(sum(1/p for p in positions if p)/len(positions),4))
        summary[group]=scores
    if hard:
        retained=unsupported=0
        for q,r in zip(rows,results):
            selected=suggestions(q['query'],docs,hits[q['id']])
            r['filtered']=selected
            retained+=int(any(s['id'] in q['expected'] for s in selected))
            unsupported+=int(bool(selected) and not q['expected'])
        summary['filtered']=dict(relevant_top2=retained,unsupported_any=unsupported)
    return dict(corpus=CORPUS,questions_sha256=HARD_HASH if hard else QUERY_HASH,
                summary=summary,results=results,hits=hits)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hard',action='store_true',help='Use the second, paraphrased challenge')
    parser.add_argument('--inspect',action='store_true',help='Show every raw Pinecone hit after suggestions')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--live',action='store_true',help='Run the frozen synthetic prompts through a private Sprite')
    mode.add_argument('--lookup',choices=gateway.STATIONS,help='Search a station using a public query on standard input')
    args=parser.parse_args()
    if args.inspect and not args.lookup:
        parser.error('--inspect requires --lookup')
    if args.live or args.lookup:
        if os.getenv('DETOUR_PINECONE')!='hybrid':
            parser.error('Requires a configured private Sprite in hybrid mode.')
    if args.lookup:
        print('Enter a public issue description to send to Pinecone. Never enter private text.',file=sys.stderr)
        query=sys.stdin.readline(403).strip()
        if not 1<=len(query)<=400:
            parser.error('Use 1–400 characters.')
        docs,_=gateway._corpus()
        found=gateway.search(query,args.lookup)
        print('Candidates for inspection only. Verify each against its source.')
        chosen=select(query,docs,found)
        if not chosen:
            print('No supported suggestion. Inspect the original drafts manually.')
        for r in chosen:
            print(r['id'],docs[r['id']]['text'],'Shared concepts',', '.join(r['evidence']))
        if args.inspect:
            print('Original station ranking for manual inspection. Entries can be unrelated.')
            for rank,r in enumerate(found,1):
                print(rank,r['id'],docs[r['id']]['text'])
        return
    rows,docs=questions(args.hard)
    if args.live:
        # Only send the station and question. Exclude IDs, labels and rationales.
        hits={q['id']:gateway.search(q['query'],q['station']) for q in rows}
        print(json.dumps(score(rows,docs,hits,args.hard),indent=2))
    else:
        stored=json.loads((CHALLENGE if args.hard else REPORT).read_text(encoding='utf-8-sig'))
        report=score(rows,docs,stored['hits'],args.hard)
        if report!=stored:
            raise SystemExit('Recorded search results differ from recomputed results.')
        print(json.dumps(report['summary'],indent=2))
        print('All 20 editor questions reproduced from the recorded ranks.')

if __name__=='__main__':
    try: main()
    except (ValueError,gateway.GatewayError) as exc: raise SystemExit(str(exc)) from None
