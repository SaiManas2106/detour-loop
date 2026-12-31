"""Stateful editorial agent. Archive time and user review time are separate."""
import hashlib
import json
import os
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from threading import Lock

import engine
import revisions
from review_value import additional
import pinecone_gateway as gateway

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'

def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8-sig"))

ADVISORIES = read('advisories.json')
DRAFTS = read('bulletins.json')
STUDIES=('impact','workload','results','incidence','retrieval','live','bm25','south-station','new_sample',
         'transfer','transfer-retest','confirmation','confirmation-results',
         'editor-queries','editor-challenge','search-transfer','search-challenge','bulletins')

def recorded_station_search():
    """Join saved predictions with reference keys only for the offline UI."""
    from editor_leads import select
    rows = []
    for split in ("test", "dev"):
        name = f"wide-{split}"
        inputs = read(name + ".json")
        docs = {d["id"]: d for d in inputs["docs"]}
        ranks = read(name + "-hits.json")["hits"]
        scores = read(name + "-scores.json")["results"]
        for q, score in zip(inputs["questions"], scores, strict=True):
            if (q["id"] != score["id"] or q["station"] != score["station"]
                    or q["expected"] != score["expected"]):
                raise ValueError("Mismatched search case")
            pool = [docs[h["id"]] for h in ranks[q["id"]]]
            if len({d["id"] for d in pool if d["station"] == q["station"]}) != 12:
                raise ValueError("Incomplete station ranking")
            rerun = select(q["query"], {d["id"]: d for d in pool}, ranks[q["id"]])
            rows.append(dict(**q, docs=pool, split=split, previous=score["previous"],
                             retest=[r["id"] for r in rerun],
                             selected=score["selected"], evidence=score["evidence"], bm25=score["bm25"]))
    if (DATA / "hold9-scores.json").exists():
        all_docs = {d["id"]: d for d in read("wide-dev.json")["docs"] + read("wide-test.json")["docs"]}
        scores = read("hold9-scores.json")["results"]
        ranks = read("hold9-hits.json")["hits"]
        for q, score in zip(read("hold9.json"), scores, strict=True):
            pool = [all_docs[h["id"]] for h in ranks[q["id"]]]
            if (q["id"] != score["id"] or q["expected"] != score["expected"]
                    or len({d["id"] for d in pool if d["station"] == q["station"]}) != 12):
                raise ValueError("Mismatched follow-up")
            rows.append(dict(**q, docs=pool, split="follow", previous=score["first_filter"],
                             selected=score["selected"], evidence=score["evidence"], bm25=score["bm25"]))
    return rows


