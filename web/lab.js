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
    return `<article><div class="upper">#${esc(n.id)} · ${esc(e.use)} ${e.manual?'· manual ':''}${e.field==='header'?'· heading':''}${s.possible.includes(e)?' · uncertain':''}</div>
            <p>${excerpt(n,e)}</p></article>`;
  }).join('')+'</div>';
}

const labStates={active:'Within window',open:'End unknown',elapsed:'Window ended',withdrawn:'Withdrawn',scheduled:'Upcoming',unknown:'Start unknown'};
const examples=[
  ['Three lifts in a loop',[['401','To board, take lift 402.'],['402','Use lift 403 or lift 404.'],['403','To exit, use elevator 401.']]],
  ['A warning and an alternative',[['563','Do not use lift 564. Take lift 565 instead.'],['564','Take lift 563 to leave the platform.']]],
  ['EL codes and a warning',[['EL018','Take EL-071X or EL 022 to reach the concourse.'],['EL071X','Do not use EL018. Follow the signs to the ramp.'],['EL022','Use the shuttle outside the station.']]],
  ['Uncertain timing',[['612','To board, use lift 613.'],['613','To exit, take lift 612.','open']]],
  ['An earlier mistake at the bell',[['EL51X','To use the temporary accessible entrance, ring the bell between lifts EL51Y and EL51Z.'],['EL51Y','A shuttle is available.'],['EL51Z','Use the shuttle outside.']]],
  ['Garage alternatives and an exit',[['S02','To exit, take the garage elevators (G1 or G2) to Exit B1.'],['G1','Use elevator S02 to reach the concourse.'],['B1','The platform ramp is on the other side.']]],
  ['Check a missing lift number',[['B','Take lift 3-07 to the street.'],['307','Use Lift B to reach the concourse.']]]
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
// The tour and the tab can request the same examples before the first
// response returns. Keep one set of objects for the lifetime of the desk.
let labSetup,labRequest=0;
function setupLab(){
  if(!labSetup)labSetup=loadLabExamples().catch(error=>{
    labSetup=null;
    studyData=null;
    throw error;
  });
  return labSetup;
}
async function loadLabExamples(){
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
  const request=++labRequest;
  view('lab');
  try{
    await setupLab();
    if(request!==labRequest||$('#lab').hidden)return;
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
    if(request!==labRequest||$('#lab').hidden)return;
    $('#labContext').textContent='Examples unavailable. Reload the page before checking notices.';
  }
}
$('#labTab').onclick=()=>openLab();
$('#jumpReview').onclick=()=>$('#labOutcome').focus();
function resetLab(id){
  choices.clear();lastInput='';$('#readback').innerHTML='';
  labOrigin=examplesById[id];
  $('#labCases').value=id;
  $('#labContext').textContent=(labOrigin.at?'Archive copy · '+stamp(labOrigin.at)+' Boston time':'Invented example')+
      ' · Use English and lift IDs such as 402, G1 or EL071X.';
  if(id==='demo4')$('#labContext').textContent='Test ride-048 · Two invented outages added. The lift IDs locate a bell. Select both under Review detected IDs to recreate the earlier error.';
  $('#guidePanel').open=id==='demo6';
  $('#guideText').value=id==='demo6'?'Lift B\t–\tMain concourse\nGate No.4\tLift No.307\tEast lobby':'';
  if(id==='demo6')$('#labContext').textContent='Invented example · The directory lists 307. The draft says 3-07. Try changing the first instruction to 307 and watch the review change.';
  writeForms(labOrigin.notices);
  labInitial=readForms();
  recalculate();
}
function writeForms(rows){
  $('#labForms').innerHTML=rows.map((n,i)=>`<fieldset class="labRow">
    <legend>Notice ${i+1} · ${esc(n.id)}</legend>
    <div class="row"><label>Lift ID<input class="liftInput" inputmode="text" maxlength="10" autocomplete="off" value="${esc(n.lift)}"></label>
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
function runEdits(rows,decisions){
  // Relative windows encode the selected states. Never assert simulated clock times as archive data.
  return audit(rows.map(n=>({id:n.id,lift:n.lift,modified:0,start:n.state==='unknown'?null:n.state==='scheduled'?20:0,
    end:n.state==='elapsed'?10:n.state==='open'?null:30,closed:n.state==='withdrawn'?10:null,
    header:n.useHeading?n.text:'',text:n.useHeading?'':n.text})),10,decisions);
}
// Manual decisions are scoped to one exact form. Changing even a time window
// invalidates every decision. The automatic audit and source text stay intact.
let lastInput='', choices=new Map();
function inspectMentions(initial,result) {
  const panel=$('#readback');
  const open=$('#suppressed')?.open;
  if(!initial.mentions.length){panel.innerHTML='';return}
  const ignored=initial.mentions.filter(m=>!m.accepted).length;
  const count=choices.size;
  const items=initial.mentions.map((m,i)=>{
    const row=result.notices.find(n=>n.id===m.source);
    const on=choices.get(m.key)??m.accepted;
    const caption=choices.has(m.key)?(on?'Included manually':'Excluded manually'):(m.accepted?'Included by reader':'Left out by reader');
    return `<label class="mention">
       <input type="checkbox" data-mention="${i}" ${on?'checked':''}>
       <span><strong>${esc(edgeKey(m))}</strong> · ${caption}
       <span class="quote">${excerpt(row,m)}</span></span></label>`;
  }).join('');
  panel.innerHTML=`<details id="suppressed" ${open||labOrigin===examplesById.demo4?'open':''}>
    <summary class="more">Review detected IDs · ${initial.mentions.length} found${ignored?' · '+ignored+' left out':''}</summary>
    <p>Check only directions meant for passengers. A change here applies to this simulation until you edit a notice.</p>
    ${items}
    ${count?'<button class="link" id="revert">Restore automatic reading</button>':''}
    </details>`;
  panel.onchange=e=>{
    const i=e.target.dataset.mention;
    if(i===undefined)return;
    const m=initial.mentions[i];
    if(e.target.checked===m.accepted)choices.delete(m.key);
    else choices.set(m.key,e.target.checked);
    recalculate();
    panel.querySelector(`[data-mention="${i}"]`)?.focus({preventScroll:true});
  };
  if(count)$('#revert').onclick=()=>{choices.clear();recalculate();$('#suppressed summary').focus()};
}
function compareGuide(review){
  const panel=$('#guideResult'), text=$('#guideText').value;
  $('#clearGuide').disabled=!text;
  if(!text.trim()){panel.innerHTML='';return}
  const parsed=DetourAudit.readStation(text);
  const links=review?unique(review.links.map(r=>r.to)):[];
  const missing=links.filter(id=>!parsed.ids.includes(id));
  const caution=parsed.unresolved.length?'Check format in row '+parsed.unresolved.join(', ')+'. Comparison paused.':
    !review?'Check the notice IDs before comparing.':
    !links.length?'No directed lift IDs to compare.':
    missing.length?'Check '+missing.join(', ')+' · absent from this copy of the guide.':
    'All directed IDs appear in this copy of the guide.';
  panel.className=parsed.unresolved.length||missing.length||!review?'needsCheck':'';
  panel.innerHTML=`<strong>${esc(caution)}</strong><div class="inventory">${parsed.evidence.map(e=>
    `<div><b>${esc(e.code)}</b><span>${esc(e.location)}</span><small>Row ${e.row} · ${e.column===1?'Entry':'Internal'}</small></div>`).join('')}</div>`;
}
$('#guideText').oninput=()=>{compareGuide(lastDirectoryReview)};
$('#clearGuide').onclick=()=>{$('#guideText').value='';compareGuide(null);$('#guideText').focus()};
let lastDirectoryReview=null;
function recalculate(){
  const rows=readForms();
  const key=JSON.stringify(rows);
  if(lastInput!==key){choices.clear();lastInput=key}
  const ids=rows.map(n=>DetourAudit.canonical(n.lift,n.lift));
  const invalid=rows.some(n=>!DetourAudit.validId(n.lift))||unique(ids).length!==ids.length;
  const demo=!choices.size&&labOrigin===examplesById.demo0&&rows.length===3&&
    rows.every((r,i)=>r.lift===labInitial[i].lift&&r.state==='active')&&
    rows.slice(0,2).every((r,i)=>r.text===labInitial[i].text)&&
    [labInitial[2].text,negation].includes(rows[2].text);
  $('#challenge').hidden=!demo;
  if(demo){
    const changed=rows[2].text===negation;
    $('#breakCycle').textContent=changed?'Restore the loop ↺':'Try the edit →';
    $('#challenge strong').textContent=changed?'Loop broken. Two conflicts remain.':'Break the loop with one edit';
    $('#challenge span').textContent=changed?'A warning no longer sends riders back to lift 401.':'Change the third instruction to “Do not use elevator 401.”';
  }
  $('#changes').innerHTML=$('#quotes').innerHTML=$('#reference').innerHTML='';
  $('#labDownload').hidden=true;
  $('#saveComparison').onclick=null;
  if(invalid){
    lastDirectoryReview=null;compareGuide(null);
    $('#readback').innerHTML='';
    $('#jumpReview').textContent='Check the lift IDs ↓';
    $('#verdict').innerHTML='<h2>Check the lift IDs</h2><p>Use a different ID for each lift, such as 402 or EL071X. The previous finding has been cleared.</p>';
    return;
  }
  const edited=key!==JSON.stringify(labInitial);
  const auto=runEdits(rows);
  const result=choices.size?runEdits(rows,choices):auto,initial=edited?runEdits(labInitial):auto;
  lastDirectoryReview=result;compareGuide(result);
  inspectMentions(auto,result);
  if(choices.size||edited){
    $('#labDownload').hidden=false;
    const summarize=review=>({
      status:review.status,cycles:review.cycles,conflicts:review.conflicts,
      possible:review.possible,unverified:review.unverified,links:review.links
    });
    $('#saveComparison').onclick=()=>downloadJSON('detour-simulation.json',{
      scope:'Private editorial simulation only. No live status or route guarantee. Windows are simulated.',
      origin:labOrigin.name,archiveAt:labOrigin.at??null,
      attribution:labOrigin.at?'Data provided by MassDOT through MBTA LAMP. Edits are personal.':'Invented notices',
      offsets:'UTF-16 code units within each text field. For a heading edit, read text instead of the original header.',
      initial:labInitial,initialFinding:summarize(initial),inputs:rows,automatic:summarize(auto),
      corrections:auto.mentions.filter(m=>choices.has(m.key)).map(({key,...m})=>({...m,reviewerIncluded:choices.get(key)})),
      reviewed:summarize(result)
    });
  }
  const direct=unique(result.conflicts.map(edgeKey));
  const pending=unique(result.possible.map(edgeKey));
  const warning=result.cycles.length?'Circular advice':direct.length?'Conflicting instruction':pending.length?'Timing unresolved':result.status==='unknown'?'Insufficient evidence':'No conflict found';
  $('#jumpReview').textContent=warning+' · View review ↓';
  const advice=direct.length?'Hold the linked instructions for review.':pending.length?'Check the open notices before reusing this wording.':'Check the original sources before publication.';
  const graph=result.cycles.length?result.cycles.map(p=>[...p,p[0]].join(' → ')):direct.length?direct:pending;
  const marks=graph.slice(0,4).map(p=>`<div class="route">${esc(p)}</div>`).join('');
  const other=result.unverified.filter(k=>!result.notices.some(n=>n.lift===k&&n.state==='open'));
  $('#verdict').innerHTML=`<div class="diagnosis ${direct.length?'issue':''}"><div class="upper">${choices.size?'Manual review · '+choices.size+' changed':edited?'Edited copy':'Starting copy'}</div>
   <h2>${warning}</h2>${marks}${graph.length>4?`<p>+ ${graph.length-4} more</p>`:''}
   <p>${direct.length} bounded · ${pending.length} to verify</p></div>
   <p>${advice}</p>${other.length?`<p class="mini">Unverified mentions · ${other.map(k=>'lift '+esc(k)).join(', ')}</p>`:''}`;
  const format=s=>unique(s.conflicts.map(e=>edgeKey(e)+' · bounded').concat(s.possible.map(e=>edgeKey(e)+' · uncertain')));
  const before=format(initial),after=format(result);
  const dropped=before.filter(x=>!after.includes(x)),added=after.filter(x=>!before.includes(x));
  if(edited||choices.size){
    $('#changes').innerHTML=`<h3>Changes since loading</h3>
      ${dropped.map(p=>`<div class="delta">Removed · ${esc(p)}</div>`).join('')}
      ${added.map(p=>`<div class="delta added">Added · ${esc(p)}</div>`).join('')}
      ${!dropped.length&&!added.length?'<p class="mini">No change to the flagged links.</p>':''}`;
  }
  const citations=proofCards(result);
  if(citations)$('#quotes').innerHTML='<h3>Why it was flagged</h3>'+citations;
  if(labOrigin.reference)$('#reference').innerHTML=`<details><summary class="more">Original case label</summary><p class="mini">${esc(labOrigin.reference)} Applies to the unedited example only.</p></details>`;
}
const negation='Do not use elevator 401.';
$('#breakCycle').onclick=()=>{
  const field=document.querySelectorAll('#labForms textarea')[2];
  field.value=field.value===negation?labInitial[2].text:negation;
  recalculate();
};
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

function evidenceView(studies){
  const {language,forecast,agency}=studies;
  if(!language||!forecast||!agency)return '';
  const fresh=language['passenger-eval'];
  const percent=n=>n==null?'—':(100*n).toFixed(1).replace(/\.0$/,'')+'%';
  const full=agency['whole-first'],network=agency['network-first'],main=agency['agency-results'];
  const {tp,fp,fn,precision,recall,exact}=main;
  const cards=[['Exact matches',exact+' / '+main.cases,'No missing or extra IDs.'],
    ['Precision',percent(precision),fp+' extra links out of '+(tp+fp)+' flagged.'],
    ['Recall',percent(recall),fn+' misses out of '+(tp+fn)+' expected.']];
  const runs=[['215 advisories',main],['12 network notices',network],['57 full notices',full]];
  function metricsTable(items){
    return `<table><thead><tr><th>Sample</th><th>Found</th><th>Extra</th><th>Missed</th><th>Precision</th><th>Recall</th></tr></thead><tbody>
      ${items.map(([name,m])=>`<tr><td>${name}</td><td>${m.tp}</td><td>${m.fp}</td><td>${m.fn}</td><td>${percent(m.precision)}</td><td>${percent(m.recall)}</td></tr>`).join('')}</tbody></table>`;
  }
  const cross=studies.transfer_scores;
  const latest=cross.confirm.revised;
  const rows=['2025','2026'].flatMap(y=>['baseline','model'].map(key=>{
    const f=forecast[y],m=f[key];
    return `<tr><td>${y==='2025'?'2025':'Jan–Nov 2026'} · ${key==='model'?'Context':'Timing'}</td>
      <td>${m.auc.toFixed(3)}</td><td>${m.brier.toFixed(5)}</td><td>${m.found} / ${f.events}</td><td>${m.flagged}</td></tr>`;
  })).join('');
  return `<div class="upper">Boston · First run on 215 real advisories</div>
  <h1>Did we find the right lifts?</h1>
  <p>We checked which other lifts each notice tells passengers to use. The reader found 171 of 173 recommendations, tying the previous version. Two independent AI reviews supplied the labels. Human review is pending.</p>
  <div class="scoreRow">${cards.map(([name,value,note])=>`<div><div class="upper">${name}</div><b>${value}</b><span>${note}</span></div>`).join('')}</div>
  <article id="transferCard">
   <div><div class="upper">Sound Transit · 20 new notices</div>
    <h2>Did the fix work in another network?</h2>
    <p>We found all 20 recommendations and added one false flag. The earlier reader missed nine. Most recommendations came from one station.</p></div>
   <div class="pair"><div><b>${(latest.precision*100).toFixed(2)}%</b>Precision</div><div><b>${percent(latest.recall)}</b>Recall</div></div>
  </article>
  ${studies.wide?.length?searchStudyView(studies):''}
  <details class="study" id="guideStudy">
   <summary>Station guide · Can two similar lift IDs hide a conflict?</summary>
   <div class="studyBody">
    <p>A draft says 3-07. A guide lists 307. Treat them as distinct unless an editor verifies the source. Try the invented example and edit the first instruction to see why it matters.</p>
    <button class="plain" data-example="demo6">Check the two IDs →</button>
    <h3>First test · 174 Delhi Metro stations</h3>
    <p>We reserved these stations before building the directory reader. We knew the layout of the <a href="https://delhimetrorail.com/otherdocuments/Divyangjan%20Website-6-03-21.pdf" target="_blank" rel="noopener noreferrer">historical guide</a>. Two AI readings agreed on the IDs. The task was to list equipment, with no inference about outages.</p>
    <div class="statbox">${metricsTable([['Prose reader',studies.directory.baseline],['Directory reader',studies.directory.revised]])}</div>
    <p>The new reader found 12 additional IDs and missed five previously found ones. Fixing incomplete rows and descriptive notes recovered those five on a known rerun.</p>
    <h3>What else went wrong?</h3>
    <p>Two Atlanta instructions used “x2” for two rides. The reader counted it as a lift ID. It also missed two single-letter lifts in London. After correction a separate set of 32 synthetic signs exposed three false alarms, including a withdrawn instruction. The original measurements remain in the project history.</p>
   </div>
  </details>
  <details class="study" id="crossStudy">
   <summary>Sound Transit · First tests and an error in numbered instructions</summary>
   <div class="studyBody">
    <p>We used complete English alerts from the independent <a href="https://stlive.net/?historical=1">ST Live archive</a>. Two AI readings agreed on the labels. Each source alert is counted once per group. No volunteer has validated these labels.</p>
    <div class="statbox">${metricsTable([['Initial 20',cross.dev.baseline],['22 held-out alerts',cross.test.revised],['Next 20 · earlier reader',cross.confirm.baseline],['Next 20 · updated reader',latest]])}</div>
    <p>The initial reader missed garage codes. After the first fix, 22 notices from other stations exposed a new problem. The reader counted the number of the next step as a lift ID twice. Precision fell to 88.24%. We preserved both false alarms before changing how the reader handles line breaks.</p>
    <p>The next 20 notices came from different archive pages. All eight positive cases came from familiar stations. The 95% interval for precision spans 77.3% to 99.2%. A correction to the last false flag came after scoring.</p>
    <button class="plain" data-example="demo5">Try a garage detour →</button>
   </div>
  </details>
  <div class="findings">
    <article id="firstScores"><h2>Boston · Did we reach 95%?</h2>
      ${runs.map(([name,m])=>`<div class="band ${m.precision<.95?'below':'met'}"><div class="row"><span>${name}</span><b>${percent(m.precision)}</b></div>
        <div><svg height="8" width="100%" aria-hidden="true"><rect width="${percent(m.precision)}" height="8" rx="4"/></svg></div></div>`).join('')}
      <p>Two of three samples met the target on the first run. On the 12 network notices, we mistakenly flagged a closed lift as an alternative.</p>
    </article>
    <article><div class="upper">Try a synthetic example</div><h2>A landmark or a direction?</h2>
      <p>A notice locates a bell between two lifts. An earlier reader treated both as directions. Select both in the editor to recreate those false alarms.</p>
      <button class="primary" data-example="demo4">Explore the correction →</button>
    </article>
  </div>
  <details class="study" id="agencyStudy">
    <summary>First results, corrected runs and repeated wording</summary>
    <div class="studyBody">
      <p><strong>First tests on real notices.</strong> Each row shows the version frozen before that sample was scored. The first test supplied a source ID. The next two used full text alone. Only two of 93 controls in the first test named another lift that a literal search could pick up.</p>
      <div class="statbox">${metricsTable(runs)}</div>
      <p>On 57 full notices, the earlier reader added two extra links. The new reader kept all 16 recommendations and removed both errors. The 95% interval for precision spans 80.6% to 100%. Both gains involved familiar wording.</p>
      <p><strong>How much was new?</strong> Excluding notices that reused a sentence of 20 letters or more left 22. Both versions found all four recommendations without extras. An advantage on unfamiliar writing is still unproven.</p>
      <p><strong>After corrections.</strong> These scores use the same notices that helped us fix the reader.</p>
      <div class="statbox">${metricsTable([['215 advisories',agency['refined-results']],['12 network notices',agency['network-rerun']]])}</div>
      <p>Historical data provided by MassDOT through MBTA LAMP and V3. Identifying a reference cannot establish whether a lift worked or whether anyone could complete a trip.</p>
    </div>
  </details>
  <details class="study" id="languageStudy">
   <summary>Earlier English challenges and New York transfer</summary>
   <div class="studyBody">
    <p>On 80 synthetic notices the earlier reader matched ${fresh.metrics.upgraded.exact} exactly, with ${percent(fresh.metrics.upgraded.precision)} precision and ${percent(fresh.metrics.upgraded.recall)} recall. We used those errors to revise the rules. The last column shows repeat tests on known wording.</p>
    <div class="statbox"><table><thead><tr><th>Exact messages</th><th>First run</th><th>Rerun</th></tr></thead><tbody>
    <tr><td>Passenger challenge</td><td>${fresh.metrics.upgraded.exact} / ${fresh.cases}</td><td>${fresh.regression} / ${fresh.cases}</td></tr>
    ${[['english-test','First English challenge'],['english-final','Second English challenge'],['external-test','New York inventory']].map(([key,title])=>{
      const s=language[key];return `<tr><td>${title}</td><td>${s.first.exact} / ${s.cases}</td><td>${s.metrics.upgraded.exact} / ${s.cases}</td></tr>`;
    }).join('')}</tbody></table></div>
    <p>All 33 ID links in the New York sample were also found by literal matching. This checks unfamiliar equipment formats. It does not show simultaneous outages or an advantage over that baseline.</p>
    <p>Historical equipment alternatives obtained from the <a href="https://www.mta.info/developers/display-elevators-NYCT">New York MTA</a> and stored locally. Possibly stale. No guarantee of accuracy, completeness or timeliness. No endorsement or travel guidance.</p>
   </div>
  </details>
  <details class="study" id="forecastStudy">
   <summary>Can we predict a wording change within an hour?</summary>
   <div class="studyBody">
    <p>Only ${forecast['2026'].events} of ${forecast['2026'].n.toLocaleString('en-US')} eligible alerts changed in January–November 2026. A logistic model trained through 2023 ranked revisions better when it included language and nearby alerts, but its probabilities were less accurate than timing alone.</p>
    <div class="statbox"><table><thead><tr><th>Period and model</th><th>AUC ↑</th><th>Brier ↓</th><th>Caught</th><th>Queued</th></tr></thead><tbody>${rows}</tbody></table></div>
    <p>Higher AUC means better ranking. Lower Brier scores mean smaller probability errors. At the 5% threshold with a minimum history check, the context model caught only 3 of 23 changes in 2026. Only 405 alerts were eligible in 2025, and just four changed.</p>
    <p><strong>Experimental only.</strong> The desk makes no decision from a forecast. A revision concerns the published text. It cannot tell us when a lift will work again.</p>
   </div>
  </details>`;
}
function studyView(d){
  const first=d.transfer,check=d['confirmation-results'];
  if(!first||!check)return '';
  const measures={
    n25:first.metrics.number_as_of,a25:first.metrics.review,regression:d['transfer-retest'].metrics.review,
    n23:check.metrics.number_as_of,a23:check.metrics.review
  };
  return `<details class="study" id="archiveStudy"><summary>Boston archive tests and two past mistakes</summary><div class="studyBody">
  <p>An independent AI review pass labeled timed instructions before each first run. The same agency can reuse its language across years. Neither sample represents a field trial.</p>
  ${metrics(measures,{n25:'2025 · time-aware number search',a25:'2025 · initial agent',regression:'2025 · after expiry fix',n23:'2023 · time-aware number search',a23:'2023 · revised agent, first run'})}
  <p>The initial agent kept two expired references. After correction it matched all 42 pairs on a rerun. On 32 new pairs from 2023 it missed one instruction found only in a heading. The current version reads that heading when the description is empty.</p>
  <div class="examples"><button class="plain" data-example="Y25-09">Inspect an expired notice →</button><button class="plain" data-example="Y23-24">Inspect a heading-only case →</button></div>
  </div></details>
  ${d.wide?.length?'':searchStudyView(d)}`;
}
function searchStudyView(d){
  return `<details class="study" id="searchStudy"><summary>Pinecone search · ${d.wide?.length?'Try '+d.wide.length+' questions at new stations':'Inspect 145 recorded questions'}</summary><div class="studyBody">
  ${d.wide?.length?stationReplay(d.wide)+'<h3>Earlier test · 145 recorded questions</h3>':''}
  <p>For the last 25 questions, the private Sprite searched 22 sample draft lines. Raw top two found 22 of 28 relevant lines with 28 extras. Filtering found 19 with five extras. Every original result stays visible for review.</p>
  <p><strong>Current replay on known questions.</strong> The suggestions below include later fixes. All 145 questions are synthetic. A suggestion can help an editor find a sentence. It cannot confirm service status.</p>
  <div id="searchBox" class="statbox"><label class="picker"><span class="upper">Recorded Pinecone query</span><select id="searchCases"></select></label><div id="searchProof"></div></div></div></details>`;
}
function enableStudies(d){
  const select=$('#searchCases');
  if(!select)return;
  if(d.wide?.length)enableStationReplay(d.wide);
  document.querySelectorAll('[data-example]').forEach(button=>button.onclick=()=>openLab(null,button.dataset.example));
  const tests=d.lookups;
  select.innerHTML=tests.map(({question:q},i)=>option(i,cases[q.station].name+' · '+q.query)).join('');
  const show=()=>{
    const {question:q,raw,chosen}=tests[Number(select.value)];
    const omitted=q.expected.filter(id=>!chosen.some(row=>row.id===id));
    const extra=chosen.filter(row=>!q.expected.includes(row.id));
    const description=key=>esc(d.bulletins.find(doc=>doc.id===key)?.text||'No result');
    $('#searchProof').innerHTML=`<h3>${esc(q.query)}</h3>
      <p class="queryNote">${q.expected.length?'Expected '+esc(q.expected.join(', ')):'No supported answer'} · ${esc(q.reason)}</p>
      ${omitted.length||extra.length?`<p class="reviewDiff">Compared with the label · ${omitted.length} missed · ${extra.length} extra</p>`:''}
      <div class="excerpts"><article><div class="upper">Current suggestions · Retest</div>
        ${chosen.length?`<ul id="shortList">${chosen.map(r=>`<li><strong>${esc(r.id)}</strong> ${description(r.id)}
          <small>Shared concepts · ${esc(r.evidence.join(', '))}</small></li>`).join('')}</ul>`:'<p>No suggested line. Check the original ranking.</p>'}
        </article><article><div class="upper">Pinecone · Original hybrid ranking</div>
        <ol id="rawList">${raw.map(id=>`<li><strong>${esc(id)}</strong> ${description(id)}${omitted.includes(id)?'<small class="reviewDiff">Relevant line missing from shortlist</small>':''}</li>`).join('')}</ol>
        </article></div>`;
  };
  select.onchange=show;show();
}

// Replay saved ranks in isolation. Labels only score the recorded suggestions.
function stationReplay(rows){
  const groups=['test','follow','dev'].map(key=>{
    const group=rows.filter(q=>q.split===key);
    const title=key==='test'?'New stations':key==='follow'?'New wording':'Development';
    return group.length?option(key,title+' · '+group.length+' questions'):'';
  });
  return `<section id="wideSearch" aria-label="Search at new stations">
    <div class="wideHeader"><h3>Which lines would you check?</h3>
      <label class="picker"><span class="upper">Test group</span><select id="wideSplit">${groups.join('')}</select></label>
    </div>
    <p>Search 12 fictional drafts at one station. Pinecone ranks the lines. Two experimental filters try to narrow the list. Neither can change a hold. <button class="link" id="earlierSearch">Jump to the earlier 145 questions ↓</button></p>
    <div id="wideScores"></div>
    <button id="wideCaseJump" class="link">Inspect the closed lift at Summit →</button>
    <button id="trialJump" class="link">Try your own wording ↓</button>
    <div class="widePick">
      <label class="picker"><span class="upper">Station</span><select id="wideStation"></select></label>
      <label class="picker"><span class="upper">Question</span><select id="wideQuery"></select></label>
      <div class="steps"><button id="widePrev" aria-label="Previous question">←</button><button id="wideNext" aria-label="Next question">→</button></div>
    </div>
    <div class="wideCase">
      <div id="widePrompt" aria-live="polite" aria-atomic="true"></div>
      <div class="row">
        <button id="wideReveal" class="plain" aria-expanded="false" aria-controls="wideComparison">Compare with labels</button>
        <button id="wideError" class="link">Find a miss or extra →</button>
      </div>
      <div id="wideComparison" hidden></div>
      <details id="wideRanks"><summary class="more">All 12 lines in Pinecone order</summary><ol></ol></details>
    </div>
    <div id="trialMount"></div>
  </section>`;
}
function enableStationReplay(rows){
  const split=$('#wideSplit'),place=$('#wideStation'),picker=$('#wideQuery');
  const reveal=$('#wideReveal'),comparison=$('#wideComparison'),ranks=$('#wideRanks');
  const raw=q=>q.docs.slice(0,2).map(doc=>doc.id);
  const methods=[['Raw top two',raw],['Previous filter',q=>q.previous],['New filter',q=>q.selected]];
  const difference=(left,right)=>left.filter(id=>!right.includes(id));
  const missed=q=>difference(q.expected,q.selected);
  const extra=q=>difference(q.selected,q.expected);
  const differs=q=>missed(q).length||extra(q).length;
  const percent=(n,total)=>total?(100*n/total).toFixed(1)+'%':'—';
  let group,active;
  function showScores(){
    const total=group.reduce((sum,q)=>sum+q.expected.length,0);
    const controls=group.filter(q=>!q.expected.length);
    const metrics=methods.map(([name,ids])=>{
      const proposed=group.flatMap(ids).length;
      const found=group.reduce((sum,q)=>sum+ids(q).filter(id=>q.expected.includes(id)).length,0);
      const falseAlarms=controls.filter(q=>ids(q).length).length;
      return `<div><span class="upper">${name}</span>
        <strong>${found} / ${total} found</strong>
        <span>${proposed-found} extra · ${total-found} missed</span>
        <span>Precision ${percent(found,proposed)} · Recall ${percent(found,total)}</span>
        <span>False leads on ${falseAlarms} / ${controls.length} unsupported queries</span>
      </div>`;
    });
    const origin=split.value==='test'?'Original filter vs. station filter, frozen before seeing these five stations.':split.value==='follow'?'Station filter vs. revised filter on new questions about familiar drafts.':'Original vs. station filter on cases used for development.';
    $('#wideScores').innerHTML=`<div class="wideTotals">${metrics.join('')}</div>
      <p class="mini">${origin} Scores use AI labels. Unsupported questions have no relevant line.</p>`;
  }
  function showQuestion(q){
    if(q.station!==active?.station||q.split!==active?.split){
      place.value=q.station;
      const local=group.filter(row=>row.station===q.station);
      picker.innerHTML=local.map((row,i)=>option(row.id,(i+1)+' · '+row.query)).join('');
    }
    active=q;
    picker.value=q.id;
    const line=doc=>`<b>${esc(doc.id)}</b> ${esc(doc.text)}
      ${/\b(closed|unavailable|out of service|under repair|out of order)\b/i.test(doc.text)?'<span class="reviewDiff">Check closure wording</span>':''}`;
    $('#widePrompt').innerHTML=`<div class="upper">Question ${group.indexOf(q)+1} of ${group.length} · ${esc(q.id)}</div>
      <h4>${esc(q.query)}</h4><div class="upper">First two lines · recorded Pinecone search</div>
      <ul>${q.docs.slice(0,2).map(doc=>`<li>${line(doc)}</li>`).join('')}</ul>
      <p class="mini" id="wideRankNote">Rank shows text similarity. Either line can be unrelated or describe a closure.</p>`;
    enableDraftTrial($('#trialMount'),q);
    comparison.hidden=true;
    comparison.innerHTML='';
    reveal.textContent='Compare with labels';
    reveal.setAttribute('aria-expanded','false');
    ranks.open=false;
    ranks.querySelector('ol').innerHTML=q.docs.map(doc=>`<li>${line(doc)}</li>`).join('');
  }
  reveal.onclick=()=>{
    const q=active,open=comparison.hidden;
    reveal.setAttribute('aria-expanded',String(open));
    reveal.textContent=open?'Hide comparison':'Compare with labels';
    comparison.hidden=!open;
    if(!open)return;
    const omissions=missed(q),extras=extra(q);
    const result=differs(q)?omissions.length+' missed · '+extras.length+' extra':'Exact match';
    const labels=q.expected.length?'Relevant lines · '+q.expected.join(', '):'No supported answer';
    const compared=q.docs.map((doc,i)=>{
      const tags=methods.filter(([,ids])=>ids(q).includes(doc.id)).map(([name])=>name);
      const issue=omissions.includes(doc.id)?'Missed':extras.includes(doc.id)?'Extra':'';
      if(!tags.length&&!issue)return '';
      return `<li><b>${esc(doc.id)}</b> ${esc(doc.text)}
        <small>Rank ${i+1} · ${q.expected.includes(doc.id)?'Relevant':'Outside label'}
          ${q.selected.includes(doc.id)?esc(' · Matched '+(q.evidence[q.selected.indexOf(doc.id)]||[]).join(', ')):''}
          ${issue?`<span class="reviewDiff">${issue} in new filter</span>`:''}
          ${tags.map(tag=>`<span>${tag}</span>`).join('')}</small></li>`;
    });
    comparison.innerHTML=`<div class="wideVerdict ${differs(q)?'reviewDiff':''}">
      <strong>New filter · ${result}</strong><div>${esc(labels)}</div></div>
      ${q.retest?`<div class="wideRerun"><span class="upper">After changes · known example</span>
      ${q.retest.length?q.retest.map(id=>`<div><b>${esc(id)}</b> ${esc(q.docs.find(d=>d.id===id).text)}</div>`).join(''):'No suggestion.'}</div>`:''}
      ${q.selected.length?'':'<p class="mini">The new filter suggested no lines.</p>'}
      ${q.reason?`<p class="mini">${esc(q.reason)}</p>`:''}
      ${q.previous.length?'':'<p class="mini">The previous filter suggested no lines.</p>'}
      <ul>${compared.join('')}</ul>`;
  };
  function loadGroup(){
    group=rows.filter(q=>q.split===split.value);
    const stations=unique(group.map(q=>q.station));
    place.innerHTML=stations.map(key=>option(key,key.charAt(0).toUpperCase()+key.slice(1))).join('');
    $('#wideError').hidden=!group.some(differs);
    showScores();
    showQuestion(group[0]);
  }
  const step=n=>group[(group.indexOf(active)+n+group.length)%group.length];
  $('#earlierSearch').onclick=()=>$('#searchCases').focus();
  $('#widePrev').onclick=()=>showQuestion(step(-1));
  $('#wideNext').onclick=()=>showQuestion(step(1));
  $('#wideError').onclick=()=>{
    for(let i=1;i<=group.length;i++){
      const q=step(i);
      if(differs(q)){showQuestion(q);reveal.click();break}
    }
  };
  $('#wideCaseJump').onclick=()=>{
    split.value='test';
    loadGroup();
    showQuestion(group.find(q=>q.id==='summitQ06'));
    reveal.click();
    reveal.focus();
  };
  $('#trialJump').onclick=()=>{
    $('#draftTrial').open=true;
    $('#trialQuery').focus();
    $('#draftTrial').scrollIntoView({block:'start'});
  };
  split.onchange=loadGroup;
  place.onchange=()=>showQuestion(group.find(q=>q.station===place.value));
  picker.onchange=()=>showQuestion(group.find(q=>q.id===picker.value));
  loadGroup();
}
