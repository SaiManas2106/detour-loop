'use strict';
const $=s=>document.querySelector(s);
const recording=$('#recording')?JSON.parse($('#recording').textContent):null;
const dataset=key=>recording?recording[key]:fetch('/api/'+key).then(response=>response.json());
const esc=value=>String(value??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
let cases, station='maverick', step=1, current, timer, serial=0, custom=false;
const fmt=(n,opts)=>new Date(n*1000).toLocaleString('en-US',{timeZone:'America/New_York',...opts});
const day=n=>fmt(n,{month:'short',day:'numeric',year:'numeric'});
const time=n=>fmt(n,{hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
const stamp=n=>n?day(n)+' · '+time(n):'Not supplied';
const label={loop:'Circular advice', conflict:'Conflicting leg', updated:'Revised advice',unknown:'Uncertain',limited:'Partial evidence'};
const modes={local:'Local review',connected:'Pinecone · live query',cached:'Pinecone · saved result',empty:'No search hits',idle:'No active query',unavailable:'Search unavailable'};
const unique=a=>[...new Set(a)];
const stateText={active:'Listed unavailable',elapsed:'Window elapsed',withdrawn:'Withdrawn',unknown:'Uncertain',open:'Open end',scheduled:'Upcoming'};
const useText={exit:'exit',board:'boarding',transfer:'transfer',enter:'entry',access:'access'};
const story={
 loop:['Two notices. One circular detour.','Each elevator outage notice sends riders to the other lift. Check the bulletin before sharing it.'],
 conflict:['The exit detour hits another outage.','A notice at another station affects this exit. Check the boarding instructions separately.'],
 updated:['A new detour is on record.','Both revised notices mention a shuttle. Review the new wording before updating the bulletin.'],
 limited:['Is the alternative still usable?','Check the fallback against the notices available at this time. A missing warning cannot confirm access.'],
 unknown:['The evidence has changed.','A notice has expired or been withdrawn. Recheck the affected lines before using them again.']
};
const timeName=(s,i)=>i>s.step?['First check','Second check','Later check','Last check'][i]:
 ({loop:'Loop found',conflict:'Conflict',updated:'New wording',unknown:'Recheck',limited:i?'Review':'First notice'}[s.events[i].status]);
function topStory(s){
  const [title,subtitle]=story[s.status];
  $('#headline').textContent=title;
  $('#summary').textContent=subtitle;
  $('#station').textContent=cases[s.station].name;
  $('#observation').textContent=day(s.at)+'  ·  Boston time';
  $('#times').innerHTML=cases[s.station].times.map((t,i)=>`<button data-index="${i}" aria-label="Event ${i+1}, ${stamp(t)}, Boston time. ${timeName(s,i)}" title="${stamp(t)} Boston" aria-pressed="${s.step===i}">
      <span class="timeDot" aria-hidden="true">${i+1}</span><span class="when"><strong>${timeName(s,i)}</strong><span>${time(t)}${day(t)!==day(cases[s.station].times[0])?' +1d':''}</span></span></button>`).join('');
}
function sign(x,n,place,state){
  const active=state==='active', color=active?'#ff9b73':'#b0d5de';
  return `<g transform="translate(${x} 97)" stroke-linejoin="round">
    <g fill="#18384b" stroke="#548095" stroke-width="1.2">
     <path d="M-75-52L-40-72H66L83-54V45L55 60H-57L-75 43Z" fill="#163445"/>
     <path d="M-75-52H55L83-54L66-72H-40Z" fill="#305365"/>
     <path d="M55-52L83-54V45L55 60Z" fill="#112d3f"/>
     <path d="M-75-52H55V60H-75Z" fill="url(#steel)"/>
     <path d="M-53 58V-29H22V58Z" stroke="#90b3c5" fill="#0b2333"/>
     <path d="M-47 57V-23H16V57Z" fill="url(#doors)"/>
     <path d="M-15.5-23V57" stroke="#092535" stroke-width="2.5"/>
     <rect x="-32" y="-46" width="33" height="12" rx="3" fill="#0b2333" stroke="#274659"/>
     <path d="M-23-37v-6m-3 3 3-3 3 3m12-3v6m-3-3 3 3 3-3" stroke="${color}" fill="none" stroke-width="1.4"/>
     <rect x="30" y="-1" width="10" height="22" rx="2" fill="#0e2634"/>
     <circle cx="35" cy="5" r="2" fill="#9ab8c6"/><circle cx="35" cy="14" r="2" fill="${color}"/>
     <path d="M-76 60H55L83 45" stroke="#aac4ce" stroke-width="2"/>
     <path d="M-75 65H57L86 50" stroke="${active?'#f2b756':'#608794'}" stroke-width="3" stroke-dasharray="3 2" fill="none"/>
    </g>
    ${active?`<g transform="translate(43 37)"><circle r="19" fill="#ff845a" stroke="#102838" stroke-width="3"/><path d="M-6-6 6 6 M6-6 -6 6" stroke="#132b39" stroke-width="3.2" stroke-linecap="round"/></g>`:''}
    <text y="91" fill="white" font-size="21" font-weight="680">Lift ${esc(n)}</text>
    <text y="111" fill="${color}" font-size="14" font-weight="600">${esc(stateText[state]||'Not verified')}</text>
    <text y="130" fill="#c2d5df" font-size="13">${esc(place)}</text></g>`;
}
function draw(s){
 const notices=s.notices,first=notices[0],links=s.links;
 const left=first?.lift||'?',right=notices[1]?.lift||links[0]?.to;
 const arrow=(start,end,y,txt,danger)=>{
  const dir=start<end?1:-1,col=danger?'#ff9569':'#c3dce6';
  return `<path class="flow" d="M${start} ${y}H${end}" fill="none" stroke="${col}" stroke-width="2.6" stroke-dasharray="7 5"/>
    <path d="M${end-dir*12} ${y-7}l${dir*12} 7 ${-dir*12} 7" fill="none" stroke="${col}" stroke-width="2.8" stroke-linejoin="round"/>
    <text x="310" y="${y-13}" fill="${col}" font-weight="630" font-size="16">${esc(txt)}</text>`;
 };
 const arcText=[];
 const location=n=>n?.header?.split(/ elevator/i)[0]||'Mentioned only';
 const path=(a,b)=>links.some(l=>l.from===a&&l.to===b);
 const conflict=(a,b)=>s.conflicts.some(l=>l.from===a&&l.to===b);
 const change=s.status==='updated';
 let body='';
 if(right){
   body=sign(111,left,location(first),first.state)+sign(503,right,location(notices[1]),notices[1]?.state);
   if(path(left,right)){body+=arrow(211,411,path(right,left)?80:108,'Points to '+right,conflict(left,right));arcText.push(left+' to '+right)}
   if(path(right,left)){body+=arrow(411,211,149,'Points to '+left,conflict(right,left));arcText.push(right+' to '+left)}
   if(!arcText.length)body+=`<text x="310" y="95" fill="#a2e3dd" font-size="17" font-weight="650">${change?'Advice revised':'No verified link'}</text>
    <text x="310" y="119" fill="#b9ced9" font-size="14">${change?'See source text':'Await evidence'}</text>`;
 }else body='<text x="310" y="110" font-size="18" fill="white">No linked lift in this observation</text>';
 const uses=unique(s.conflicts.map(e=>useText[e.use])).join(' and ');
 let caption=uses?'<strong>Check '+esc(uses)+'.</strong> ':'';
 if(s.possible.length)caption+='<strong>Timing uncertain.</strong> A notice has no end time. ';
 if(s.unverified.length)caption+='Availability unknown for '+s.unverified.map(x=>'lift '+esc(x)).join(' and ')+'.';
 else if(change)caption='The two revisions now give the same shuttle instructions.';
 else if(uses)caption+='Both lifts are listed as unavailable.';
 else if(!s.possible.length)caption='Only information available at this point is shown. No lift is verified as working.';
 const danger=uses?'danger':change?'update':'';
 $('#map').innerHTML=`<div class="row"><h2>Where the notices lead</h2><span class="tag ${danger}">${label[s.status]}</span></div>
 <svg role="img" aria-label="${esc(label[s.status]+'. '+notices.map(n=>'Lift '+n.lift+', '+stateText[n.state]).join('. ')+'. '+arcText.join(', '))}" viewBox="0 0 620 239" text-anchor="middle">
 <defs>
 <linearGradient id="steel" x2="0.8" y2="1"><stop stop-color="#385d72"/><stop offset="1" stop-color="#1b3748"/></linearGradient>
 <linearGradient id="doors"><stop stop-color="#507487"/><stop offset=".46" stop-color="#92aeb8"/><stop offset=".51" stop-color="#658897"/><stop offset="1" stop-color="#3b6378"/></linearGradient>
 <pattern id="dots" x="0" y="0" width="15" height="15" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" fill="#38536a"/></pattern>
 </defs><rect y="6" width="620" height="220" fill="url(#dots)"/>
 <g fill="none" stroke="#345568" opacity=".8"><path d="M8 162H611 M25 142H594 M25 171H594" stroke-dasharray="2 7"/></g>${body}</svg>
 <div class="caption">${caption}</div>`;
}
function source(n,s){
 const flags=[...s.conflicts,...s.possible].filter(e=>e.source===n.id).sort((a,b)=>a.offset-b.offset);
 let last=0, text='', original=n.text||'';
 for(const f of flags){
    if(f.offset<last)continue;
    text+=esc(original.slice(last,f.offset))+'<mark>'+esc(original.slice(f.offset,f.offset+f.length))+'</mark>'; last=f.offset+f.length;
 }
 text+=esc(original.slice(last));
 return `<details><summary><span class="code">#${esc(n.id)}</span><strong>Lift ${esc(n.lift)}</strong><span class="snippet">${stateText[n.state]} · ${time(n.modified)}</span></summary>
 <div class="inside"><h3>${esc(n.header)}</h3><p>${text||'No description supplied.'}</p>
 <div class="meta">Modified · ${stamp(n.modified)}<br>Start · ${stamp(n.start)}<br>End · ${stamp(n.end)} (${esc(n.certainty)})${n.closed?'<br>Closed · '+stamp(n.closed):''}</div></div></details>`;
}
function draftView(d){
 if(d.additional)return `<details class="candidate secondLook"><summary><small>Check wording / rank ${d.additional.rank}</small>${esc(d.text)}</summary><div class="mini">${esc(d.additional.reason)} This is a new local suggestion based on ${recording?"recorded ":""}search results. No hold was added.</div></details>`;
 const action={hold:'Hold',review:'Recheck',candidate:'Search suggestion',unchanged:'No match'}[d.action];
 const hit=d.retrieval,r=hit?.ranks;
 let why=d.basis?('Matched by '+(d.basis==='place'?'place alias':'lift number')+' · '+d.matched.join(', ')+'. Review against the notices.'):
   'No explicit link found. This does not verify the sentence.';
 if(hit)why+=' Search rank '+hit.position+'.'+(r?' Text '+(r.bm25??'unranked')+' · Semantic '+(r.semantic??'unranked')+'.':'');
 return `<details class="${d.action}"><summary><small>${action}${d.basis?' / '+(d.basis==='place'?'Place name':'Lift ID'):''}</small>${esc(d.text)}</summary><div class="mini">${esc(why)}</div></details>`;
}
function explainUpdate(s){
 const box=$('#sourceChange');
 box.hidden=!s.step;
 box.replaceChildren();
 if(!s.step)return;
 const changes=s.source_changes;
 const status={active:'in its stated window',elapsed:'estimate expired',withdrawn:'notice withdrawn',
               scheduled:'scheduled',unknown:'timing uncertain',open:'no end time'};
 const reasons={appeared:'new notice',missing:'missing from this snapshot',metadata:'publication time changed',
                ambiguous:'multiple versions need review',wording:'wording changed',window:'time window changed',
                identity:'lift ID changed',withdrawal:'notice withdrawn'};
 const count=changes.length;
 const expired=count && changes.every(c=>c.fields.length===1 && c.fields[0]==='state' && c.state==='elapsed');
 const title=!count?'No source changes':expired?(count===1?'Estimate expired':'Estimates expired')+' · no new notice':
   changes.every(c=>c.fields.includes('appeared'))?'New notice for lift '+changes.map(c=>c.lift).join(', '):
   changes.every(c=>c.state==='withdrawn')?'Notices withdrawn':
   changes.every(c=>c.fields.includes('wording'))?'The published wording changed':'What changed?';
 if(!count){box.textContent=title;return}
 const items=changes.map(c=>{
    const row=s.notices.find(r=>String(r.id)===c.id);
    const labels=c.fields.filter(k=>k!=='state').map(k=>reasons[k]);
    if(c.fields.includes('state') && !c.fields.includes('withdrawal')){
      const end=row?.impact_end??row?.end;
      labels.push(status[c.state]+(c.state==='elapsed' && end?' at '+time(end):''));
    }
    const action={read:'Read the source',timing:'Check timing',log:'Check the publication record'}[c.task]||'Read the source';
    return '<li><b>'+action+' · '+esc(c.lift?'Lift '+c.lift:'Source')+'</b> · #'+esc(c.id)+' — '+esc(labels.join(', '))+'</li>';
 }).join('');
 const since=stamp(cases[s.station].times[s.step-1]);
 box.innerHTML='<details><summary>'+esc(title)+'</summary><p>Since '+esc(since)+' in Boston</p><ul>'+items+'</ul>'+
   (expired?'<p>Check for a fresh notice before reusing the detour. The estimates cannot confirm restoration.</p>':'')+'</details>';
}
function render(s){
 const data=cases[s.station],mode=$('#mode');
 $('#observation').textContent='Boston  /  '+day(s.at)+'  /  '+time(s.at)+' local';
 $('#station').textContent=data.name; $('#line').textContent=data.line+' Line'; $('#line').className='transit '+data.line;
 $('#cases').value=s.station;
 $('#prev').disabled=s.step===0; $('#next').disabled=s.step===3;
 mode.textContent=modes[s.connector]; mode.className='mode '+(['unavailable','empty'].includes(s.connector)?'bad':s.connector==='local'?'off':'');
 if(recording){
  mode.textContent='Replay · '+{connected:'Pinecone',cached:'Saved result',idle:'No query'}[s.connector];
  mode.className='mode off';
 }
 topStory(s);
 const due=s.next_review;
 $('#reviewDue').hidden=!due;
 const when=due && (day(due.at)===day(s.at)?time(due.at):stamp(due.at));
 const timing=due?[['start','starts'],['end','ends']].filter(([key])=>due[key].length)
   .map(([key,verb])=>`${due[key].length>1?'Lifts':'Lift'} ${due[key].join(' & ')} · window ${verb}`).join(' / '):'';
 $('#reviewDue span').textContent=due?`Recheck by ${when} or on a new update. ${timing}.`:'';
 explainUpdate(s);
 draw(s);
 const items=proofCards(s);
 $('#proof').innerHTML=items+`<div class="proofTools"><button id="copyToLab" class="link">Test an edited copy →</button><button id="openArrival" class="link">Check two starting points →</button></div>`;
 $('#copyToLab').onclick=()=>openLab(s);
 $('#evidence').innerHTML=s.notices.map(n=>source(n,s)).join('');
 $('#action').innerHTML=`<h2>${esc(s.title)}</h2><p>${esc(s.why)}</p>`+(s.revision?`<blockquote><strong>Source wording · review before use</strong><br>${esc(s.revision)}<br><small>${s.notices.map(n=>'#'+esc(n.id)).join(' / ')}</small></blockquote>`:'');
 const docs=custom?s.custom||[]:s.drafts;
 $('#drafts').innerHTML=docs.map(d=>{
   const lead=!custom && s.additional_review?.find(row=>row.id===d.id);
   return draftView(lead?{...d,additional:lead}:d);
 }).join('');
 const others=[...document.querySelectorAll('#drafts .unchanged')];
 const flagged=docs.length-others.length;
 const holds=docs.filter(d=>d.action==='hold').length;
 $('#compareQueue').hidden=custom;
 $('#attention').textContent=holds?holds+' to hold'+(flagged>holds?' · '+(flagged-holds)+' to check':''):flagged?flagged+' to check':'Review required';
 const toggle=$('#showOther');
 toggle.hidden=!flagged||!others.length;
 const expand=on=>{
   for(const node of others)node.hidden=!on;
   toggle.textContent=on?'Hide unmatched lines ↑':'Show '+others.length+' unmatched '+(others.length>1?'lines':'line')+' ↓';
   toggle.setAttribute('aria-expanded',String(on));
 };
 expand(toggle.hidden);
 toggle.onclick=()=>expand(toggle.getAttribute('aria-expanded')!=='true');
 const last=s.step===3;
 $('#followup').innerHTML=`<div><strong>${last?'Check your own wording':'What happens next?'}</strong>
 <p>${last?'Edit a private copy and compare the flagged directions.':'Advance to '+stamp(cases[s.station].times[s.step+1])+' Boston time and compare the evidence.'}</p></div>
 <button class="plain">${last?'Test a copy':'Next observation'} →</button>`;
 $('#followup button').onclick=()=>{
   if(last)return openLab(s);
   $('#next').click();$('#headline').focus({preventScroll:true});window.scrollTo(0,0);
 };
 $('#explain').textContent=custom?'Custom text · Local comparison only.':'Illustrative copy · Select a sentence for evidence.';
 $('#agent').innerHTML=`<details><summary class="more">How did the agent decide?</summary><p class="mini">${stamp(s.at)} · Boston time. The agent checks each visible revision and its time window before following numbered directions. It cannot certify a route.</p><p class="mini">${custom?'Only local rules ran on your text.':s.connector==='local'?'Local screening uses numbers and a small place dictionary. Pinecone has not run.':s.connector==='unavailable'||s.connector==='empty'?'Retrieval incomplete. Review manually. Local checks remain visible.':s.connector==='idle'?'No bounded active notices for search.':'Pinecone '+esc(s.method)+' · '+esc(modes[s.connector])+'. A search hit only suggests review.'}</p></details>`;
 $('#check').hidden=custom;$('#check').textContent=s.checked?'Undo review':'Mark reviewed';
 $('#ack').textContent=custom?'Custom text is excluded from the saved watchlist.':s.checked?'Reviewed for this version only. Nothing was published.':'Review marks stay on this version. Nothing is published.';
 if(recording){
  $('#edit').hidden=$('#check').hidden=true;
  $('#ack').textContent='Read-only replay of a private Fly Sprite run on December 28, 2026. Search ranks are recorded. Extra wording checks run separately.';
  $('#agent .mini:last-child').textContent=s.connector==='idle'?'No bounded active notices for search.':'Recorded Pinecone hybrid search. Select any sentence to inspect its ranks. Only source evidence can support a hold.';
 }
 $('#history').innerHTML=`<details><summary class="more">Observation history · ${s.events.length} of 4 &nbsp; / &nbsp; ${stamp(s.at)} Boston time</summary><ol>${s.events.map(e=>'<li>'+stamp(e.at)+' · '+esc(e.title)+'</li>').join('')}</ol></details>`;
}
function playLabel(){
 $('#play').textContent=timer?'Ⅱ  Pause':'▶  Replay';
 $('#play').setAttribute('aria-label',timer?'Pause replay':'Replay from the first observation');
}
function stop(){if(timer)clearTimeout(timer);timer=null;playLabel()}
function error(){
 stop();$('#fault').hidden=false;
 $('#fault').textContent='Review unavailable. Hold this draft. Refresh the page to retry.';
 $('#workspace').hidden=true;current=null;
}
const post=async data=>{
 if(recording)return recording.observations[data.station][data.step];
 const response=await fetch('/api/review',{method:'POST',headers:{'Content-Type':'application/json','X-Desk':'1'},body:JSON.stringify(data)});
 if(!response.ok)throw Error('Review request failed');
 return response.json();
};
async function load(index,decision=null){
 const ticket=++serial;
 step=index;
 $('#workspace').setAttribute('aria-busy','true');
 $('#check').disabled=$('#save').disabled=true;
 try{
  const request={station,step};
  if(decision)request.decision=decision;
  if(custom&&$('#draftInput').value.trim())request.custom=$('#draftInput').value;
  const state=await post(request);
  if(ticket!==serial)return;
  current=state;render(current);
  $('#workspace').setAttribute('aria-busy','false');
  $('#check').disabled=$('#save').disabled=false;
/*editable-begin*/
  if(custom && (!request.custom || request.custom!==$('#draftInput').value)) invalidateDraft();
/*editable-end*/
 }catch{if(ticket===serial)error()}
}
function editing(on){
 custom=on;$('#scratch').hidden=!on;$('#edit').textContent=on?'Use example':'Try your text';
 if(on){
  $('#draftInput').value=current.drafts.slice(0,2).map(d=>d.text).join('\n');
  $('#draftInput').focus();
 }else $('#draftInput').value='';
}
$('#cases').onchange=e=>{stop();editing(false);station=e.target.value;load(1)};
$('#edit').onclick=()=>{stop();if(current){editing(!custom);load(step)}};
$('#scratch').onsubmit=e=>{e.preventDefault();stop();load(step)};
/*editable-begin*/
function invalidateDraft(){
 if(!custom)return;
 stop();
 $('#save').disabled=true;
 $('#drafts').replaceChildren();
 $('#attention').textContent='Check required';
 $('#showOther').hidden=true;
 $('#explain').textContent='Check the current text before exporting a review.';
 $('#ack').textContent='This draft has no current review.';
}
$('#draftInput').addEventListener('input',invalidateDraft);
/*editable-end*/
$('#times').onclick=async e=>{
 const i=e.target.closest("[data-index]")?.dataset.index;
 if(i!==undefined){stop();await load(+i);$('#times [aria-pressed=true]')?.focus({preventScroll:true})}
};
$('#prev').onclick=()=>{stop();load(Math.max(step-1,0))};
$('#next').onclick=()=>{stop();load(Math.min(3,step+1))};
$('#play').onclick=async()=>{
 if(timer)return stop();
 timer=-1;playLabel();
 async function run(i){
  await load(i);
  if(!timer)return;
  if(i===3)stop();else timer=setTimeout(()=>run(i+1),4800);
 }
 await run(0);
};
$('#check').onclick=()=>{stop();load(step,{version:current.version,checked:!current.checked})};
$('#save').onclick=()=>{
/*editable-begin*/
 if($('#save').disabled||!current)return;
/*editable-end*/
 stop();const s=current;
 const report={title:'Detour Loop · historical editorial review only',source:'Data provided by MassDOT through MBTA LAMP',archive:'https://performancedata.mbta.com/',asOfUTC:new Date(s.at*1000).toISOString(),
  limitation:'No route or service guarantee. Sample drafts are illustrative. No endorsement.',...s};
/*editable-begin*/
 if(custom){
   report.checked=false;
   report.reviewScope='Custom text. No saved decision was applied. Only the custom field describes this copy.';
 }
/*editable-end*/
 downloadJSON('detour-'+s.station+'-'+s.at+'.json',report);
};
function downloadJSON(name,report){
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
 link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}
function view(active){
 stop();
 for(const [tab,panel] of [['reviewTab','workspace'],['labTab','lab'],['impactTab','impact'],['reportTab','report']]){
   $('#'+panel).hidden=panel!==active;
   const button=$('#'+tab);
   if(panel===active) button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
 }
 $('#mode').hidden=active!=='workspace';
}
$('#reviewTab').onclick=()=>view('workspace');
$('#help').onclick=()=>{stop();$('#guide').showModal()};
$('#tourStart').onclick=()=>{
 $('#guide').close();view('workspace');editing(false);station='maverick';
 window.scrollTo(0,0);$('#play').focus();$('#play').click();
};
$('#tourTry').onclick=()=>{$('#guide').close();openLab(null,'demo0')};
function metrics(src,names){
 return '<div class="statbox"><table><thead><tr><th>Method</th><th>Found</th><th>Extra</th><th>Missed</th></tr></thead><tbody>'+
 Object.entries(names).map(([id,name])=>{
   const row=src[id];return '<tr><td>'+name+'</td>'+(row?.tp==null?'<td colspan="3">Unmeasured</td>':'<td>'+row.tp+'</td><td>'+row.fp+'</td><td>'+row.fn+'</td>')+'</tr>';
 }).join('')+'</tbody></table></div>';
}
$('#reportTab').onclick=async()=>{
 view('report');
 const report=$('#report');
 report.textContent='Loading study results…';
 try{
  const studies=studyData || await dataset('research');
  const {results:r,retrieval:d,incidence:f,live,bm25,'south-station':south}=studies;
  const recent=south?.status==='possible'?south.notices.filter(n=>south.possible.some(e=>e.source===n.id)):[];
  const rows={...d.methods}, names={id_only:'Lift number',id_alias:'Number + place names'};
  for(const [mode,record,title] of [['bm25',bm25,'Plus Pinecone · text'],['hybrid',live,'Plus Pinecone · hybrid']]){
    if(record?.corpus===d.corpus && record.methods.pinecone_top2_union.mode===mode){
      rows[mode]=record.methods.pinecone_top2_union;
      names[mode]=title;
    }
  }
  report.innerHTML=`${evidenceView(studies)}
   ${studyView(studies)}
   <details class="study" id="incidenceStudy"><summary>How common are these conflicts?</summary><div class="studyBody">
   <p>Of ${f.cohort.alerts.toLocaleString('en-US')} elevator alerts created January 1 through December 27, 2026, ${f.explicit_end.eligible_alerts} passed the explicit time and identity filters. Five pairs referenced each other. Two also mentioned a third lift. These selected cases cannot establish a systemwide rate.</p>
   ${recent.length===2?`<h2>What happens when the end time is missing?</h2>
    <p>None of the 571 alerts created from October 1 through December 27 supplied an explicit end. A separate local archive check at South Station on ${stamp(south.at)} Boston time found two notices pointing to each other. The watch flags them for review and leaves the timing unresolved.</p>
    <div id="recent">${recent.map(n=>source(n,south)).join('')}</div>`:''}
   </div></details>
   <details class="study" id="baselineStudy"><summary>Simple checks and Pinecone on draft text</summary><div class="studyBody">
   <p>${r.cases} deliberately selected 2024 archive pairs included ${r.expected_edges} directed references worth reviewing. The time-aware number baseline tied our check. All ${r.possible_edges} flags involved uncertain timing. Zero were confirmed by bounded intervals.</p>
   ${metrics(r.metrics,{station:'Station-wide flag',number:'Literal number',number_as_of:'Number with time check',review:'Detour Loop · review candidates',strict:'Bounded conflicts only'})}
   <h2>Which draft sentences deserve a look?</h2>
   <p>${d.total} authored examples across five stations. ${d.expected} merit review, including ambiguous references. Entrance names helped, but this small example set shares vocabulary with the implementation. It measures no operational impact.</p>
   ${metrics(rows,names)}
   <p>${rows.hybrid||rows.bm25?'Pinecone rows replay measurements from a private Fly Sprite on December 28, 2026. Each adds the top two results to the place and number check. No provider request runs on this tab.':'Only offline measurements are available.'}</p>
   </div></details>
   <h2>Read the original records</h2>
   <p>Data provided by MassDOT. Select a notice on the review desk to see its text, identifier and historical dates. Export a review to inspect every decision in that observation.</p>
   <p><a href="https://performancedata.mbta.com/">LAMP data catalog</a> · <a href="https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts">Archive fields</a> · <a href="https://www.opmidatablog.com/latest-posts/measuring-access">Agency methodology</a></p>`;
  enableStudies(studies);
 }catch{report.textContent='Research files unavailable. No performance claim is available.'}
};
async function boot(){
 cases=await dataset('cases');
 $('#cases').innerHTML=Object.entries(cases).map(([k,c])=>'<option value="'+esc(k)+'">'+esc(c.name)+' · '+day(c.times[1])+'</option>').join('');
 playLabel();await load(1);
}
window.addEventListener('DOMContentLoaded',()=>boot().catch(error));