def public_studies():
    from archive_check import example
    from station_watch import overview
    from notice_demo import fixtures, exit_examples, copy_demo, archive_demo, prose_evidence, group_evidence, arrival_demo
    studies={k:read(k+'.json') for k in STUDIES if (DATA/(k+'.json')).is_file()}
    studies["station_watch"]=overview(read("station-index.json")["stations"],read("station-retest.json"))
    studies["arrival_demo"]=arrival_demo(read("arrival-edits.json"))
    studies["copy_demo"]=copy_demo(read("copy-sources.json"),read("copy-decisions.json"))
    studies["copy_demo"]["archive"]=archive_demo(
        read("swap-status.json"),read("swap-scale.json"),read("swap-paired.json"))
    studies["reader_examples"]=fixtures(prose_evidence(
        read("prose-first.json"),read("prose-retest.json"),read("paraphrases-first.json")),
        instructions=read("instruction-retest.json"),
        groups=group_evidence(read("assistance-regions-first.json"), read("assistance-regions-retest.json")))
    places = read("role-retest.json")["location-holdout"]["retest"]
    source = next(s for x,s in zip(read("location-holdout.json"),places,strict=True) if x["id"]=="fresh22-7")
    studies["exit_examples"]=exit_examples(source)
    studies["archive_example"]=example(read("context-transfer.json"),read("context-transfer-scores.json")["rows"])
    studies["reader_retests"]={area:{k:group[k] for k in ("notice","context","cases")}
                               for area,group in read("context-known.json").items()}
    studies["attention"]=read("attention-results.json")
    schedules=read("review-schedules.json")
    studies["schedules"]={k:schedules[k] for k in ("example","summary","eligible")}
    from detour_steps import scenario
    studies["busan"] = scenario(read("busan.json"))
    studies["busan"]["integrity"] = read("busan-review.json")
    from draft_shift import exercise
    studies["shift"] = exercise()
    from review_workload import workload, measure, select
    studies["shift"]["field"] = workload(read("assistance-nordic.json"),
                                         read("assistance-nordic-results.json"))
    labels = read("assistance-priority.json")
    readings = read("assistance-priority-results.json")
    studies["shift"]["norway"] = {
        key: measure(*select(labels, readings, lambda row: row["mode"] in modes))
        for key, modes in (("all", ("surface", "air")), ("surface", ("surface",)))
    }
    studies["timing"]=read("revision-results.json")["all"]
    studies["changed_ids"]=read("revision-examples.json")
    studies["revision_scores"]=read("revision-readings.json")["metrics"]
    if (DATA/'wide-test-scores.json').is_file():
        studies['wide'] = recorded_station_search()
        studies['depth'] = read("review-depth.json")
    if (DATA/'lookup-final.json').is_file():
        from draft_match import select
        docs={d['id']:d for d in DRAFTS}
        studies['directory']=read('guide-test.json')['summary']['metrics']
        studies['lookups']=[]
        for prompts,ranks in [('editor-challenge','search-challenge'),('editor-queries','search-transfer'),
                              ('fresh-search','fresh-hits'),('final-search','final-hits'),
                              ('transfer-search','transfer-hits'),('release-search','release-hits')]:
            hits=read(ranks+'.json')['hits']
            for q in read(prompts+'.json'):
                found=hits[q['id']]
                # The selector only receives question text, candidate ranks and
                # the bulletin corpus. Reference answers are display-only.
                suggestions=select(q['query'],docs,found)
                studies['lookups'].append(dict(question=q,chosen=suggestions,
                    raw=[h['id'] for h in found],batch=prompts))
    if (DATA/'cross-corrected.json').is_file():
        studies['transfer_scores']={}
        for key in ('dev','test','rerun','confirm','corrected','sydney'):
            group=read('cross-'+key+'.json')['summary']
            studies['transfer_scores'][key]={method:{k:m[k] for k in
                ('exact','tp','fp','fn','precision','recall')} for method,m in group['metrics'].items()}
    # Only aggregate evaluation data belong in the desk. Keep held-out
    # directions and individual answers out of the editable examples.
    if (DATA/'language-passenger.json').is_file():
        final=read('language-passenger.json')['sets']
        first=read('language-results.json')['sets']
        second=read('language-current.json')['sets']
        studies['language']={}
        for key in ('passenger-eval','english-test','english-final','external-test'):
            sample=final[key]
            prior=first.get(key,second.get(key,sample))
            def totals(row):
                return {k:v for k,v in row.items() if k!='failed_ids'}
            studies['language'][key]=dict(cases=sample['cases'],
                first=totals(prior['metrics']['upgraded']),
                metrics={k:totals(v) for k,v in sample['metrics'].items()})
    if (DATA/'whole-first.json').is_file():
        studies['agency']={}
        for name in ('agency-results','refined-results','network-first','network-rerun','whole-first'):
            data=read(name+'.json')
            group=data['groups']['all'] if 'groups' in data else data['summary']
            measures=group['metrics']['reader']
            studies['agency'][name]=dict(cases=group['cases'],
                **{k:measures[k] for k in ('exact','tp','fp','fn','precision','recall')})
        synthetic=read('language-regression.json')['sets']['passenger-eval']
        studies['language']['passenger-eval']['regression']=synthetic['metrics']['upgraded']['exact']
    if (DATA/'forecast.json').is_file():
        studies['forecast']=read('forecast.json')['splits']
    return studies
LOCK = Lock()
SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
 station TEXT, rev TEXT, at INTEGER, status TEXT, held TEXT, PRIMARY KEY (station,rev));
CREATE TABLE IF NOT EXISTS decisions (
 station TEXT, rev TEXT, checked INTEGER, PRIMARY KEY(station,rev));
CREATE TABLE IF NOT EXISTS retrieval (
 mode TEXT, station TEXT, query TEXT, hits TEXT, PRIMARY KEY(mode,station,query));
