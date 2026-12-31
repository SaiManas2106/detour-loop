/* Node-only regression tests for the separate judge calculation. */
"use strict";
const assert=require("node:assert/strict");
const {inputs,page,sha}=require("./recount.cjs");
const {run,compare,timeline}=require("../web/recount.js");

const r=inputs(), result=run(r), s=result.summary;
assert.deepEqual(s.boston,{gapSeconds:11491,observations:20,connectors:[11,3,6],ranks:62});
assert.deepEqual(s.reminders,{alerts:12348,updates:31737,dates:1258,merged:15,obsolete:358,
  start:227,end:658,quiet:581});
assert.deepEqual(result.clock.periods.map(p=>p.totals.obsolete),[44,37,71,76,57,73]);
assert.deepEqual(s.drafts,{lines:22,shown:12,relevant:12,found:12,extra:0,ruleDifferences:0});
assert.deepEqual(s.strict,{...s.drafts,relevant:9,found:9,extra:3});
assert.deepEqual(s.search,{both:42,pineOnly:5,wordOnly:1,neither:4,absent:33,answerable:52,pine:47,word:43});
assert.deepEqual(s.languages,{rounds:16,languages:13,total:268,first:128,replay:226});
assert.deepEqual(s.speed,{checks:8664,runs:6,fullMs:119864.93,cachedMs:4759.07});
const limits=Array.from({length:12},(_,i)=>compare(result.questions,i+1));
assert.deepEqual(limits.map(a=>[a.pine,a.word]),[[31,26],[47,43],[50,49],[51,50],[51,50],[52,50],
  [52,50],[52,51],[52,52],[52,52],[52,52],[52,52]]);
for (const k of [0,1.3,13,NaN]) assert.throws(()=>compare(result.questions,k),/reading limit/);

// Deliberate counterexamples exercise the math after the file integrity check.
const base=Date.UTC(2025,0,1)/1000;
const active=(delay,end)=>[base+delay,null,base,base+end,"1"];
const cancel=delay=>[base+delay,base+delay,null,null,"1"];
const one=versions=>timeline({year:2025,rows:{sample:versions}});
assert.equal(one([active(0,20),cancel(19)]).examples[0].outcome,"obsolete");
assert.equal(one([active(0,20),cancel(20)]).examples[0].outcome,"merged");
assert.equal(one([active(0,20),cancel(21)]).examples[0].outcome,"end");
assert.equal(one([active(0,20),active(10,20)]).totals.dates,1);
assert.equal(one([active(0,20),active(10,30)]).totals.obsolete,1);
assert.equal(one([active(0,0)]).totals.dates,0);
assert.throws(()=>one([active(10,20),cancel(0)]),/publication order/);
assert.throws(()=>run({...r,advisories:r.advisories.filter(a=>a.id!=="695484")}),/references/);
assert.throws(()=>run({...r,trace:r.trace.slice(1)}),/Boston/);
assert.throws(()=>run({...r,lines:r.lines.slice(1)}),/draft|review/);
assert.throws(()=>run({...r,changes:[{...r.changes[0],rank:1}]}),/extra lead/);
const extra=run({...r,changes:[]});
assert.equal(extra.summary.drafts.found,10);
const q=structuredClone(r.hits);
q.glenR04[0].score=0;
assert.throws(()=>run({...r,hits:q}),/recorded ranks/);
q.glenR04.pop();
assert.throws(()=>run({...r,hits:q}),/station pool/);
const doc=page(r);
assert.equal(sha(doc),"5c14ce65d5bebe787ea3bfddfbac7e8e904f3ae6218067b63de750cd52237994",
  "The rebuilt verifier differs from the reviewed page");
const block=doc.match(/<script id="records" type="application\/json" data-hash="(\w+)">([^<]+)<\/script>/);
assert(block && sha(block[2])===block[1]);
assert.deepEqual(run(JSON.parse(block[2])).summary,s);
assert(!doc.includes("@@") && !/<script[^>]+src=/.test(doc));
assert(page({...r,test:"</script>"}).includes("\\u003c/script>"));
console.log("Recount passed for "+Object.keys(r.files).length+" files, 12 reading limits, both label sets, changed inputs and timing boundaries.");
