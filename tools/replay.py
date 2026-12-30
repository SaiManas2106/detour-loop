"""Reconstruct the recorded private run without network access or credentials."""
import base64
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import desk
import engine
import revisions
from review_value import additional
from tools import retrieve

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def research():
    """Bind the two stored comparisons to exactly the labeled examples."""
    reports = desk.public_studies()
    baseline=retrieve.evaluate()
    check(reports['retrieval']==baseline,'Local retrieval changed')
    for key,mode in [('live','hybrid'),('bm25','bm25')]:
        record=reports[key]
        check(record['corpus']==baseline['corpus'],'Unexpected bulletin version')
        union=set()
        aliases=set()
        for station,row in baseline['stations'].items():
            measured=record['stations'][station]
            check(all(measured[k]==v for k,v in row.items()),'Mismatched scenarios')
            ids={r['id'] for r in measured['top_two']}
            check(len(ids)==2 and ids<={r['id'] for r in desk.DRAFTS if r['station']==station},
                  'Unexpected station ranks')
            found=ids|set(row['id_alias'])
            check(sorted(found)==measured['pinecone_top2_union'],'Candidate IDs changed')
            union.update(found)
            aliases.update(row['id_alias'])
        positives=set().union(*(row[1] for row in retrieve.LABELS.values()))
        score=retrieve.metrics(union, positives, {r['id'] for r in desk.DRAFTS})
        score.update(mode=mode,gained=sorted((union-aliases)&positives),
                     extra_false_positives=sorted((union-aliases)-positives))
        check(record['methods']['pinecone_top2_union']==score,'Recorded score mismatch')
    return reports

def observations(trace):
    """Match all recorded version digests, decisions and query-cache transitions."""
    check(len(trace)==sum(len(c['times']) for c in engine.CASES.values()),'Incomplete run')
    results={}
    iterator=iter(trace)
    for station,case in engine.CASES.items():
        local=[r for r in desk.ADVISORIES if r['station']==station]
        drafts=[r for r in desk.DRAFTS if r['station']==station]
        history=[]
        results[station]=[]
        cache={}
        for i,at in enumerate(case['times']):
            row=next(iterator)
            state=engine.inspect(local,at)
            check((station,at,state['status'])==(row['station'],row['at'],row['status']),
                  'Station, time or decision mismatch')
            check(row['previous']==(history[-1]['status'] if history else None),'History mismatch')
            query=engine.query_for(state)
            hits=row['hits']
            check(row['connector']==('idle' if not query else 'cached' if query in cache else 'connected'),
                  'Unexpected query state')
            check(bool(hits)==bool(query),'Missing or unexpected search')
            if query:
                check(cache.setdefault(query,hits)==hits,'Cache changed')
            ids={r['id'] for r in hits}
            check(len(ids)==len(hits) and ids<={d['id'] for d in drafts},'Invalid draft IDs')
            check(all(set(h)=={'id','score','position','ranks'} and h['position']==n
                      and set(h['ranks'])=={'semantic','bm25'} for n,h in enumerate(hits,1)),
                  'Unexpected search fields')
            annotated=engine.annotate(state,station,drafts,hits)
            version=desk.fingerprint([state,annotated])
            check(version==row['version'],'Version mismatch at '+station+' '+str(at))
            for field,action in [('held','hold'),('recheck','review'),('suggestions','candidate')]:
                check(row[field]==[d['id'] for d in annotated if d['action']==action],'Action mismatch')
            edges=sorted({(e['from'],e['to']) for e in state['conflicts']})
            check([list(e) for e in edges]==row['references'],'Conflict mismatch')
            title,why=desk.actions(state)
            history.append(dict(at=at,title=title,status=state['status']))
            state.update(title=title,why=why,station=station,step=i,version=version,events=history.copy(),
                         drafts=annotated,connector=row['connector'],method='hybrid' if hits else '',
                         checked=False,recorded=True,recordedOn='2026-12-28')
            # Preserve the recorded action set and version. Report later policy separately.
            state["additional_review"] = additional(state, annotated)
            prior=results[station][-1]['notices'] if i else []
            state['source_changes']=revisions.queue(prior, state['notices'])
            state['next_review']=revisions.next_review(state['notices'], at)
            results[station].append(state)
    return results

def page():
    data=dict(cases=engine.CASES,research=research(),
              observations=observations(desk.read('sprite-trace.json')))
    raw=json.dumps(data,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    folder=ROOT/'web'
    html=(folder/'index.html').read_text(encoding='utf-8')
    css=(folder/'desk.css').read_text(encoding='utf-8')
    # Normalize line endings before encoding the inline icon across platforms.
    icon=(folder/'mark.svg').read_text(encoding='utf-8')
    mark=base64.b64encode(icon.encode('utf-8')).decode('ascii')
    policy="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'"
    html=html.replace('<head>',f'<head><meta http-equiv="Content-Security-Policy" content="{policy}">')
    html=html.replace('Detour Loop · Accessibility desk','Detour Loop · Recorded Sprite replay')
    html=html.replace('Historical incident','Recorded Sprite run')
    html=html.replace('/mark.svg','data:image/svg+xml;base64,'+mark)
    html=html.replace('<link rel="stylesheet" href="/desk.css">',f'<style>{css}</style>')
    trial=(folder/'draft_trial.css').read_text(encoding='utf-8')
    html=html.replace('<link rel="stylesheet" href="/draft_trial.css">',f'<style>{trial}</style>')
    for name in ('impact.css', 'depth.css', 'busan.css', 'shift.css'):
        content=(folder/name).read_text(encoding='utf-8')
        html=html.replace(f'<link rel="stylesheet" href="/{name}">',f'<style>{content}</style>')
    scripts='<script>globalThis.DetourRules='+json.dumps(desk.read('language.json')).replace('<',r'\u003c')+';</script>'
    for name in ('inspect.js','desk.js','draft_trial.js','lab.js','impact.js','depth.js','busan.js','shift.js'):
        html=html.replace(f'<script defer src="/{name}"></script>','')
        body=(folder/name).read_text(encoding='utf-8')
        # The recorded desk has no editable draft or watchlist write access.
        if name=='desk.js':
            body=re.sub(r'^/\*editable-begin\*/\n.*?^/\*editable-end\*/\n', '', body, flags=re.M|re.S)
            check('/*editable-' not in body and 'invalidateDraft' not in body, 'Unpaired editable block')
        scripts+='<script>'+body+'</script>'
    html=html.replace('</body>',f'<script type="application/json" id="recording">{raw}</script>{scripts}</body>')
    return html

if __name__=='__main__':
    built=page()
    path=ROOT/'artifacts'/'Detour-Loop.html'
    path.parent.mkdir(exist_ok=True)
    path.write_text(built,encoding='utf-8',newline='\n')
    print('Matched all 20 recorded decisions and both retrieval measurements. Wrote',path.name)
