'use strict';
// Counterfactual review stays in memory. It never writes to the editor's desk.
const audit=globalThis.DetourAudit.inspect;
const evidenceEdges=s=>[...s.conflicts,...s.possible];
const edgeKey=e=>e.from+' → '+e.to;
const uniqueEdges=edges=>edges.filter((e,i)=>edges.findIndex(other=>edgeKey(other)===edgeKey(e))===i);
function excerpt(n,e){
  const copy=n[e.field||'text']||'';
  const p=e.offset,q=p+e.length;
  const clause=Math.max(0,copy.lastIndexOf('. ',p)+1,copy.lastIndexOf('\n',p)+1);
  const boundary=copy.indexOf(' ',p-105);
  const start=p-clause>105&&boundary>clause&&boundary<p?boundary:clause;
  const rest=copy.slice(q,q+83);
  const end=rest.search(/[.!?](?:\s|$)|\n/);
  const tail=end===-1?rest+(q+83<copy.length?'…':''):rest.slice(0,end+1);
  return (start>clause?'…':'')+esc(copy.slice(start,p).trimStart())+'<mark>'+esc(copy.slice(p,q))+'</mark>'+esc(tail);
}
function proofCards(s){
  const findings=uniqueEdges(evidenceEdges(s));
  if(!findings.length)return '';
  return '<div class="excerpts">'+findings.map(e=>{
    const n=s.notices.find(n=>n.id===e.source);
    return `<article><div class="upper">#${esc(n.id)} · ${esc(e.use)} ${e.field==='header'?'· heading':''}${s.possible.includes(e)?' · uncertain':''}</div>
            <p>${excerpt(n,e)}</p></article>`;
  }).join('')+'</div>';
}

const labStates={active:'Within window',open:'End unknown',elapsed:'Window ended',withdrawn:'Withdrawn',scheduled:'Upcoming',unknown:'Start unknown'};
const examples=[
  ['Three lifts in a loop',[['401','To board, take lift 402.'],['402','Use lift 403 or lift 404.'],['403','To exit, use elevator 401.']]],
  ['A warning and an alternative',[['563','Do not use lift 564. Take lift 565 instead.'],['564','Take lift 563 to leave the platform.']]],
  ['Uncertain timing',[['612','To board, use lift 613.'],['613','To exit, take lift 612.','open']]]
];
let examplesById={},labOrigin,labInitial,studyData;
const cleanNotice=n=>({lift:n.lift,text:(n.text||'').replace(/\r\n?/g,'\n'),state:n.state,
                       id:String(n.id),header:n.header||''});
