// Run the exact browser matcher over the archived comparisons and constructed faults.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const core = require('../web/board-match.js');
const {compare, parse, count} = core;
const archived = require('../data/relations/identity-audit.json');
const {ba, prague} = JSON.parse(execFileSync(process.env.PYTHON || 'python',
  ['-B','-c','from tools.board_review import samples;import json;print(json.dumps(samples()))'],
  {encoding:'utf8'}));

function replay(board) {
  return compare(board.refs, board.first, board.second);
}
function stops(board, side) {
  // Check all stops, even where an identical/ambiguous row was also present.
  const entries = board[side], index = new Set(entries.filter(r=>r[5]==='stopped')
    .map(r=>JSON.stringify(r.slice(0,4))));
  let correct = 0, extra = 0;
  for (const row of compare(board.refs,entries,entries)) {
    assert(row.hold);
    if (row.kind==='stopped') {
      if (index.has(JSON.stringify(row.ref.slice(0,4)))) correct++;
      else extra++;
    }
  }
  assert.equal(extra,0);
  assert.equal(correct,index.size);
  return correct;
}

function saved() {
  const jobs = replay(ba), audit = archived.review;
  const trace=core.byPosition(ba,jobs);
  assert.equal(trace.moved,69);
  assert.equal(trace.changes.length,13);
  assert.equal(trace.actual,1);
  assert.equal(trace.changes.filter(x=>x.job.kind!=='different').length,12);
  assert.equal(trace.changes.filter(x=>x.i!==x.j).length,12);
  assert.deepEqual(count(replay({...ba,second:[...ba.second].reverse()})),count(jobs));
  assert.deepEqual(count(jobs),{different:1,stopped:16,listed:98,unresolved:0});
  assert.equal(ba.refs.length,115);
  assert.equal(stops(ba,'first'),17);
  assert.equal(stops(ba,'second'),16);
  const old = jobs.filter(j=>audit['ba-'+j.ref[2]]);
  assert.equal(old.length,40);
  let flags=0;
  for(const job of old){
    const row=audit['ba-'+job.ref[2]];
    assert.equal(row.drafts[job.ref[3]],'held');
    assert.equal(job.left.stopped,Object.hasOwn(row.probes,job.ref[3]));
    if(job.left.stopped) flags++;
  }
  assert.equal(flags,17);
  const delta=jobs.filter(j=>j.kind==='different');
  assert.deepEqual(delta.map(j=>j.ref.slice(0,4)),[['Emova','1','5','1']]);
  assert(delta[0].left.stopped && !delta[0].right.stopped);
  assert.equal(prague.first.length,86);
  assert.equal(prague.second.length,86);
  assert.equal(stops(prague,'first'),1);
  assert.equal(stops(prague,'second'),2);
  const cz=replay(prague);
  assert.deepEqual(count(cz),{different:1,stopped:1,listed:82,unresolved:1});
  assert.deepEqual(cz.filter(j=>j.kind==='unresolved').map(j=>[j.ref[3],j.left.hits.length]),[['417',2]]);
  assert.equal(cz.find(j=>j.kind==='different').ref[3],'398');
  assert.equal(cz.find(j=>j.kind==='stopped').ref[3],'012');
  console.log('Buenos Aires',count(jobs),'Prague',count(cz));
}

function rotate() {
  const base=ba.first.map(r=>[...r.slice(0,5),'listed']);
  let right=0, wrong=0, absent=0;
  for (const [i,row] of base.entries()) {
    const changed=base.map((r,j)=>i===j ? [...r.slice(0,5),'stopped'] : r);
    const all=compare(ba.refs,base,changed);
    assert.deepEqual(all.filter(j=>j.kind==='different').map(j=>j.ref.slice(0,4)),[row.slice(0,4)]);
    assert.equal(all.filter(j=>j.kind==='listed').length,114);
    const shortcut=/^A([0-9]+)$/.exec(row[4])?.[1];
    if(!shortcut) absent++;
    else if(shortcut===row[3]) right++;
    else {
      assert(base.some(r=>r[1]===row[1]&&r[2]===row[2]&&r[3]===shortcut));
      wrong++;
    }
  }
  assert.deepEqual([right,wrong,absent],[95,13,7]);
  console.log('115 isolated stops, 13,110 unaffected controls. Suffix shortcut', {right,wrong,absent});
}

