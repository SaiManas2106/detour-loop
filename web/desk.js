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
const sign=(x,y,n,place,state)=>{
 const active=state==='active', color=active?'#ff8b67':'#a7c3d3';
 return `<g transform="translate(${x} ${y})">
 <rect x="-83" y="-80" width="166" height="166" rx="14" fill="#163448" stroke="#426178"/>
 <path d="M-59 20h118" stroke="#547489" stroke-width="2"/>
 <g fill="#203f55" stroke="#d7e9ef" stroke-width="2"><path d="M-33 19v-63h66v63M-24 19v-54h48v54M0-34v53"/>
 <path d="M-15-52v-12m-5 5 5-5 5 5m25-5v12m-5-5 5 5 5-5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
 <path d="M40-17h5v10h-5z"/></g>
 ${active?'<circle cx="27" cy="10" r="15" fill="#ff875f" stroke="#163448" stroke-width="3"/><path d="M22 5l10 10M32 5 22 15" stroke="#10283a" stroke-width="3" stroke-linecap="round"/>':''}
 <text y="47" fill="white" font-size="21" font-weight="700">Lift ${esc(n)}</text>
 <text y="68" fill="${color}" font-size="13" font-weight="600">${esc(stateText[state]||'Unverified')}</text>
 <text y="110" fill="#d2e0eb" font-size="14">${esc(place)}</text></g>`;
};
function draw(s){
 const notices=s.notices,first=notices[0],links=s.links;
 const left=first?.lift||'?', right=notices[1]?.lift||links[0]?.to;
 const arrow=(start,end,y,txt,danger)=>{
  const dir=start<end?1:-1, col=danger?'#ff916e':'#acccdb';
  return `<path class="flow" d="M${start} ${y}H${end}" fill="none" stroke="${col}" stroke-width="3" stroke-dasharray="8 5"/>
    <path d="M${end-dir*10} ${y-7}l${dir*10} 7 -${dir*10} 7" fill="none" stroke="${col}" stroke-width="3" stroke-linejoin="round"/>
    <text x="310" y="${y-12}" fill="${col}" font-weight="650" font-size="16">${esc(txt)}</text>`;
 };
 let caption='', body='', arcText=[];
 const location=(n)=>n?.header?.split(/ elevator/i)[0]||'Referenced lift';
 const path=(a,b)=>links.some(l=>l.from===a&&l.to===b);
 const conflict=(a,b)=>s.conflicts.some(l=>l.from===a&&l.to===b);
 const change=s.status==='updated';
 if(right){
   body=sign(118,109,left,location(first),first.state)+sign(502,109,right,location(notices[1]),notices[1]?.state);
   if(path(left,right)){body+=arrow(209,410,path(right,left)?82:114,'Names '+right,conflict(left,right));arcText.push(left+' to '+right)}
   if(path(right,left)){body+=arrow(410,209,158,'Names '+left,conflict(right,left));arcText.push(right+' to '+left)}
   if(!arcText.length)body+=`<text x="310" y="106" fill="#badfe2" font-size="17" font-weight="600">${change?'Advice revised':'No verified link'}</text>
    <text x="310" y="131" fill="#b9ced9" font-size="14">${change?'See source text':'Await evidence'}</text>`;
 }else body='<text x="310" y="110" font-size="18" fill="white">No linked lift in this observation</text>';
 const uses=unique(s.conflicts.map(e=>useText[e.use])).join(' and ');
 if(uses)caption='<strong>Check '+esc(uses)+'.</strong> ';
 if(s.possible.length)caption+='<strong>Timing uncertain.</strong> A notice has no end time. ';
 if(s.unverified.length)caption+='Other references to check independently: '+s.unverified.map(x=>'lift '+esc(x)).join(', ')+'. Availability is unknown.';
 else if(change)caption='The updated notices replace the circular directions. The shuttle is mentioned in both sources.';
 else if(uses)caption+='Both lifts are listed as unavailable. No replacement is supported by this pair.';
 else if(!s.possible.length)caption='Only information known at this point is shown. No lift is verified as working.';
 const danger=uses?'danger':change?'update':'';
 $('#map').innerHTML=`<div class="row"><h2>Lift references</h2><span class="tag ${danger}">${label[s.status]}</span></div>
 <svg role="img" aria-label="${esc(label[s.status]+'. '+notices.map(n=>'Lift '+n.lift+', '+stateText[n.state]).join('. ')+'. '+arcText.join(', '))}" viewBox="0 0 620 236" text-anchor="middle">
 <defs><pattern id="dots" x="0" y="0" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="3" cy="3" r="1" fill="#36556a"/></pattern></defs>
 <rect x="0" y="9" width="620" height="212" fill="url(#dots)"/>${body}</svg>
 <div class="caption">${caption}</div>`;
}
function source(n,s){
 const flags=[...s.conflicts,...s.possible].filter(e=>e.source===n.id).sort((a,b)=>a.offset-b.offset);
 let last=0, text='', original=n.text||'';
 for(const f of flags){
    if(f.offset<last)continue;
    text+=esc(original.slice(last,f.offset))+'<mark>'+esc(f.to)+'</mark>'; last=f.offset+f.length;
 }
 text+=esc(original.slice(last));
 return `<details><summary><span class="code">#${esc(n.id)}</span><strong>Lift ${esc(n.lift)}</strong><span class="snippet">${stateText[n.state]} · ${time(n.modified)}</span></summary>
 <div class="inside"><h3>${esc(n.header)}</h3><p>${text||'No description supplied.'}</p>
 <div class="meta">Modified · ${stamp(n.modified)}<br>Start · ${stamp(n.start)}<br>End · ${stamp(n.end)} (${esc(n.certainty)})${n.closed?'<br>Closed · '+stamp(n.closed):''}</div></div></details>`;
}
function draftView(d){
 const action={hold:'Hold',review:'Recheck',candidate:'Search suggestion',unchanged:'No match'}[d.action];
 const hit=d.retrieval,r=hit?.ranks;
 let why=d.basis?('Matched by '+(d.basis==='place'?'place alias':'lift number')+' · '+d.matched.join(', ')+'. Review against the notices.'):
   'No explicit link found. This does not verify the sentence.';
 if(hit)why+=' Search rank '+hit.position+'.'+(r?' Text '+(r.bm25??'unranked')+' · Semantic '+(r.semantic??'unranked')+'.':'');
 return `<details class="${d.action}"><summary><small>${action}${d.basis?' / '+(d.basis==='place'?'Place name':'Lift ID'):''}</small>${esc(d.text)}</summary><div class="mini">${esc(why)}</div></details>`;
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
 $('#times').innerHTML=data.times.map((t,i)=>`<button data-index="${i}" aria-label="Event ${i+1}, ${stamp(t)}, Boston time" title="${stamp(t)} Boston" aria-pressed="${s.step===i}">${time(t)}</button>`).join('');
 for(const [index,t] of data.times.entries())if(day(t)!==day(data.times[0])){
   $('#times').children[index].insertAdjacentHTML('beforeend','<small>+1d</small>');
 }
 draw(s);
 const items=proofCards(s);
 $('#proof').innerHTML=items+`<button id="copyToLab" class="link">Test an edited copy →</button>`;
 $('#copyToLab').onclick=()=>openLab(s);
 $('#evidence').innerHTML=s.notices.map(n=>source(n,s)).join('');
 $('#action').innerHTML=`<h2>${esc(s.title)}</h2><p>${esc(s.why)}</p>`+(s.revision?`<blockquote><strong>Source wording · review before use</strong><br>${esc(s.revision)}<br><small>${s.notices.map(n=>'#'+esc(n.id)).join(' / ')}</small></blockquote>`:'');
 const docs=custom?s.custom||[]:s.drafts;
 $('#drafts').innerHTML=docs.map(draftView).join('');
 $('#explain').textContent=custom?'Custom text · Local comparison only.':'Illustrative copy · Select a sentence for evidence.';
 $('#agent').innerHTML=`<details><summary class="more">How did the agent decide?</summary><p class="mini">${stamp(s.at)} · Boston time. The agent checks each visible revision and its time window before following numbered directions. It cannot certify a route.</p><p class="mini">${custom?'Only local rules ran on your text.':s.connector==='local'?'Local screening uses numbers and a small place dictionary. Pinecone has not run.':s.connector==='unavailable'||s.connector==='empty'?'Retrieval incomplete. Review manually. Local checks remain visible.':s.connector==='idle'?'No bounded active notices for search.':'Pinecone '+esc(s.method)+' · '+esc(modes[s.connector])+'. A search hit only suggests review.'}</p></details>`;
 $('#check').hidden=custom;$('#check').textContent=s.checked?'Undo review':'Mark reviewed';
 $('#ack').textContent=custom?'Custom text is excluded from the saved watchlist.':s.checked?'Reviewed for this version only. Nothing was published.':'Review marks stay on this version. Nothing is published.';
 if(recording){
  $('#edit').hidden=$('#check').hidden=true;
  $('#ack').textContent='Read-only replay of a private Fly Sprite run on December 28, 2026. All search results are recorded.';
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
$('#times').onclick=async e=>{
 const i=e.target.dataset.index;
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
 stop();const s=current;
 const report={title:'Detour Loop · historical editorial review only',source:'Data provided by MassDOT through MBTA LAMP',archive:'https://performancedata.mbta.com/',asOfUTC:new Date(s.at*1000).toISOString(),
  limitation:'No route or service guarantee. Sample drafts are illustrative. No endorsement.',...s};
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
 link.download='detour-'+s.station+'-'+s.at+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
function view(active){
 stop();
 for(const [tab,panel] of [['reviewTab','workspace'],['labTab','lab'],['reportTab','report']]){
   $('#'+panel).hidden=panel!==active;
   const button=$('#'+tab);
   if(panel===active) button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');
 }
 $('#mode').hidden=active!=='workspace';
}
$('#reviewTab').onclick=()=>view('workspace');
function metrics(src,names){
 return '<div class="statbox"><table><thead><tr><th>Method</th><th>Found</th><th>Extra</th><th>Missed</th></tr></thead><tbody>'+
 Object.entries(names).map(([id,name])=>{
   const row=src[id];return '<tr><td>'+name+'</td>'+(row?.tp==null?'<td colspan="3">Unmeasured</td>':'<td>'+row.tp+'</td><td>'+row.fp+'</td><td>'+row.fn+'</td>')+'</tr>';
 }).join('')+'</tbody></table></div>';
}
$('#reportTab').onclick=async()=>{
 view('report');
 const report=$('#report');
 try{
  const studies=await dataset('research');
  const {results:r,retrieval:d,incidence:f,live,bm25,'south-station':south}=studies;
  const recent=south?.status==='possible'?south.notices.filter(n=>south.possible.some(e=>e.source===n.id)):[];
  const rows={...d.methods}, names={id_only:'Lift number',id_alias:'Number + place names'};
  for(const [mode,record,title] of [['bm25',bm25,'Plus Pinecone · text'],['hybrid',live,'Plus Pinecone · hybrid']]){
    if(record?.corpus===d.corpus && record.methods.pinecone_top2_union.mode===mode){
      rows[mode]=record.methods.pinecone_top2_union;
      names[mode]=title;
    }
  }
  report.innerHTML=`<h1>What the evidence supports</h1>
   <p>The editor is checking words in archived notices. The agency may have shared other information. A warning here establishes neither physical failure nor harm to a passenger.</p>
   ${studyView(studies)}
   <h2>How often do the notices point back?</h2>
   <p>Of ${f.cohort.alerts.toLocaleString('en-US')} elevator alerts created January 1 through December 27, 2026, ${f.explicit_end.eligible_alerts} passed the explicit time and identity filters. Five pairs referenced each other. Two also mentioned a third lift. These selected cases cannot establish a systemwide rate.</p>
   ${recent.length===2?`<h2>What happens when the end time is missing?</h2>
    <p>None of the 571 alerts created from October 1 through December 27 supplied an explicit end. A separate local archive check at South Station on ${stamp(south.at)} Boston time found two notices pointing to each other. The watch flags them for review and leaves the timing unresolved.</p>
    <div id="recent">${recent.map(n=>source(n,south)).join('')}</div>`:''}
   <h2>Does a simpler check work?</h2>
   <p>${r.cases} deliberately selected 2024 archive pairs included ${r.expected_edges} directed references worth reviewing. The time-aware number baseline tied our check. All ${r.possible_edges} flags involved uncertain timing. Zero were confirmed by bounded intervals.</p>
   ${metrics(r.metrics,{station:'Station-wide flag',number:'Literal number',number_as_of:'Number with time check',review:'Detour Loop · review candidates',strict:'Bounded conflicts only'})}
   <h2>Which draft sentences deserve a look?</h2>
   <p>${d.total} authored examples across five stations. ${d.expected} merit review, including ambiguous references. Entrance names helped, but this small example set shares vocabulary with the implementation. It measures no operational impact.</p>
   ${metrics(rows,names)}
   <p>${rows.hybrid||rows.bm25?'Pinecone rows replay measurements from a private Fly Sprite on December 28, 2026. Each adds the top two results to the place and number check. No provider request runs on this tab.':'Only offline measurements are available.'}</p>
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