function editableExample(name,rows){
  const notices=rows.map(([lift,text,state='active'],i)=>cleanNotice({lift,text,state,id:'S'+(i+1)}));
  return {name,notices};
}
function fromArchive(item){
  // Pass only observations and the clock to the detector. The label is separately revealed.
  const visible=audit(item.rows,item.at).notices;
  const place=(visible[0]?.header||'').split(/ elevators?\b/i)[0].slice(0,32);
  return {name:item.id+' · '+place,notices:visible.map(cleanNotice),at:item.at,reference:item.reason};
}
const option=(key,name)=>`<option value="${esc(key)}">${esc(name)}</option>`;
async function setupLab(){
  if(studyData)return;
  studyData=await dataset('research');
  const picker=$('#labCases');
  const section=(name,entries)=>{
    for(const [id,entry] of entries)examplesById[id]=entry;
    return `<optgroup label="${esc(name)}">${entries.map(([key,item])=>option(key,item.name)).join('')}</optgroup>`;
  };
  picker.innerHTML=section('Invented examples',examples.map(([name,rows],i)=>['demo'+i,editableExample(name,rows)]))+
    ['new_sample','confirmation'].map((key,i)=>section((i?'2023':'2025')+' · MassDOT archive',
       (studyData[key]||[]).map(item=>[item.id,fromArchive(item)]))).join('');
  picker.onchange=()=>resetLab(picker.value);
}
async function openLab(copy,caseId){
  view('lab');
  try{
    await setupLab();
    if(copy){
      const name=cases[copy.station].name+' · '+time(copy.at);
      examplesById.review={name,notices:copy.notices.map(cleanNotice),at:copy.at};
      $('#labCases option[value="review"]')?.remove();
      $('#labCases').insertAdjacentHTML('afterbegin',option('review',name));
      resetLab('review');
    }else if(caseId||!labOrigin)resetLab(caseId||'demo0');
    $('#labTab').focus({preventScroll:true});
    window.scrollTo(0,0);
  }catch{
    $('#labContext').textContent='Examples unavailable. Reload the page before checking notices.';
  }
}
$('#labTab').onclick=()=>openLab();
$('#jumpReview').onclick=()=>$('#labOutcome').focus();
function resetLab(id){
  labOrigin=examplesById[id];
  $('#labCases').value=id;
  $('#labContext').textContent=(labOrigin.at?'Archive copy · '+stamp(labOrigin.at)+' Boston time':'Invented example')+
      ' · Use English and 2–5 digit lift IDs.';
  writeForms(labOrigin.notices);
  labInitial=readForms();
  recalculate();
}
function writeForms(rows){
  $('#labForms').innerHTML=rows.map((n,i)=>`<fieldset class="labRow">
    <legend>Notice ${i+1} · ${esc(n.id)}</legend>
    <div class="row"><label>Lift ID<input class="liftInput" inputmode="numeric" maxlength="5" autocomplete="off" value="${esc(n.lift)}"></label>
    <label>Time window<select class="windowInput">${Object.entries(labStates).map(([v,name])=>option(v,name)).join('')}</select></label>
    ${rows.length>1?`<button class="link removeNotice" data-row="${i}" aria-label="Remove notice ${i+1}">Remove</button>`:''}</div>
    ${n.header?`<details><summary class="more mini">Original heading</summary><p class="mini">${esc(n.header)}</p></details>`:''}
    <label>${n.useHeading?'Heading · description was blank':'Directions'}<textarea spellcheck="false" maxlength="4000" rows="${n.text.length>155?4:2}" placeholder="For example, take lift 405 to exit.">${esc(n.text)}</textarea></label>
    </fieldset>`).join('');
  document.querySelectorAll('.labRow').forEach((el,i)=>{
    const row=rows[i];
    el.querySelector('select').value=row.state;
    el.dataset.source=row.id;
    el.dataset.title=row.header;
    if(row.useHeading||(!row.text.trim()&&row.header&&row.useHeading===undefined)){
      el.dataset.heading='yes';
      el.querySelector('textarea').value=row.text||row.header;
      el.querySelector('textarea').parentElement.firstChild.textContent='Heading · description was blank';
    }
  });
  $('#addLab').disabled=rows.length>=6;
}
function readForms(){
  return [...document.querySelectorAll('.labRow')].map(el=>({
    lift:el.querySelector('input').value.trim(),state:el.querySelector('select').value,
    text:el.querySelector('textarea').value,id:el.dataset.source,header:el.dataset.title,
    useHeading:el.dataset.heading==='yes'
  }));
}
function runEdits(rows){
  // Relative windows encode the selected states. Never assert simulated clock times as archive data.
  return audit(rows.map(n=>({id:n.id,lift:n.lift,modified:0,start:n.state==='unknown'?null:n.state==='scheduled'?20:0,
    end:n.state==='elapsed'?10:n.state==='open'?null:30,closed:n.state==='withdrawn'?10:null,
    header:n.useHeading?n.text:'',text:n.useHeading?'':n.text})),10);
}
function recalculate(){
  const rows=readForms();
  const ids=rows.map(n=>n.lift);
  const invalid=ids.some(id=>!/^\d{2,5}$/.test(id))||unique(ids).length!==ids.length;
  $('#changes').innerHTML=$('#quotes').innerHTML=$('#reference').innerHTML='';
  if(invalid){
    $('#jumpReview').textContent='Check the lift IDs ↓';
    $('#verdict').innerHTML='<h2>Check the lift IDs</h2><p>Give every lift a different two to five digit number. The previous finding has been cleared.</p>';
    return;
  }
  const edited=JSON.stringify(rows)!==JSON.stringify(labInitial);
  const result=runEdits(rows),initial=runEdits(labInitial);
  const direct=unique(result.conflicts.map(edgeKey));
  const pending=unique(result.possible.map(edgeKey));
  const warning=result.cycles.length?'Circular advice':direct.length?'Conflicting instruction':pending.length?'Timing unresolved':result.status==='unknown'?'Insufficient evidence':'No conflict found';
  $('#jumpReview').textContent=warning+' · View review ↓';
  const advice=direct.length?'Hold the linked instructions for review.':pending.length?'Check the open notices before reusing this wording.':'Check the original sources before publication.';
  const graph=result.cycles.length?result.cycles.map(p=>[...p,p[0]].join(' → ')):direct.length?direct:pending;
  const marks=graph.slice(0,4).map(p=>`<div class="route">${esc(p)}</div>`).join('');
  const other=result.unverified.filter(k=>!result.notices.some(n=>n.lift===k&&n.state==='open'));
  $('#verdict').innerHTML=`<div class="diagnosis ${direct.length?'issue':''}"><div class="upper">${edited?'Edited copy':'Starting copy'}</div>
   <h2>${warning}</h2>${marks}${graph.length>4?`<p>+ ${graph.length-4} more</p>`:''}
   <p>${direct.length} bounded · ${pending.length} to verify</p></div>
   <p>${advice}</p>${other.length?`<p class="mini">Unverified mentions · ${other.map(k=>'lift '+esc(k)).join(', ')}</p>`:''}`;
  const format=s=>unique(s.conflicts.map(e=>edgeKey(e)+' · bounded').concat(s.possible.map(e=>edgeKey(e)+' · uncertain')));
  const before=format(initial),after=format(result);
  const dropped=before.filter(x=>!after.includes(x)),added=after.filter(x=>!before.includes(x));
  if(edited){
    $('#changes').innerHTML=`<h3>Changes since loading</h3>
      ${dropped.map(p=>`<div class="delta">Removed · ${esc(p)}</div>`).join('')}
      ${added.map(p=>`<div class="delta added">Added · ${esc(p)}</div>`).join('')}
      ${!dropped.length&&!added.length?'<p class="mini">No change to the flagged links.</p>':''}`;
  }
  const citations=proofCards(result);
  if(citations)$('#quotes').innerHTML='<h3>Why it was flagged</h3>'+citations;
  if(labOrigin.reference)$('#reference').innerHTML=`<details><summary class="more">Original case label</summary><p class="mini">${esc(labOrigin.reference)} Applies to the unedited example only.</p></details>`;
}
$('#resetLab').onclick=()=>resetLab($('#labCases').value);
$('#labForms').oninput=recalculate;
$('#labForms').onchange=recalculate;
$('#labForms').onclick=e=>{
  if(e.target.dataset.row===undefined)return;
  const rows=readForms();
  rows.splice(+e.target.dataset.row,1);
  writeForms(rows);recalculate();
};
$('#addLab').onclick=()=>{
  const rows=readForms();if(rows.length>=6)return;
  let next=1;
  while(rows.some(n=>n.id==='X'+next))next++;
  rows.push({id:'X'+next,lift:'',state:'active',header:'',text:''});
  writeForms(rows);recalculate();$('#labForms .labRow:last-child input').focus();
};

