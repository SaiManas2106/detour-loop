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
  const chapters=['Your draft','The evidence','The deadline','The handoff'];
  const actions=['Compare with Detour Loop','Mark reviewed at 05:05','Advance one second','See the 10:15 update','Explore the demo'];
  const headings=['Which lines would you pause?','Lift 966 serves that entrance.','Does the review still count?',
    'Both estimates just expired.','Check the shuttle before rewriting.'];
  let frame=0, selected=new Set();
  function marked(s,word){
    const i=s.indexOf(word);
    return i<0?esc(s):esc(s.slice(0,i))+'<mark>'+esc(word)+'</mark>'+esc(s.slice(i+word.length));
  }
  function lift(id){
    return '<div class="mrLift"><span aria-hidden="true"><i></i><i></i></span><b>'+id+'</b>Outage</div>';
  }
  function diagram(){
    return '<div class="mrDiagram" role="img" aria-label="The outage at lift 965 directs passengers to 966. The outage at 966 directs them back to 965.">'+
      lift('965')+'<div class="mrArrows" aria-hidden="true"><svg viewBox="0 0 124 64" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">'+
      '<path d="M4 13H119L109 4M119 13L109 22M120 51H5L15 60M5 51L15 42"/></svg><b>Use instead</b></div>'+lift('966')+'</div>';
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
    return intro('Boston · Maverick station · 05:05','A rider needs a step-free exit. Each notice sends them to the other broken lift. You edit the next station bulletin.',
      diagram()+originals())+
      panel('Example draft · 3 lines','<p>A number search flagged one line. Select any others you’d pause.</p>'+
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
    const reply=missed.length===2?'Both directions still need a hold.':missed.length?
      (missed[0]==='m01'?'One more line needs a hold.':'The busway direction also needs a hold.'):
      'You caught both directions.';
    return intro('Boston · 05:05','A number search misses this line. The alert heading connects the entrance to the lift.',
      '<div class="mrCompare"><span>Draft</span><p>'+marked(drafts.m01.text,'Lewis Courtyard')+'</p>'+
      '<span>Alert '+esc(n.id)+' · Original heading</span><p>'+marked(n.header,'Lewis Courtyard')+'</p></div>'+trace)+
      panel('Editor’s review','<p id="minuteChoiceSummary">'+reply+(other.length?' The Blue Line sentence can stay.':'')+'</p>'+
      '<div class="mrDecision"><b>Hold both directions</b><p>Lift 965 is named directly. The Lewis Courtyard entrance points to 966.</p></div>'+
      '<div class="mrLead"><b>Elsewhere in the draft, which lift is this?</b><q>'+esc(lead.text)+'</q>'+
      '<p>The Sprite searched via Pinecone. A local rule flags result '+lead.retrieval.position+' for a human check. Both holds remain.</p></div>');
  }
  function deadline(){
    const row=audit.boundary[frame-2], before=row.checked;
    const desc=before?'You marked the draft reviewed at 05:05. Both holds remain. Neither alert has changed.':
      'Neither notice has changed. Ask the operator for confirmation before reusing either direction.';
    const current=before?'Reviewed at 05:05':'Fresh review needed';
    return intro('Boston · Local watch',desc,
      '<div class="mrClock"><small>Boston time · 6 February 2026</small><time>'+time(row.at)+'</time>'+
      '<b>'+current+'</b></div>')+
      panel('The same two notices',conflict.notices.map(n=>
        '<div class="mrExpiry"><b>Lift '+esc(n.lift)+'</b><span>Estimated end '+time(n.end)+'</span><strong>'+
        (before?'1 second left':'Estimate expired')+'</strong></div>').join('')+
        '<div class="mrDecision"><b>'+(before?'Keep the existing review':'Recheck both lines')+'</b><p>'+
        (before?'A quiet check shouldn’t interrupt the editor.':'An expired estimate cannot tell us whether either lift works.')+'</p></div>'+
        '<p class="mrHint">Recorded local check · No new search</p>');
  }
  let activeLine='m01';
  function copies(){
    const {uses,trials,totals,texts,questions}=record;
    const trial=trials[activeLine], changed=copyState===1, restored=copyState===2;
    const entrance=activeLine==='m01';
    const reopened=changed?trial.reopened:restored?trial.after_restore:[];
    const title=!copyState?'One rider, two questions.':!entrance?'No copies reopen.':
      changed?'Two copies need review.':'The hold stays in place.';
    const why=!copyState?'Pinecone found the entrance and the fare desk. Withdraw either line to see which drafts depend on it.':
      entrance?(changed?'The Sprite blocked two outdated saves. The fare desk line is unchanged.':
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
    label.textContent='After the handoff';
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
    return intro('Boston · '+time(update.at).slice(0,5),'Both notices now mention Wood Island. Keep the two lines paused until operations confirms the alternative.',
      '<ol class="mrTimeline"><li><time>'+time(timing.incident.due)+'</time><span>Estimates expired</span></li>'+edits+'</ol>'+
      '<div class="mrGap"><b>'+gap+'</b> until the first edit</div>'+
      '<button class="bsTrace" id="mrCopies">Pinecone + Sprite · Trace copies <span aria-hidden="true">→</span></button>'+
      '<button id="mrSplit">Try two searches on one question <span aria-hidden="true">→</span></button>')+
      panel('Across '+fmt(all.ids)+' Boston alerts','<p>Detour Loop kept <b>'+fmt(all.clock)+' deadline checks</b> and avoided <b>'+fmt(all.stale)+' obsolete reminders</b>.</p>'+
        '<table><caption>Additional checks beyond source updates</caption><thead><tr><th scope="col">Method</th><th scope="col">Due checks</th><th scope="col">Obsolete</th></tr></thead><tbody>'+
        row('Updates only',0,0)+row('Every deadline',all.clock,all.stale)+row('Detour Loop',all.clock,0)+'</tbody></table>'+
        '<p class="mrHint">Historical replay. A calendar that cancels superseded reminders can match this. Staff time saved is unmeasured.</p>'+
        '<div class="mrLinks">'+link('reminders','Verify counts')+link('search','Compare search')+'</div>');
  }
  function render(){
    splitStep=-1;
    copyState=-1;
    if(shift.active)return shift.render();
    dialog.querySelector('.mrHead strong').hidden=false;
    dialog.querySelector('.mrBottom small').textContent='Historical notices · Fictional draft · Practice only';
    const chapter=[0,1,2,2,3][frame];
    label.textContent=(chapter+1)+' / 4 · '+chapters[chapter];
    bar.style.setProperty('--progress',((chapter+1)*25)+'%');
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
    const direct=location.hash==='#shift'||location.hash==='#facts'||location.hash==='#split';
    dismiss();
    if(direct||location.hash==='#minute')fragment('boston');
    $(direct?'#openShift':'#openMinute')?.focus();
  }
  function open(direct=false,facts=false,split=false){
    reset();
    fragment(facts?'facts':direct?'shift':'minute');
    if(split)showSplit(0);
    else if(direct)shift.start(facts);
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
