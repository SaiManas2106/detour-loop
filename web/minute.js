'use strict';
// A single editorial decision. Keep these rehearsal choices separate from all real and practice marks.
function createMinuteReview(recording, audit, timing, fragment){
  const dialog=$('#minuteReview'), body=$('#minuteBody'), back=$('#minuteBack'), next=$('#minuteNext');
  const label=$('#minuteProgress'), bar=$('#minuteTrack'), announce=$('#minuteResponse');
  const [,conflict,,update]=recording.observations.maverick;
  const drafts=Object.fromEntries(conflict.drafts.map(d=>[d.id,d]));
  const record=JSON.parse($('#shiftAudit').textContent);
  const shift=createBostonShift(record,conflict);
  let copyState=-1, splitStep=-1;
  const trace='<button class="bsTrace" data-trace>Follow the entrance line <span aria-hidden="true">→</span></button>';
  const source=lift=>conflict.notices.find(n=>n.lift===lift);
  const links=uniqueEdges(conflict.links.filter(e=>e.use==='exit'));
  const fmt=n=>n.toLocaleString('en-US');
  const chapters=['Draft','Evidence','Deadline','Impact'];
  const actions=['Compare with Detour Loop','Mark reviewed at 05:05','Advance one second','See the 10:15 update','Explore all cases'];
  const headings=['Two outages. One loop.','Lewis Courtyard leads to lift 966.','One second to go.',
    'Time to check again.','A three-hour head start.'];
  let frame=0, selected=new Set();
  function marked(s,word){
    const i=s.indexOf(word);
    return i<0?esc(s):esc(s.slice(0,i))+'<mark>'+esc(word)+'</mark>'+esc(s.slice(i+word.length));
  }
  function diagram(){
    const car=(x,id)=>'<g transform="translate('+x+' 28)">'+
      '<rect x="-45" y="-19" width="90" height="96" rx="14" fill="#133b55" stroke="#477188"/>'+
      '<g fill="none" stroke="#a3c6d9" stroke-width="2.2" stroke-linejoin="round"><path d="M-23 45V3H23V45 M0 3V45 M-29 45H29"/>'+
      '<path d="M-11 -5L-7 -10L-3 -5M3 -10L7 -5L11 -10" stroke-linecap="round"/></g>'+
      '<rect x="-29" y="12" width="58" height="25" rx="4" fill="#ffbf90"/>'+
      '<text y="31" font-size="18" font-weight="800" fill="#45210c">'+id+'</text>'+
      '<text y="66" font-size="13" font-weight="650" fill="#ffe1c9">Outage</text></g>';
    return '<svg class="mrDiagram" viewBox="0 0 360 114" role="img" aria-label="The outage at lift 965 directs passengers to 966. The outage at 966 directs them back to 965." text-anchor="middle">'+
      '<g stroke="#82e6d3" stroke-width="3" stroke-linecap="round" fill="none" stroke-linejoin="round">'+
      '<path d="M100 48Q114 48 125 35T150 22H249 M241 14L249 22L241 30"/>'+
      '<path d="M260 66Q246 66 235 79T210 92H111 M119 84L111 92L119 100"/>'+
      '<circle cx="100" cy="48" r="4" fill="#102b40"/><circle cx="260" cy="66" r="4" fill="#102b40"/></g>'+
      '<text x="180" y="62" fill="#e1fff9" font-size="14" font-weight="650">Use instead</text>'+
      car(54,'965')+car(306,'966')+'</svg>';
  }
  function intro(tag,description,content){
    return '<div class="mrLeft"><div class="mrTag">'+tag+'</div><h2 tabindex="-1" id="minuteTitle">'+headings[frame]+
      '</h2><p class="mrIntro">'+description+'</p>'+content+'</div>';
  }
  function panel(tag,html){
    return '<section class="mrRight" aria-label="'+esc(tag)+'"><h3>'+esc(tag)+'</h3>'+html+'</section>';
  }
  function originals(){
    return '<details><summary>Read the two exit directions</summary>'+links.map(link=>{
      const n=source(link.from);
      return '<p><b>Alert '+esc(n.id)+'</b><br>'+excerpt(n,link)+'</p>';
    }).join('')+'</details>';
  }
  function choices(){
    return intro('Boston · Maverick station · 05:05','A rider needs a step-free exit. Each outage notice sends them to the other broken lift.',
      diagram()+originals())+
      panel('Your role · Transit editor','<h4>Which lines would you pause?</h4>'+
      '<p>Searching by lift number caught one line. Select any others you’d hold before publishing.</p>'+
      '<div class="mrChoices" role="group" aria-label="Choose lines to pause">'+audit.excerpt.map(id=>{
        const chosen=selected.has(id);
        return '<button data-minute-line="'+id+'" aria-pressed="'+chosen+'"><span aria-hidden="true">'+
          (chosen?'✓':'')+'</span><span>'+esc(drafts[id].text)+'</span></button>';
      }).join('')+'</div><p class="mrHint" id="minuteCount"></p>');
  }
  function count(){
    $('#minuteCount').textContent=selected.size+' of '+audit.excerpt.length+' selected to pause';
  }
  function evidence(){
    const n=source('966'), lead=drafts[audit.lead];
    const missed=audit.holds.filter(id=>!selected.has(id)), other=[...selected].filter(id=>!audit.holds.includes(id));
    const reply=missed.length===2?'Both directions need a pause.':missed.length?
      (missed[0]==='m01'?'One more line needs a pause.':'The busway direction also needs a pause.'):
      'You caught both directions.';
    const responses=audit.excerpt.map(id=>{
      const hold=audit.holds.includes(id), destination={m03:'Busway · 965',m01:'Lewis Courtyard',m02:'Blue Line'}[id];
      return '<tr data-answer="'+id+'"><th scope="row">'+destination+'</th><td>'+(selected.has(id)?'Pause':'Keep')+
        '</td><td><span class="'+(hold?'mrPause':'mrKeep')+'">'+(hold?'Pause':'Keep')+'</span></td></tr>';
    }).join('');
    return intro('Boston · 05:05 · Alert evidence','A number search misses the entrance. The alert heading links it to the lift.',
      '<div class="mrCompare"><span>Draft line</span><p>'+marked(drafts.m01.text,'Lewis Courtyard')+'</p>'+
      '<span>Alert '+esc(n.id)+' · Original heading</span><p>'+marked(n.header,'Lewis Courtyard')+'</p></div>'+trace)+
      panel('Editor review · 3 lines','<h4>Hold both directions.</h4><p id="minuteChoiceSummary">'+reply+
      (other.length?' The Blue Line sentence can stay.':'')+'</p>'+
      '<table class="mrVerdicts"><caption>Compare the three draft sentences</caption><thead><tr><th scope="col">Draft line</th>'+
      '<th scope="col">You</th><th scope="col">Detour Loop</th></tr></thead><tbody>'+responses+'</tbody></table>'+
      '<div class="mrLead"><b>One more clue for the editor</b><q>'+esc(lead.text)+'</q>'+
      '<p>The Fly Sprite searched via Pinecone. A local rule flags result '+lead.retrieval.position+'. A person must confirm the lift.</p></div>');
  }
  function deadline(){
    const row=audit.boundary[frame-2], before=row.checked;
    const desc=before?'You reviewed the flagged lines at 05:05. Both are still on hold. What should happen when the estimates expire?':
      'Neither notice changed. The estimated end time passed, so the agent reopened both lines for review.';
    const current=before?'Reviewed at 05:05':'Fresh review needed';
    return intro('Maverick station · Local replay',desc,
      '<div class="mrClock"><small>Boston time · 6 February 2026</small><time>'+time(row.at)+'</time>'+
      '<b>'+current+'</b></div>')+
      panel('The same two notices',conflict.notices.map(n=>
        '<div class="mrExpiry"><b>Lift '+esc(n.lift)+'</b><span>Estimated end '+time(n.end)+'</span><strong>'+
        (before?'1 second left':'Estimate expired')+'</strong></div>').join('')+
        '<div class="mrDecision"><b>'+(before?'Keep the existing review':'Recheck both lines')+'</b><p>'+
        (before?'The agent stays quiet while the review still applies.':'An estimate can expire while a lift is still out. Ask the operator before reusing either direction.')+'</p></div>'+
        '<p class="mrHint">Recorded local check · No new search</p>');
  }
  let activeLine='m01';
  function copies(){
    const {uses,trials,totals,texts,questions}=record;
    const trial=trials[activeLine], changed=copyState===1, restored=copyState===2;
    const entrance=activeLine==='m01';
    const reopened=changed?trial.reopened:restored?trial.after_restore:[];
    const title=!copyState?'Who copied the line?':!entrance?'No copies reopen.':
      changed?'Two copies need review.':'The hold stays in place.';
    const why=!copyState?'Pinecone found two lines about entry and fares. Withdraw one to see who needs to check again.':
      entrance?(changed?'The poster and helpline cited this line. The Sprite blocked both outdated saves.':
        'Restoring the text doesn’t renew either review. The editor must check both copies again.'):
        (changed?'None of these four copies cited the fare desk. The entrance is still on hold.':
          'The fare desk line is back. All four copies kept their review state.');
    const rows=Object.entries(uses).map(([id,use])=>{
      const cites=use.lines.includes(activeLine), flag=reopened.includes(id);
      return '<li data-channel="'+id+'" class="'+(flag?'mrReopen':cites?'mrLinked':'')+'">'+
        '<span>'+esc(use.name)+'</span><b>'+(flag?'Review again':cites?'Cites this line':'No link')+'</b></li>';
    }).join('');
    const cards=questions.N49.expected.map(id=>{
      const entry=id==='m01', target=activeLine===id, focus=target&&copyState;
      const name=entry?'entrance':'fare';
      const status=focus?(changed?'Withdrawn':entry?'Restored · On hold':'Restored'):
        (entry?'On hold · Alert 695484':copyState?'Unchanged':'Draft evidence');
      const action=restored?'Reset both lines':changed?'Restore the wording':'Withdraw '+name+' line';
      const button=(!copyState||target)?'<button id="'+(entry?'mrWithdraw':'mrFare')+'" data-source="'+id+'">'+
        action+' <span aria-hidden="true">→</span></button>':'';
      return '<div class="mrQuote'+(focus&&changed?' mrRemoved':'')+'" data-card="'+id+'">'+
        '<b>'+esc(id.toUpperCase())+' · '+status+'</b><p>'+esc(texts[id])+'</p>'+button+'</div>';
    }).join('');
    const bars=['local','meaning'].map(method=>{
      const n=totals[method].complete;
      return '<div><span>'+(method==='local'?'Local word search':'Pinecone meaning')+'</span><b>'+n+' / 40</b>'+
        '<i style="width:'+n*2.5+'%"></i></div>';
    }).join('');
    return '<div class="mrLeft"><div class="mrTag">Recorded exercise · Fictional draft</div>'+
      '<h2 tabindex="-1" id="minuteTitle">'+title+'</h2>'+
      '<p class="mrIntro">'+why+'</p><div class="mrCards">'+cards+'</div>'+
      '<details><summary>Read the original question</summary><p>'+esc(questions.N49.question)+'</p>'+
      '<p>Both Pinecone meaning and local word search found both lines here. Pinecone full text found only the fare desk.</p></details></div>'+
      panel('Four copies · Fly.io Sprite','<p>After a program restart the Sprite still knew which copies cited the '+
        (entrance?'entrance':'fare desk')+' line. No new search needed.</p>'+
        '<ul class="mrChannels">'+rows+'</ul><div class="mrBench"><b>First two results · 40 answerable questions</b>'+
        '<p>How often did the results include every required line?</p><div class="bsBars">'+bars+'</div></div>'+
        '<p class="mrHint">Separate test on 10 familiar drafts. Both methods also returned results on 20 questions with no answer.</p>');
  }
  function showCopies(state,focusAction=false){
    const focusLine=activeLine;
    if(!state)activeLine='m01';
    copyState=state;
    dialog.dataset.frame='copies';
    dialog.querySelector('.mrHead strong').hidden=false;
    dialog.querySelector('.mrBottom small').textContent='Recorded search · Fictional draft · Practice only';
    label.textContent='Trace copies';
    bar.style.setProperty('--progress','100%');
    body.innerHTML=copies();
    if(!focusAction)body.scrollTop=0;
    next.querySelector('span').textContent='Compare searches';
    $('#minuteRestart').hidden=true;
    (focusAction?body.querySelector('[data-source="'+focusLine+'"]'):$('#minuteTitle')).focus({preventScroll:!focusAction});
    announce.textContent=$('#minuteTitle').textContent+' '+body.querySelector('.mrIntro').textContent;
  }
  function showSplit(step){
    splitStep=step;
    const view=splitExercise(step);
    fragment('split');
    dialog.dataset.frame='split';
    dialog.querySelector('.mrHead strong').hidden=true;
    dialog.querySelector('.mrBottom small').textContent='Recorded search · Fictional draft · Local exercise';
    label.textContent='Pinecone + Sprite · '+(step+1)+' / 4';
    bar.style.setProperty('--progress',((step+1)*25)+'%');
    back.disabled=false;
    $('#minuteRestart').hidden=true;
    next.querySelector('span').textContent=view.action;
    body.innerHTML=view.html;
    view.bind(body);
    body.scrollTop=0;
    announce.textContent='';
    if(dialog.open)$('#minuteTitle').focus({preventScroll:true});
  }
  function returnHandoff(){
    frame=4;
    fragment('minute');
    render();
    $('#mrSplit').focus();
  }
  function handoff(){
    const all=timing.periods.all, delay=timing.incident.delay;
    const gap=Math.floor(delay/3600)+' h '+Math.floor(delay%3600/60)+' min '+delay%60+' s';
    const edits=audit.edits.map(([at,id])=>'<li><time>'+time(at)+'</time><span>Alert '+esc(id)+' revised</span></li>').join('');
    const row=(name,kept,extra)=>'<tr><th scope="row">'+name+'</th><td>'+fmt(kept)+'</td><td>'+fmt(extra)+'</td></tr>';
    const link=(hash,title)=>'<a target="_blank" rel="noopener noreferrer" href="https://saimanas2106.github.io/detour-loop/verify/#'+hash+'">'+title+' ↗</a>';
    const times='<ol class="mrTimeline"><li><time>'+time(timing.incident.due)+'</time><span>Estimates expired</span></li>'+edits+'</ol>';
    const compact=matchMedia('(max-width:740px) and (max-height:740px)').matches;
    return intro('Boston · '+time(update.at).slice(0,5)+' · Revised notices','Both alerts now name a Wood Island shuttle. Verify it before editing.',
      (compact?'<details><summary>See the alert timeline</summary>'+times+'</details>':times)+
      '<div class="mrGap"><b>'+gap+'</b> until the first edit</div>'+
      '<div class="mrMore"><button class="bsTrace" id="mrCopies">Pinecone + Sprite · Trace copies <span aria-hidden="true">→</span></button>'+
      '<button id="mrSplit">Try two searches on one question <span aria-hidden="true">→</span></button></div>')+
      panel('Replay · '+fmt(all.ids)+' Boston alerts','<div class="mrTotals">'+
        '<div><b>'+fmt(all.clock)+'</b>due checks kept</div><div><b>'+fmt(all.stale)+'</b>obsolete reminders avoided</div></div>'+
        '<div class="mrLinks">'+link('reminders','Verify counts')+link('search','Compare search')+'</div>'+
        '<p>Replacing outdated timers avoids repeat work. A calendar with the same rule could match it.</p>'+
        '<table><caption>Additional checks beyond source updates</caption><thead><tr><th scope="col">Method</th><th scope="col">Due checks</th><th scope="col">Obsolete</th></tr></thead><tbody>'+
        row('Updates only',0,0)+row('Every deadline',all.clock,all.stale)+row('Detour Loop',all.clock,0)+'</tbody></table>'+
        '<p class="mrHint">Historical replay. Staff time saved is unmeasured.</p>');
  }
  function showSteps(chapter){
    label.textContent=(chapter+1)+' / 4 · '+chapters[chapter];
    $('#minuteSteps').innerHTML=chapters.map((name,i)=>{
      const state=i<chapter?'data-complete':i===chapter?'aria-current="step" disabled':'disabled';
      return '<button data-chapter="'+i+'" '+state+'><span aria-hidden="true">'+(i<chapter?'✓':i+1)+'</span>'+name+'</button>';
    }).join('');
    bar.style.setProperty('--progress',[25,50,62.5,75,100][frame]+'%');
  }
  $('#minuteSteps').onclick=e=>{
    const button=e.target.closest('button[data-complete]');
    if(!button)return;
    frame=[0,1,2][Number(button.dataset.chapter)];
    render();
  };
  function render(){
    splitStep=-1;
    copyState=-1;
    if(shift.active)return shift.render();
    dialog.querySelector('.mrHead strong').hidden=false;
    dialog.querySelector('.mrBottom small').textContent='Historical notices · Fictional draft · 1 min replay';
    showSteps([0,1,2,2,3][frame]);
    body.innerHTML=[choices,evidence,deadline,deadline,handoff][frame]();
    if(frame===0)count();
    announce.textContent='';
    back.disabled=frame===0;
    $('#minuteRestart').hidden=frame!==4;
    next.querySelector('span').textContent=actions[frame];
    dialog.dataset.frame=String(frame);
    body.scrollTop=0;
    if(dialog.open)$('#minuteTitle').focus({preventScroll:true});
  }
  function reset(){
    shift.reset();
    frame=0;
    selected=new Set(audit.baseline);
    render();
  }
  function dismiss(){
    shift.reset();
    if(dialog.open)dialog.close();
    body.replaceChildren();
    selected.clear();
  }
  function close(){
    const direct=['#shift','#facts','#split','#brook','#copies'].includes(location.hash);
    dismiss();
    if(direct||location.hash==='#minute')fragment('boston');
    $(direct?'#openShift':'#openMinute')?.focus();
  }
  function open(key='minute'){
    reset();
    fragment(key);
    if(key==='split')showSplit(0);
    else if(key==='copies'){
      frame=4;
      render();
      showCopies(0);
    }else if(key!=='minute')shift.start(key==='facts',key==='brook');
    dialog.showModal();
    $('#minuteTitle').focus({preventScroll:true});
  }
  body.addEventListener('click',e=>{
    if(shift.active)return shift.click(e);
    if(e.target.closest('#mrSplit'))return showSplit(0);
    if(e.target.closest('#mrCopies')){
      activeLine='m01';
      return showCopies(0);
    }
    const sourceButton=e.target.closest('.mrCards [data-source]');
    if(sourceButton){
      activeLine=sourceButton.dataset.source;
      return showCopies((copyState+1)%3,true);
    }
    if(e.target.closest('[data-trace]'))return shift.start();
    const button=e.target.closest('button[data-minute-line]');
    if(!button||frame!==0)return;
    const key=button.dataset.minuteLine;
    if(selected.has(key))selected.delete(key);else selected.add(key);
    button.setAttribute('aria-pressed',String(selected.has(key)));
    button.firstElementChild.textContent=selected.has(key)?'✓':'';
    count();
    announce.textContent=$('#minuteCount').textContent;
  });
  function leaveShift(){
    shift.reset();
    fragment('minute');
    if(copyState>=0){showCopies(copyState);return}
    render();
    body.querySelector('[data-trace]')?.focus();
  }
  body.addEventListener('change',e=>{if(shift.active)shift.change(e)});
  next.onclick=()=>{
    if(splitStep>=0)return splitStep===3?returnHandoff():showSplit(splitStep+1);
    if(shift.active)return shift.advance(1,leaveShift);
    if(copyState>=0)return shift.start();
    if(frame===4)return close();
    frame++;render();
  };
  back.onclick=()=>{
    if(splitStep>=0)return splitStep===0?returnHandoff():showSplit(splitStep-1);
    if(shift.active)return shift.advance(-1,leaveShift);
    if(copyState>=0){render();return $('#mrCopies').focus()}
    if(frame>0){frame--;render()}
  };
  $('#minuteClose').onclick=close;
  $('#minuteRestart').onclick=reset;
  dialog.oncancel=e=>{e.preventDefault();close()};
  return {open,dismiss};
}