function studyView(d){
  const first=d.transfer,check=d['confirmation-results'];
  if(!first||!check)return '';
  const measures={
    n25:first.metrics.number_as_of,a25:first.metrics.review,regression:d['transfer-retest'].metrics.review,
    n23:check.metrics.number_as_of,a23:check.metrics.review
  };
  return `<h2>How did it handle unseen notices?</h2>
  <p>An independent AI review pass labeled timed instructions before each first run. The same agency can reuse its language across years. Neither sample represents a field trial.</p>
  ${metrics(measures,{n25:'2025 · time-aware number search',a25:'2025 · initial agent',regression:'2025 · after expiry fix',n23:'2023 · time-aware number search',a23:'2023 · revised agent, first run'})}
  <p>The initial agent kept two expired references. After correction it matched all 42 pairs on a rerun. On 32 new pairs from 2023 it missed one instruction found only in a heading. The current version reads that heading when the description is empty.</p>
  <div class="examples"><button class="plain" data-example="Y25-09">Inspect an expired notice →</button><button class="plain" data-example="Y23-24">Inspect a heading-only case →</button></div>
  <h2>What did the search return?</h2>
  <p>The private Sprite searched 22 invented lines for 40 new questions. Text and hybrid search both ranked a relevant line first on 15 of 15 straightforward questions. On harder paraphrases, hybrid found 8 of 10 first and full text found 7. Hybrid still returned something for every unsupported question. A high rank cannot establish an answer.</p>
  <div id="searchBox" class="statbox"><label class="picker"><span class="upper">Recorded Pinecone query</span><select id="searchCases"></select></label><div id="searchProof"></div></div>`;
}
function enableStudies(d){
  const select=$('#searchCases');
  if(!select)return;
  document.querySelectorAll('[data-example]').forEach(button=>button.onclick=()=>openLab(null,button.dataset.example));
  const tests=[['editor-challenge','search-challenge'],['editor-queries','search-transfer']].flatMap(([questions,scores])=>
    d[questions].map(q=>({q,result:d[scores].results.find(r=>r.id===q.id)})));
  select.innerHTML=tests.map(({q},i)=>option(i,cases[q.station].name+' · '+q.query)).join('');
  const show=()=>{
    const {q,result}=tests[Number(select.value)];
    const description=key=>esc(d.bulletins.find(doc=>doc.id===key)?.text||'No result');
    $('#searchProof').innerHTML=`<h3>${esc(q.query)}</h3>
      <p class="queryNote">${q.expected.length?'Expected one of '+esc(q.expected.join(', ')):'No supported answer'} · ${esc(q.reason)}</p>
      <div class="excerpts">${['bm25','hybrid'].map(mode=>{
        const top=result.ranking[mode].top[0];
        return `<article><div class="upper">${mode==='bm25'?'Full text':'Hybrid'} · ${esc(top||'—')}</div>
          <p>${description(top)}</p><strong class="mini">${!top?'No suggestion':q.expected.includes(top)?'Matches label':'Outside label'}</strong></article>`;
      }).join('')}</div>`;
  };
  select.onchange=show;show();
}
