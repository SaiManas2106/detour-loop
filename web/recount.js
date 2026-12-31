/* Independent calculations. No application imports, network, DOM or precomputed totals. */
"use strict";
const Recount = (() => {
  function check(ok, where) {
    if (!ok) throw new Error("Cannot reconcile " + where);
  }
  const eq = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  const same = (a,b) => eq([...a].sort(), [...b].sort());
  const count = (rows, condition) => rows.filter(condition).length;
  const ids = rows => rows.map(row => row.id);
  const unique = rows => [...new Set(rows)];

  function boston({advisories, trace}) {
    const source = advisories.filter(a => a.station === "maverick");
    const steps = trace.filter(s => s.station === "maverick").map(s => {
      const byId = new Map();
      for (const a of source) {
        if (a.modified <= s.at && (!byId.has(a.id) || a.modified > byId.get(a.id).modified)) byId.set(a.id,a);
      }
      const known = [...byId.values()].filter(a => a.closed === null && a.start <= s.at);
      const exits = known.filter(a => a.end === null || s.at < a.end).flatMap(a => {
        // Only a hand check of the two published Maverick exit sentences.
        const match = /^To exit, use Maverick Elevator (\d+)\b/.exec(a.text);
        return match ? [{id:a.id, lift:a.lift, to:match[1], sentence:a.text.split(". ")[0]+"."}] : [];
      });
      const links = exits.filter(e => exits.some(f => f.lift === e.to && f.to === e.lift && f.id !== e.id));
      check(same(links.map(e => e.lift+"/"+e.to),s.references.map(r => r.join("/"))), "exit references");
      return {...s, known, exits};
    });
    check(steps.length === 4 && steps[0].known.length === 1 && steps[1].exits.length === 2 &&
      eq(steps.map(r=>r.status),["limited","loop","unknown","updated"]) && steps[1].held.length===2 &&
      steps[3].known.length===2 && steps[3].known.every(r=>/shuttle/i.test(r.text)), "Boston steps");
    const ends = unique(steps[1].known.map(r => r.end));
    const deadline = ends[0];
    const edit = Math.min(...source.filter(r => steps[1].known.some(a => a.id === r.id && r.modified > a.modified))
      .map(r => r.modified));
    check(ends.length === 1 && steps[1].at < deadline && deadline < steps[2].at &&
      edit > steps[2].at && edit <= steps[3].at && eq(steps[1].known,steps[2].known) &&
      same(steps[1].held,steps[2].recheck), "Boston chronology");
    const observations = trace.length;
    const connectors = ["connected","cached","idle"].map(key => count(trace,s => s.connector === key));
    check(connectors.reduce((a,b)=>a+b) === observations, "search history");
    return {steps,deadline,edit,summary:{gapSeconds:edit-deadline,observations,connectors,
      ranks:trace.reduce((n,s) => n+s.hits.length,0)}};
  }

  // A date counts once per alert. Only the version still in force can trigger it.
  function timeline({year, rows}) {
    const stop = Date.UTC(year === 2026 ? year : year+1,year === 2026 ? 11 : 0,year === 2026 ? 28 : 1)/1000;
    const totals = {alerts:0,updates:0,dates:0,merged:0,obsolete:0,start:0,end:0,quiet:0};
    const examples = [];
    for (const [id,versions] of Object.entries(rows)) {
      totals.alerts++;
      totals.updates += versions.length;
      const announced = new Map(), valid = new Map();
      const published = versions.map(row => row[0]);
      for (const [i,[t,closed,start,end,lift]] of versions.entries()) {
        const next = published[i+1] ?? stop;
        check(t >= Date.UTC(year,0,1)/1000 && t < next, "publication order "+id);
        if (closed !== null || start === null || (end !== null && end <= start)) continue;
        for (const [kind,due] of [["start",start],["end",end]]) {
          if (due === null || due <= t || due >= stop) continue;
          announced.set(due,{id,lift,t,due,kind,next:published[i+1] ?? null});
          if (due < next) valid.set(due,kind);
        }
      }
      for (const [due,item] of announced) {
        totals.dates++;
        const outcome = published.includes(due) ? "merged" : valid.get(due) ?? "obsolete";
        totals[outcome]++;
        examples.push({...item,outcome});
        if (valid.has(due) && due+3600 < stop &&
            ![...published,...valid.keys()].some(at => at>due && at<=due+3600)) totals.quiet++;
      }
    }
    return {year,totals,examples};
  }

  function reminders(years) {
    const periods = years.map(timeline);
    const summary = {};
    for (const {totals} of periods) {
      for (const [key,x] of Object.entries(totals)) summary[key] = (summary[key] || 0)+x;
    }
    check(summary.dates === summary.merged+summary.obsolete+summary.start+summary.end, "reminder accounting");
    return {periods,summary};
  }

  function drafts({trace,lines,labels,changes,ambiguous},strict=false) {
    const cases = Object.entries(labels).map(([station,label]) => {
      const step = trace.filter(r => r.station === station)[1];
      const pool = lines.filter(r => r.station === station);
      check(step.at === label.at && pool.length === label.total, "review point "+station);
      const leads = changes.filter(r => r.station === station && r.step === 1);
      for (const r of leads) check(step.hits[r.rank-1]?.id === r.id, "extra lead "+r.id);
      const shown = unique([...step.held,...step.recheck,...step.suggestions,...ids(leads)]);
      const relevant = label.expected.filter(id => !strict || !ambiguous.includes(id));
      check([...shown,...relevant,...label.id_alias].every(id => ids(pool).includes(id)), "draft IDs");
      return pool.map(({id,text}) => ({
        station,id,text,shown:shown.includes(id),relevant:relevant.includes(id),
        simple:label.id_alias.includes(id) || (/\b(?:lift|elevator)s?\b/i.test(text) && !/\d/.test(text)),
        action:step.held.includes(id) ? "Hold" : step.recheck.includes(id) ? "Recheck" :
          shown.includes(id) ? "Check" : "Skip"
      }));
    }).flat();
    check(same(ids(cases),ids(lines)), "draft pool");
    return {cases,summary:{lines:cases.length,shown:count(cases,x=>x.shown),relevant:count(cases,x=>x.relevant),
      found:count(cases,x=>x.shown && x.relevant),extra:count(cases,x=>x.shown && !x.relevant),
      ruleDifferences:count(cases,x=>x.simple !== x.shown)}};
  }

  // Local BM25. Stable source order breaks equal scores, including zero scores.
  function words(docs,query) {
    const tokens = s => s.toLowerCase().match(/[\p{L}\p{N}_]+/gu) || [];
    const texts = docs.map(d=>tokens(d.text));
    const mean = texts.reduce((n,t)=>n+t.length,0)/texts.length;
    const terms = unique(tokens(query)).map(q => {
      const df = count(texts,t=>t.includes(q));
      return {q,weight:Math.log(1+(texts.length-df+0.5)/(df+0.5))};
    });
    return texts.map((t,i) => {
      let score=0;
      for (const {q,weight} of terms) {
        const f=count(t,v=>v===q);
        score+=weight*f*2.2/(f+1.2*(0.25+0.75*t.length/mean));
      }
      return {id:docs[i].id,score};
    }).sort((a,b)=>b.score-a.score).map(r=>r.id);
  }

  function comparisons({questions,docs,hits}) {
    check(unique(ids(docs)).length === docs.length && unique(ids(questions)).length === questions.length &&
      same(ids(questions),Object.keys(hits)), "search inventory");
    return questions.map(q => {
      const pool=docs.filter(d=>d.station === q.station);
      const found=hits[q.id];
      check(pool.length === 12 && same(ids(found),ids(pool)) &&
        q.expected.every(id=>ids(pool).includes(id)), "station pool "+q.id);
      for (const [i,h] of found.entries()) {
        const ranks=[h.ranks.bm25,h.ranks.semantic].filter(n=>n!==null);
        const score=ranks.reduce((s,n)=>s+1/(60+n),0);
        check(ranks.length && ranks.every(n=>Number.isInteger(n) && n>0 && n<=pool.length) &&
          Math.abs(score-h.score)<1e-8 && (!i || h.score<=found[i-1].score), "recorded ranks "+q.id);
      }
      return {...q, pine:ids(found), word:words(pool,q.query)};
    });
  }

  function compare(rows,k) {
    check(Number.isInteger(k) && k>0 && k<=12, "reading limit");
    const result={both:0,pineOnly:0,wordOnly:0,neither:0,absent:0};
    for (const r of rows) {
      if (!r.expected.length) { result.absent++; continue; }
      const covers = list=>r.expected.every(id=>list.slice(0,k).includes(id));
      if (covers(r.pine)) result[covers(r.word) ? "both" : "pineOnly"]++;
      else result[covers(r.word) ? "wordOnly" : "neither"]++;
    }
    return {...result,answerable:rows.length-result.absent,pine:result.both+result.pineOnly,
      word:result.both+result.wordOnly};
  }

  function coverage(panel) {
    const languages=unique(panel.map(p=>p.lang)).sort();
    const rounds=unique(panel.map(p=>p.key.split("/")[0])).length;
    check(unique(panel.map(p=>p.key)).length===panel.length,"passage keys");
    const stats = rows => ({total:rows.length,first:count(rows,r=>eq(r.first,r.reference)),
      replay:count(rows,r=>eq(r.reading,r.reference))});
    return {groups:languages.map(lang=>({lang,...stats(panel.filter(p=>p.lang===lang))})),
      summary:{rounds,languages:languages.length,...stats(panel)}};
  }

  function speed({counts,full_ms,cached_ms}) {
    const median = v => {
      check(v.length>0 && v.every(n=>n>0 && Number.isFinite(n)), "benchmark");
      const x=[...v].sort((a,b)=>a-b);
      return (x[Math.floor((x.length-1)/2)]+x[Math.floor(x.length/2)])/2;
    };
    check(counts.reads === counts.parses+counts.reused && full_ms.length===cached_ms.length,"cache totals");
    return {checks:counts.observations,runs:full_ms.length,fullMs:median(full_ms),cachedMs:median(cached_ms)};
  }

  function run(records) {
    const trip=boston(records), clock=reminders(records.years);
    const review=drafts(records), strict=drafts(records,true);
    const questions=comparisons(records), languages=coverage(records.panel);
    const summary={boston:trip.summary,reminders:clock.summary,drafts:review.summary,strict:strict.summary,
      search:compare(questions,2),languages:languages.summary,speed:speed(records.workload)};
    return {trip,clock,review,strict,questions,languages,summary};
  }

  return {run,compare,timeline};
})();
if (typeof module !== "undefined" && module.exports) module.exports=Recount;
