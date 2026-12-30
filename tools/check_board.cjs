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
saved();
rotate();
edgeCases();