"""

def fingerprint(doc):
    return hashlib.sha256(json.dumps(doc,sort_keys=True).encode()).hexdigest()[:20]

def actions(check):
    notices=check['notices']
    if check['status']=='updated':
        return 'Review the revised wording', 'Both notices now mention a shuttle. Check the quoted update before changing the draft.'
    if check['status']=='loop':
        return 'Hold conflicting directions', 'Each notice redirects readers to a lift the other lists as unavailable.'
    if check['status']=='conflict':
        return 'Hold the affected instruction', 'The exit advice references a lift in another closure notice. Check the specific leg, including any alternatives.'
    if check['status']=='unknown':
        if all(n['state']=='withdrawn' for n in notices):
            return 'Check for fresh information','These notices have been withdrawn. Withdrawal alone does not establish that service resumed.'
        return 'Wait for fresh evidence','The available time windows do not support a current conclusion. Keep earlier holds under review.'
    return 'Verify the fallback', 'The selected notices show no matching conflict at this time. Other sources may be missing.'

def search(db, station, result):
    mode=os.getenv('DETOUR_PINECONE','')
    query=engine.query_for(result)
    if not mode: return [], 'local'
    if not query: return [], 'idle'
    key=fingerprint([DRAFTS,query])
    found=db.execute('SELECT hits FROM retrieval WHERE mode=? AND station=? AND query=?',
                     (mode,station,key)).fetchone()
    if found:
        return json.loads(found[0]),'cached'
    try:
        hits=gateway.search(query,station)
    except gateway.GatewayError:
        return [],'unavailable'
    if not hits: return [],'empty'
    db.execute('INSERT OR IGNORE INTO retrieval VALUES (?,?,?,?)',(mode,station,key,json.dumps(hits)))
    return hits,'connected'

def assess(station, at, reader=None, *, search_db=None):
    """Same as-of decision for both recorded observations and local watch checks."""
    rows=[r for r in ADVISORIES if r['station']==station]
    result=engine.inspect(rows,at,reader=reader)
    notes=[r for r in DRAFTS if r['station']==station]
    hits,mode=search(search_db,station,result) if search_db is not None else ([], 'local')
    annotated=engine.annotate(result,station,notes,hits)
    return result,annotated,additional(result,annotated),mode

def review(connection, station, at, remote=True, reader=None):
    # Keep the original timestamped observation keys for saved desk reviews.
    result,annotated,leads,mode=assess(station,at,reader,search_db=connection if remote else None)
    holds=[line['id'] for line in annotated if line['action']=='hold']
    key=fingerprint([result,annotated,leads] if leads else [result,annotated])
    with connection:
        connection.execute("INSERT OR IGNORE INTO reviews VALUES(?,?,?,?,?)",
                           (station,key,at,result['status'],json.dumps(holds)))
    checked=connection.execute('SELECT checked FROM decisions WHERE station=? AND rev=?',
                               (station,key)).fetchone()
    title,why=actions(result)
    result.update(station=station,drafts=annotated,additional_review=leads,version=key,checked=bool(checked and checked[0]),
                  connector=mode,method=os.getenv('DETOUR_PINECONE','') if mode in ('connected','cached') else '',
                  title=title,why=why)
    return result

class Desk:
    def __init__(self, path):
        self.reader=engine.InstructionCache()
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(self.connect()) as db:
            db.executescript(SCHEMA)

    def connect(self):
        return sqlite3.connect(self.path,timeout=10)

    def run(self, station, step, decision=None, custom=None):
        """Advance through unseen observations, returning only information as of this step."""
        if station not in engine.CASES or type(step) is not int or step not in range(4):
            raise ValueError('Unknown observation')
        # A custom comparison is transient. Reject mixed operations before any
        # database work, including a search for the public watchlist.
        if custom is not None:
            if decision is not None:
                raise ValueError('Custom drafts cannot update a watchlist decision.')
            if not isinstance(custom,str) or not custom.strip() or len(custom)>1600:
                raise ValueError('Enter up to 1,600 characters.')
        times=engine.CASES[station]['times']
        with LOCK, closing(self.connect()) as db:
            history=[]
            last_notices=[]
            for i,at in enumerate(times[:step+1]):
                # Local checks on every earlier event; use connector for the selected observation.
                state=review(db,station,at,remote=i==step,reader=self.reader)
                state['source_changes']=revisions.queue(last_notices, state['notices'])
                state['next_review']=revisions.next_review(state['notices'], at)
                last_notices=state['notices']
                history.append(dict(at=at,title=state['title'],status=state['status']))
            if decision is not None:
                if decision.get('version')!=state['version'] or type(decision.get('checked')) is not bool:
                    raise ValueError('The source has changed. Check it again.')
                with db:
                    db.execute('INSERT OR REPLACE INTO decisions VALUES(?,?,?)',
                               (station,state['version'],int(decision['checked'])))
                state['checked']=decision['checked']
            if custom is not None:
                lines=[{'id':str(i),'text':s.strip()} for i,s in enumerate(
                    re.split(r'(?<=[.!?])\s+|\n+',custom.strip())) if s.strip()]
                state['custom']=engine.annotate(state,station,lines)
                # The watchlist revision describes the example draft, so a
                # custom response must not offer that token to a caller.
                state.update(checked=False, version=None)
            state.update(step=step,events=history)
            return state

    def batch(self, include_ranks=False):
        """Replay a watchlist in order. Never mix live status into historical notices."""
        for station,case in engine.CASES.items():
            previous=None
            for i in range(len(case['times'])):
                item=self.run(station,i)
                report=dict(station=station,at=item['at'],previous=previous,status=item['status'],
                            connector=item['connector'],version=item['version'],
                            references=sorted({(e['from'],e['to']) for e in item['conflicts']}))
                for field, action in [('held','hold'),('recheck','review'),('suggestions','candidate')]:
                    report[field]=[line['id'] for line in item['drafts'] if line['action']==action]
                if item['additional_review']:
                    report['additional_review']=item['additional_review']
                if include_ranks:
                    report['hits']=sorted((line['retrieval'] for line in item['drafts']
                                           if line['retrieval']),key=lambda hit:hit['position'])
                yield report
                previous=item['status']
