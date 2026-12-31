// Standalone check from the public questions, source lines, rankings and key. Node built-ins only.
'use strict';
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
function load(name,pin){
  const raw=fs.readFileSync(path.join(__dirname,'..','data',name+'.json'),'utf8').replaceAll('\r\n','\n');
  if(pin)assert.equal(createHash('sha256').update(raw).digest('hex'),pin,'Different file: '+name);
  return JSON.parse(raw);
}
const questions=load('shift-questions','0c8ea1709feb8613b23a640aafa278aa40e68e6f073e13ed2f4cda7cd40ec267');
const key=load('shift-key','88dca12ec0e92c062182a4ea4acddbe729a0b6b1dab0f9d24475db1acd4a4ab8');
const {collect,resume}=load('shift-run','6c8ba71d2004f9b8918a01552755b365fb12b96d43a0e68b244f8233c4866767');
const docs=[...load('wide-dev').docs,...load('wide-test').docs,...load('bulletins').filter(d=>d.station==='maverick')];
assert.equal(new Set(docs.map(d=>d.id)).size,114);
const ids=questions.map(q=>q.id).sort();
assert.equal(ids.length,60);
assert.deepEqual(ids,Object.keys(collect).sort());
assert.deepEqual(ids,Object.keys(key).sort());
const tokenize=s=>s.toLowerCase().match(/[\p{L}\p{N}_]+/gu)||[];
function lexical(query,lines){
  const tokens=lines.map(d=>tokenize(d.text)), size=lines.length;
  const avg=tokens.flat().length/size;
  const points=Array(size).fill(0);
  for(const term of new Set(tokenize(query))){
    const freq=tokens.map(words=>words.filter(t=>term===t).length);
    const df=freq.filter(Boolean).length, weight=Math.log(1+(size-df+0.5)/(df+0.5));
    freq.forEach((f,i)=>{
      points[i]+=weight*f*2.2/(f+1.2*(0.25+0.75*tokens[i].length/avg));
    });
  }
  return lines.map((d,i)=>({id:d.id,points:points[i]})).sort((a,b)=>b.points-a.points).slice(0,2).map(d=>d.id);
}
function channel(hits,field){
  const ordered=hits.filter(d=>d.ranks[field]!==null).sort((a,b)=>a.ranks[field]-b.ranks[field]);
  ordered.forEach((d,i)=>assert.equal(d.ranks[field],i+1));
  if(field==='semantic')assert.equal(ordered.length,hits.length);
  return ordered.slice(0,2).map(d=>d.id);
}
const methods=['local','text','meaning','hybrid','ties'];
const stats=Object.fromEntries(methods.map(name=>[name,{single:0,pair:0,found:0,shown:0,extra:0}]));
const wins=[],losses=[],misses=[],byStation=new Map();
let positions=0;
for(const {id,station,query} of questions){
  const lines=docs.filter(d=>d.station===station), hits=collect[id];
  assert.deepEqual(hits.map(d=>d.id).sort(),lines.map(d=>d.id).sort());
  assert.equal(lines.length,station==='maverick'?6:12);
  positions+=hits.length;
  hits.forEach((d,i)=>assert.ok(d.score>0&&(!i||hits[i-1].score>=d.score)));
  const rank={local:lexical(query,lines), text:channel(hits,'bm25'),meaning:channel(hits,'semantic'),
    hybrid:hits.slice(0,2).map(d=>d.id),ties:hits.filter(d=>d.score>=hits[1].score).map(d=>d.id)};
  const want=key[id], kinds=byStation.get(station)||[0,0,0];
  assert.ok(want.every(v=>lines.some(d=>d.id===v))&&new Set(want).size===want.length);
  kinds[want.length]++;
  byStation.set(station,kinds);
  const complete={};
  for(const name of methods){
    const row=stats[name], displayed=rank[name];
    const found=want.filter(v=>displayed.includes(v)).length;
    row.found+=found;
    row.shown+=displayed.length;
    if(!want.length)row.extra+=displayed.length;
    complete[name]=want.length>0&&found===want.length;
    if(complete[name])row[want.length===1?'single':'pair']++;
  }
  if(complete.meaning&&!complete.local)wins.push(id);
  if(!complete.meaning&&complete.local)losses.push(id);
  if(!complete.meaning&&want.length)misses.push(id);
}
assert.equal(positions,684);
assert.equal(byStation.size,10);
for(const kinds of byStation.values())assert.deepEqual(kinds,[2,2,2]);
assert.deepEqual([wins.length,losses.length,misses.sort()],[15,0,['N01','N04']]);
assert.deepEqual(methods.map(m=>Object.values(stats[m])),[
  [15,8,42,120,40],[15,12,47,119,40],[20,18,58,120,40],[18,15,53,120,40],[18,15,53,124,43]]);
console.table(stats);
console.log('Complete on meaning only vs local:',wins.join(', '),'Losses:',losses.length,'Misses:',misses.join(', '));
// Check the independent what-if scenarios against the four explicit reuse links in the protocol.
const citations={poster:['m01','m02'],phone:['m01','m05'],bus:['m03'],safety:['m04','m02']};
const sources=docs.filter(d=>d.station==='maverick').map(d=>d.id).sort();
assert.deepEqual(Object.keys(resume.trials).sort(),sources);
assert.equal(resume.reused,60);
let reopened=0;
for(const line of sources){
  const linked=Object.keys(citations).filter(k=>citations[k].includes(line)).sort();
  assert.deepEqual(resume.trials[line],{reopened:linked,stale:linked.length,after_restore:linked});
  reopened+=linked.length;
}
const all=sources.length*Object.keys(citations).length;
assert.deepEqual([reopened,all],[7,24]);
console.log(reopened,'linked reviews out of',all,'possible in six separate trials.',all-reopened,'unaffected.');