function edgeCases(){
  const ref = ['a','01','009','012','copy'];
  const hit = [...ref.slice(0,4),'M-1','stopped'];
  const change = (a,i,v)=>a.map((x,j)=>j===i?v:x);
  const check = (a,b) => {
    const [out] = compare([ref],a,b);
    assert(out.hold);
    return out;
  };
  for (const [i,v] of ['A','1','9','12','M-2','unknown'].entries()) {
    const other=change(hit,i,v);
    for(const job of [check([hit],[other]),check([other],[hit])]){
      assert.equal(job.kind,'unresolved');
      assert(job.left.stopped||job.right.stopped);
    }
  }
  const listed=change(hit,5,'listed');
  for(const other of [[],[hit,hit],[hit,listed],[hit,change(hit,3,'7')],[change(hit,4,'-')]]){
    assert.equal(check([hit],other).kind,'unresolved');
  }
  assert.equal(check([hit],[hit,change(hit,2,'X')]).kind,'stopped');
  assert.equal(check([listed],[hit]).kind,'different');
  assert.equal(check([hit],[listed]).kind,'different');
  assert.equal(check([change(hit,4,'-')],[change(listed,4,'-')]).kind,'different');
  assert.deepEqual(parse(' a | 01 | 009 | 012 | copy \r\n',5,'Drafts'),[ref]);
  for(const text of ['','a|b|c|d|e','a|b|c|d|e|no','a|b|c|d|e|listed|extra',
      'a|b|c|d||stopped','a|b|c|012\u202e|e|stopped','a|b|c|1|d|listed\n'.repeat(1001)]){
    assert.throws(()=>parse(text,6,'check'));
  }
  assert.throws(()=>compare([ref.slice(0,4)],[hit],[hit]));
  assert.equal(compare([ref,ref],[hit],[hit]).length,2);
}
// Repeat with independently reordered reports. The oracle searches each source
// directly, without using the production index or accepting an aggregate total.
function shuffledQueues() {
  let seed=20261230;
  function choose(n) {
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    return Math.floor(seed/4294967296*n);
  }
  function shuffle(rows) {
    const out=rows.slice();
    for(let i=out.length-1;i>0;i--) {
      const j=choose(i+1);
      [out[i],out[j]]=[out[j],out[i]];
    }
    return out;
  }
  let checks=0, lookalikes=0, faults=0;
  for(let trial=0;trial<100;trial++) {
    const first=shuffle(ba.first), second=shuffle(ba.second), drafts=shuffle(ba.refs);
    const chosen=drafts[choose(drafts.length)];
    // Identical printed number, but change the operator, line or station.
    const extra=[0,1,2].map(n=>changeKey(chosen,n).concat(['A1','stopped']));
    const mixed=shuffle([...second,...extra]);
    const reverse=compare(drafts,mixed,first);
    for(const [i,row] of compare(drafts,first,mixed).entries()) {
      const [op,line,station,id]=drafts[i];
      const same=r=>r[0]===op && r[1]===line && r[2]===station && r[3]===id;
      const a=ba.first.find(same), b=ba.second.find(same);
      const expected=a[5]===b[5]?a[5]:'different';
      assert.equal(row.kind,expected);
      assert.equal(reverse[i].kind,expected);
      assert.deepEqual(row.left.hits,[a]);
      assert.deepEqual(row.right.hits,[b]);
      assert(row.hold && reverse[i].hold);
      checks++;
    }
    const target=second.find(r=>r.slice(0,4).every((v,k)=>v===chosen[k]));
    const other=second.filter(r=>r!==target);
    const swapped=[...target.slice(0,4),'other',target[5]];
    const unknown=[...target.slice(0,5),'unknown'];
    for(const patch of [[],[target,target],[swapped],[unknown]]) {
      const jobs=compare(drafts,first,shuffle([...other,...patch]));
      assert.deepEqual(jobs.filter(r=>r.kind==='unresolved').map(r=>r.ref),[chosen]);
      assert(jobs.every(r=>r.hold));
      faults++;
    }
    lookalikes+=extra.length;
  }
  assert.deepEqual([checks,lookalikes,faults],[11500,300,400]);
  console.log('Reordered reference checks',checks,'unrelated entries',lookalikes,'isolated faults',faults);
  function changeKey(row,n) {
    return row.slice(0,4).map((field,k)=>n===k?'another'+field:field);
  }
}

