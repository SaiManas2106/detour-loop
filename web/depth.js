'use strict';
(()=>{
 const modal=$('#depthDialog'), group=$('#depthSet'), method=$('#depthMethod'), pick=$('#depthQuestion');
 const more=$('#depthMore'), next=$('#depthNext'), blank=$('#depthBlank'), full=$('#depthFull');
 const shortNames={
    forgeR01:'Forge · Two lifts',glenQ06:'Glen · Last bus',glenQ02:'Glen · Inspection time',
    forgeR03:'Forge · Adult fare',pierQ02:'Pier · Cash fares',orchardQ01:'Orchard · Vouchers'
 };
 const help={
    hybrid:'The first two results in the recorded Pinecone search.',
    third:'The first three results for every question, including ones with no answer.',
    local:'Two lines ranked by word matches with BM25. Ties follow file order.',
    combined:'Start with the Pinecone pair. Add only lines from the local pair that are missing.',
    matched:'Use as many Pinecone results as the combined list would show for each question.',
    all:'Every line at the selected station, in recorded Pinecone order.'
 };
 let data, entries;
 const label=q=>shortNames[q.id]||q.station[0].toUpperCase()+q.station.slice(1)+' · '+q.id;
 const asLine=(doc,answers,position)=>{
    const hit=answers.includes(doc.id);
    return `<li class="${hit?'depthHit':''}"><span class="depthNumber">${position}</span>
      <div><small>${hit?'Required by the key':'Other result'}</small>${esc(doc.text)}</div></li>`;
 };
 function question(){
    const row=entries.find(r=>r.id===pick.value);
    const q=data.wide.find(it=>it.split===group.value&&it.id===row.id);
    const docs=new Map(q.docs.map(d=>[d.id,d]));
    const lines=row.choices[method.value];
    const missing=row.expected.filter(k=>!lines.includes(k));
    const gap=missing.map(id=>`<p><b>Pinecone rank ${row.choices.all.indexOf(id)+1}</b> ${esc(docs.get(id).text)}</p>`).join('');
    const outcome=!row.expected.length?['No answer in this draft','Even all 12 lines leave the question open. Ask the operator before using a search result.']:
      missing.length?[missing.length===row.expected.length?'Required evidence missing':'Part of the answer is missing',gap]:
        ['All required lines are visible','Check the wording against the source before copying it into the bulletin.'];
    const success=row.expected.length>0&&!missing.length;
    $('#depthCase').innerHTML=`<h3>${esc(q.query)}</h3>
      <ol class="depthList">${lines.map((key,i)=>asLine(docs.get(key),row.expected,i+1)).join('')}</ol>
      <div class="depthVerdict ${success?'depthOK':''}"><strong>${outcome[0]}</strong>${gap||`<p>${outcome[1]}</p>`}</div>`;
    full.open=false;
    full.hidden=method.value==='all';
    full.querySelector('ol').innerHTML=q.docs.map((d,i)=>asLine(d,row.expected,i+1)).join('');
    more.textContent=method.value==='hybrid'?'Show a third line':method.value==='all'?'Back to two lines':'Read all twelve';
    blank.textContent=row.expected.length?'Try a missing fact':'Back to the example';
 }
 function secondLook(){
    const set=data.depth[group.value], scores=set.summary;
    const all=$('#depthEvery').checked;
    function calculate(mode){
       let extra=0, checks=0;
       for(const row of set.cases){
          const opened=row.choices[mode];
          if(all||!row.expected.length||row.expected.some(id=>!opened.includes(id))){
             extra+=row.choices.all.length-opened.length;
             checks++;
          }
       }
       return {checks,extra,lines:scores[mode].lines+extra};
    }
    const selected=calculate(method.value);
    const third=calculate('third'), combined=calculate('combined');
    const s=scores[method.value];
    $('#depthRisk').textContent='Trusting the first list would leave '+(s.partial+s.miss+s.absent)+
      ' questions without enough evidence. Partial answers '+s.partial+' · missed entirely '+s.miss+
      ' · absent from the draft '+s.absent+'.';
    $('#depthCost').innerHTML=`<p><strong>${selected.lines} / ${scores.all.lines} lines</strong><br>
      ${scores[method.value].lines} at first, then ${selected.extra} more across ${selected.checks} questions.</p>
      <p>${all?'Every approach ends up showing the whole draft.':
        'Including those checks, combined pairs show '+combined.lines+' lines. Starting with three shows '+third.lines+'.'}</p>`;
 }
 $('#depthEvery').onchange=secondLook;
 function totals(){
    const set=data.depth[group.value], scores=set.summary;
    const s=scores[method.value], maximum=scores.all.lines, available=set.cases.length-s.absent;
    const atTwo=scores.hybrid;
    const diff=s.lines-atTwo.lines, gain=s.complete-atTwo.complete;
    const delta=diff?`${diff>0?diff:-diff} ${diff>0?'more':'fewer'} lines shown`:'The same line count';
    const coverage=gain?`${Math.abs(gain)} ${gain>0?'more':'fewer'} complete ${Math.abs(gain)===1?'answer':'answers'}`:'the same number of complete answers';
    const cost=method.value==='hybrid'?`${maximum-s.lines} fewer lines up front than reading all twelve each time. ${available-s.complete} questions still lack required evidence.`:
      `${delta} and ${coverage} compared with the first two Pinecone results.`;
    const saved=scores.third.lines-scores.combined.lines;
    const equal=['complete','partial','miss','useful'].every(k=>scores.third[k]===scores.combined[k]&&scores.combined[k]===scores.matched[k]);
    const compare=saved>0&&equal&&scores.combined.lines===scores.matched.lines&&['third','combined','matched'].includes(method.value)
      ?`<p class="depthCompare">Combining both pairs shows <b>${saved} fewer lines</b> than always opening three. Pinecone alone, given the same list size per question, ties the combined result at ${scores.matched.complete} complete answers.</p>`:'';
    const strip=Array.from({length:available},(_,i)=>`<i class="${i<s.complete?'found':i<s.complete+s.partial?'some':'none'}"></i>`).join('');
    $('#depthResult').innerHTML=`<span class="upper">Across ${set.cases.length} questions</span>
      <h3>${s.complete}<small> / ${available}</small></h3>
      <strong>Answerable questions with every required line</strong>
      <div class="depthStrip" aria-hidden="true">${strip}</div>
      <p class="depthKey">${s.complete} complete · ${s.partial} partial · ${s.miss} missed</p>
      <dl>
        <div><dt>Lines opened first</dt><dd>${s.lines} / ${maximum}</dd></div>
        <div><dt>Relevant to the question</dt><dd>${s.useful}</dd></div>
        <div><dt>Other results</dt><dd>${s.extra}</dd></div>
      </dl>
      <p class="depthDifference">${cost}</p>${compare}
      <p><b>${s.absent} questions had no answer.</b> Their ${s.unsupported_lines} suggestions count toward the workload.</p>
      <p class="depthHow">${help[method.value]} The first list is selected without the answer key.</p>`;
    $('#depthSecond').hidden=method.value==='all';
    secondLook();
 }
 function resetSet(){
    entries=data.depth[group.value].cases;
    pick.innerHTML=entries.map(r=>`<option value="${esc(r.id)}">${esc(label(r))}</option>`).join('');
    pick.value=group.value==='test'?'glenQ06':'forgeR01';
    method.value='hybrid';
    totals();question();
 }
 group.onchange=resetSet;
 method.onchange=()=>{totals();question()};
 pick.onchange=question;
 next.onclick=()=>{pick.selectedIndex=(pick.selectedIndex+1)%pick.options.length;question()};
 more.onclick=()=>{
    method.value=method.value==='hybrid'?'third':method.value==='all'?'hybrid':'all';
    totals();question();
    if(method.value==='all')pick.focus();
 };
 blank.onclick=()=>{
    const row=entries.find(r=>r.id===pick.value);
    if(!row.expected.length)resetSet();
    else{
       pick.value=group.value==='test'?'glenQ02':'forgeR03';
       question();
    }
 };
 async function start(){
    stop();
    if($('#guide').open)$('#guide').close();
    $('#depthError').hidden=true;
    const body=modal.querySelector('.depthBody');
    body.setAttribute('aria-busy','true');
    body.classList.add('depthWaiting');
    modal.showModal();
    modal.scrollTop=0;
    try{
       data=studyData || await dataset('research');
       $('#depthSecond').open=false;
       $('#depthEvery').checked=false;
       group.value='follow';resetSet();
       body.classList.remove('depthWaiting');
    }catch{
       $('#depthError').hidden=false;
       $('#depthError').textContent='The saved comparison could not be loaded. Review the complete station draft.';
    }finally{body.setAttribute('aria-busy','false')}
 }
 $('#tryDepth').onclick=start;
 document.addEventListener('click',e=>{if(e.target.closest('#depthJump'))start()});
})();