function shiftChecks() {
  const snapshot = JSON.parse(execFileSync(process.env.PYTHON || 'python',
    ['-B','-c','from tools.board_review import samples, handoff_facts;import json;print(json.dumps({k:[v,handoff_facts(v)] for k,v in samples().items()}))'],
    {encoding:'utf8'}));
  function inspect(board,counts) {
    const jobs=replay(board);
    const packet=core.handoff(jobs);
    const ids=packet.groups.flatMap(g=>g.items);
    const all=[...ids,...packet.routes].sort((a,b)=>a-b);
    assert.deepEqual(all,jobs.map((_,i)=>i));
    assert.deepEqual(ids.slice().sort((a,b)=>a-b),jobs.flatMap((j,i)=>j.kind==='listed'?[]:[i]));
    assert.equal(packet.flagged,ids.length);
    assert.equal(packet.flagged,packet.changed+packet.omitted);
    if(counts) {
      assert.deepEqual([all.length,ids.length,packet.groups.length,packet.changed,packet.omitted,packet.routes.length],
        [counts.total,counts.flagged,counts.notes,counts.changed,counts.omitted,counts.routes]);
    }
    for (const g of packet.groups) for (const i of g.items) {
      assert.deepEqual(g.site, jobs[i].ref.slice(0,3));
      assert(jobs[i].hold);
    }
    const text=core.brief(board,jobs,'Test',['First','Second']);
    assert.deepEqual([...text.matchAll(/^#(\d+)\s/gm)].map(m=>Number(m[1])-1).sort((a,b)=>a-b),all);
    assert(text.includes('No route or publication is cleared.'));
    return packet;
  }
  for(const [board,counts] of Object.values(snapshot)) {
    inspect(board,counts);
    inspect({...board,refs:board.refs.slice().reverse(),second:board.second.slice().reverse()},counts);
  }
  const [third]=snapshot.shift;
  const trace=core.byPosition(third,replay(third));
  const sample=core.brief(third,replay(third),'Buenos Aires · B and C',['Report B','Report C']);
  if (process.argv.includes('--example')) fs.writeFileSync('artifacts/shift-brief.txt',sample);
  else assert.equal(sample,fs.readFileSync('docs/shift-brief.txt','utf8').replace(/\r\n/g,'\n'));
  for (const separator of ['\u0085','\u2028','\u2029']) {
    assert.throws(()=>parse('Demo | Blue | Harbour | 07 | Morning'+separator+'note',5,'Drafts'));
  }
  assert.deepEqual([trace.moved,trace.changes.length,trace.actual],[66,12,0]);
  assert(trace.changes.every(r=>r.i!==r.j));
  const rows=[
    ['One','B','Hill','07','X','stopped'],['One','B','Hill','7','Y','stopped'],
    ['Two','B','Hill','07','X','stopped'],['One','C','Hill','07','X','stopped']
  ];
  const refs=[...rows,rows[0]].map(r=>[...r.slice(0,4),'Same draft']);
  const mixed=inspect({refs,first:rows,second:rows.slice(1)});
  assert.equal(mixed.groups.length,3);
  assert.deepEqual(mixed.groups[0].items,[0,1,4]);
  for (const [i,row] of third.second.entries()) {
    const short=third.second.filter((_,k)=>k!==i);
    for(const test of [short,[...short,row,row],[...short,[...row.slice(0,5),'unknown']]]) {
      const altered={...third,second:test};
      const jobs=replay(altered), packet=inspect(altered);
      assert.equal(count(jobs).unresolved,1);
      assert(packet.groups.some(group=>group.items.some(k=>jobs[k].kind==='unresolved')));
    }
  }
  console.log('Three handoffs matched independent counts. All 345 fault cases retained every reference.');
}

saved();
shiftChecks();
rotate();
edgeCases();
shuffledQueues();
