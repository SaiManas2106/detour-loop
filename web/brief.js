'use strict';
// A focused way into the same offline desk. Keep source records immutable.
(()=>{
  const host=$('#walkStage'), path=$('#walkRoute');
  const metrics=$('#walkMetrics'), outcomes=$('#walkOutcomes');
  const showResults=createOutcomeGuide(recording.research,JSON.parse($('#fieldAudit').textContent));
  const challenge=$('#walkDecision');
  const placeAudit=JSON.parse($('#locationAudit').textContent);
  const closureAudit=JSON.parse($('#closureAudit').textContent);
  const showClosures=createClosureGuide(closureAudit);
  const showPlaces=createLocationGuide(placeAudit);
  const showDecision=createDecisionGuide(recording.research.wide,JSON.parse($('#decisionAudit').textContent));
  const snapshots=recording.observations.maverick;
  const study=recording.research.busan, pair=study.pairs[0];
  const proof=recording.research.impact, search=recording.research.depth.follow.summary;
  const baseline='To exit, use elevator 401.', warning='Do not use elevator 401.';
  const scenarios=[
    ['Boston · 6 February 2026','Would you publish this detour?',
      'You edit the passenger bulletin at Maverick. Detour Loop checks elevator alerts against your draft and flags the directions to revisit when the evidence changes.',
      'Test the Busan plans','Open the Boston timeline','reviewTab'],
    ['Busan · Maintenance planning','Can you catch the loop before a closure?',
      'Try closing both lifts in a real maintenance plan. The failures are simulated. Which instructions would you hold?',
      'Change a sentence','Explore all '+study.pairs.length+' pairs','tryBusan'],
    ['Browser check · Fictional notices','Same lift number. Different advice.',
      'Two notices refer to each other. Turn the second direction into a warning or type your own wording. The reader runs here, on your device.',
      'See the search evidence','Try the full notice editor','labTab'],
    ['Fly Sprite · Pinecone connector','Which draft line needs a second look?',
      'Two lines match by number or place. Add the recorded ranking to see which indirect reference the editor should check.',
      'Explore the impact','Compare 45 search questions','tryDepth']
  ];
  let step=0;
  const steps=['boston','busan','edit','evidence'];
  const sections=['impact','languages','performance','copy','heading'];
  let section='impact';
  const picked=[1,0,0,0];
  // Practice marks belong to the displayed snapshot and disappear on reload.
  // Never mutate the recorded decisions or send a mark to the private desk.
  const marks=new Set();
  // Use only facts visible at the selected checkpoint. The later edit is not
  // available for the 08:00 decision. The annual counts are a local replay.
  const timing=JSON.parse($('#clockAudit').textContent);
  const minute=createMinuteReview(recording,JSON.parse($('#minuteAudit').textContent),timing,setFragment);
  const shortlist=createShortlistGuide(recording,JSON.parse($('#shortlistAudit').textContent),setFragment);
  const studyBox=$('#clockStudy'), period=$('#clockPeriod');
  const numberOf=n=>n.toLocaleString('en-US');
  const interval=n=>[n>=3600?Math.floor(n/3600)+' h':'',Math.floor(n%3600/60)+' min',n%60+' s'].filter(Boolean).join(' ');
  function story(){
    const snap=snapshots[picked[0]], {due,check,update}=timing.incident;
    $('#openMinute').hidden=picked[0]!==1;
    $('#walkReview').className=picked[0]===1?'walkLink mrShortcut':'walkPrimary';
    const elapsed=snap.at===check, edited=snap.at>=update;
    const title=$('#walkTitle'), intro=host.querySelector('.walkIntro'), track=$('#clockTrack');
    title.textContent=edited?'What if we’d waited?':elapsed?'Why check again?':scenarios[0][1];
    intro.textContent=edited?'The first edit came '+interval(update-due)+' after both estimates expired. Waiting for new wording would have missed the 08:00 check.':
      elapsed?'Both estimates expired '+interval(snap.at-due)+' ago. A quiet feed doesn’t tell you whether either elevator is working.':
      snap.status==='loop'?'Two notices send riders in a circle. Detour Loop helps transit editors catch the affected directions and check them again when the evidence expires.':scenarios[0][2];
    track.hidden=!(elapsed||edited);
    track.replaceChildren();
    if(track.hidden)return;
    const row=(t,label,kind)=>'<li class="'+kind+'"><time>'+time(t)+'</time><span>'+label+'</span></li>';
    track.innerHTML=row(due,'Estimates expire','expired')+row(check,'Review checkpoint','check')+
      (edited?row(update,'First notice revised','update'):'');
  }
  function showPeriod(){
    const s=timing.periods[period.value];
    const total=s.clock+s.stale;
    const row=(name,kept,extra)=>'<tr><th scope="row">'+name+'</th><td>'+numberOf(kept)+'</td><td>'+numberOf(extra)+'</td></tr>';
    const outcome=numberOf(s.clock)+' time checks kept. '+numberOf(s.stale)+' obsolete reminders avoided.';
    $('#clockReport').innerHTML='<p id="clockPool"><strong>'+numberOf(s.ids)+' alerts</strong> · All three methods show the same '+
      numberOf(s.publications)+' source updates.</p>'+
      '<table><caption>Additional prompts beyond those updates</caption><thead><tr><th scope="col">Method</th>'+
      '<th scope="col">Time checks</th><th scope="col">Obsolete prompts</th></tr></thead><tbody>'+
      row('Updates only',0,0)+row('Keep every reminder',s.clock,s.stale)+row('Detour Loop',s.clock,0)+'</tbody></table>'+
      '<div class="clockSplit"><b>'+numberOf(total)+' reminders beyond updates</b>'+
      '<div aria-hidden="true"><i style="width:'+(100*s.clock/total)+'%"></i></div>'+
      '<p><span>'+numberOf(s.clock)+' still due</span><span>'+numberOf(s.stale)+' obsolete</span></p></div>'+
      '<p id="clockDetail">The queue kept '+numberOf(s.starts)+' starts and '+numberOf(s.ends)+
      ' end times. After '+numberOf(s.quiet60)+' of these checks, the same alert had no recorded change for over an hour.</p>';
    $('#clockReadout').textContent=period.selectedOptions[0].textContent+'. '+numberOf(s.ids)+' alerts. '+outcome;
  }
  function setFragment(name){
    try{history.replaceState(null,'','#'+name)}catch{ /* Local previews can restrict URL changes. */ }
  }
  function openClock(){
    period.value='all';
    showPeriod();
    studyBox.querySelector('details').open=false;
    studyBox.showModal();
    studyBox.scrollTop=0;
    if(location.hash!=='#timing')setFragment('timing');
  }
  period.add(new Option('All six periods','all'));
  for(const key of Object.keys(timing.periods).filter(y=>y!=='all')){
    period.add(new Option(key==='2026'?'2026 to Dec 27':key,key));
  }
  period.onchange=showPeriod;
  function closeClock(){
    studyBox.close();
    if(location.hash==='#timing')setFragment('boston');
    if(step===0&&$('#openClock'))$('#openClock').focus();
  }
  $('#clockClose').onclick=closeClock;
  studyBox.oncancel=event=>{event.preventDefault();closeClock()};
  const clockLabel=i=>time(snapshots[i].at).slice(0,5);
  const reviewed=i=>marks.has(snapshots[i].version);
  const affectedLines=s=>s.drafts.filter(d=>d.action===(['updated','unknown'].includes(s.status)?'review':'hold'));
  function reviewNote(i){
    if(reviewed(i))return clockLabel(i)+' reviewed. '+['The hold stays in place.','Both holds stay in place.',
      'Service is still unconfirmed.','Verify the shuttle before editing.'][i];
    const last=snapshots.slice(0,i).findLastIndex((_,j)=>reviewed(j));
    if(last<0)return '';
    const reason=['','A second alert arrived.', 'The estimates expired.', 'The notices changed.'][i];
    return 'Review again. '+reason+' Your '+clockLabel(last)+' mark stays with that version.';
  }
  function reviewControls(i){
    const done=reviewed(i);
    return '<div class="practiceActions"><button id="practiceMark" class="'+(done?'walkLink':'walkPrimary')+
      '">'+(done?'Undo review':'Mark reviewed')+'</button>'+
      (done?'<button id="practiceAdvance" class="walkPrimary">'+(i===3?'See search evidence':'Advance to '+clockLabel(i+1))+
        ' <span aria-hidden="true">→</span></button>':'')+'</div>'+
      '<p class="practiceHint">Practice only. Reload to clear your marks. Nothing is published.</p>';
  }
  function updateReviewLink(){
    const i=picked[0], lines=affectedLines(snapshots[i]), open=$('#practiceLines').open;
    $('#walkReview').setAttribute('aria-expanded',String(open));
    $('#walkReview span').textContent=open?'↑':'→';
    $('#walkReviewLabel').textContent=open?'Close draft lines':reviewed(i)?'View reviewed lines':
      lines.length===1?'Review the flagged line':'Review the '+lines.length+' flagged lines';
  }
  function refreshPractice(){
    const i=picked[0], note=reviewNote(i);
    const flag=$('#practiceNote');
    flag.hidden=!note;
    flag.classList.toggle('recordedMark',reviewed(i));
    flag.textContent=note;
    $('#practicePanel').innerHTML=reviewControls(i);
    $('#practiceLines').ontoggle=()=>{if(step===0)updateReviewLink()};
    updateReviewLink();
  }
  function toggleLines(){
    const box=$('#practiceLines');
    box.open=!box.open;
    updateReviewLink();
    if(!box.open)return;
    box.querySelector('summary').focus({preventScroll:true});
    box.scrollIntoView({block:'nearest'});
  }
  let wording=baseline;
  const arrow=(reverse=false)=>'<svg '+(reverse?'class="walkBack"':'')+' viewBox="0 0 96 16" aria-hidden="true"><path d="M2 8H92M84 1L92 8L84 15" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const lift=(id,down)=>'<div class="walkLift '+(down?'':'walkUnknown')+'"><b>'+esc(id)+'</b><small>'+(down?'Outage':'Unconfirmed')+'</small></div>';
  function diagram(a,b,both){
    const description='Lift '+a+' is out. Its detour points to lift '+b+'. '+
      (both?'Lift '+b+' is also out and points back to lift '+a+'.':'The status of lift '+b+' is unconfirmed.');
    return '<div class="walkScene" role="img" aria-label="'+esc(description)+'">'+lift(a,true)+'<div class="walkArrow">'+arrow()+
      '<span>'+(both?'Loop':'Use instead')+'</span>'+(both?arrow(true):'')+'</div>'+lift(b,both)+'</div>';
  }
  const board=(label,kind,chart='')=>'<div class="walkBoard"><div class="walkBoardTop"><strong>'+esc(label)+'</strong><span>'+esc(kind)+'</span></div>'+chart+'</div>';
  const controls=(label,options)=>'<div class="walkControls" role="group" aria-label="'+label+'">'+
    options.map((v,i)=>'<button data-pick="'+i+'" aria-pressed="'+(picked[step]===i)+'">'+esc(v)+'</button>').join('')+'</div>';
  const result=(note,title,body)=>'<div class="walkResult"><span class="walkFlag">'+esc(note)+'</span><strong>'+esc(title)+'</strong><p>'+esc(body)+'</p></div>';
  const details=(title,body)=>'<details><summary>'+esc(title)+'</summary>'+body+'</details>';
  function boston(){
    const snap=snapshots[picked[0]], both=snap.status==='loop';
    const later=snap.status==='updated'||snap.status==='unknown', revised=snap.status==='updated';
    const a=snap.notices[0].lift,b=later?snap.notices[1].lift:snap.links.find(r=>r.from===a).to;
    const held=affectedLines(snap);
    const searchStep={connected:'Searched Pinecone',idle:'Skipped search',cached:'Reused ranking'}[snap.connector];
    const bar=board('Maverick · Blue Line','Fly Sprite replay · '+searchStep,
      later?'<div class="walkScene" role="img" aria-label="'+
        (revised?'Both alerts now mention a shuttle. Verify the change.':'Neither lift has a confirmed status at this time.')+
        '">'+lift(a,revised)+'<div class="walkArrow"><b>'+(revised?'Shuttle listed':'Estimates expired')+
        '</b></div>'+lift(b,revised)+'</div>':diagram(a,b,both));
    const clocks='<p class="walkPick">Choose a checkpoint · Boston time</p>'+controls('Boston time',snapshots.slice(0,4).map(s=>time(s.at).slice(0,5)));
    const lines='<details id="practiceLines"><summary>'+(later?'Which lines still need review?':'Which draft lines are on hold?')+
      '</summary>'+held.map(d=>{
        const n=snap.notices.find(item=>d.matched.includes(item.lift));
        return '<p class="practiceLine"><b>'+(later?'Recheck':'Hold')+' · '+esc(d.basis)+
          (n?' · Lift '+esc(n.lift)+' · Alert '+esc(n.id):'')+'</b><br>'+esc(d.text)+'</p>';
      }).join('')+
      '<p>Example bulletin. Other lines stay in the draft.</p><div id="practicePanel"></div></details>';
    const note='<p id="practiceNote" hidden></p>';
    const start=bar+'<div class="walkBody">'+clocks;
    if(later){
      const evidence=snap.notices.map(n=>'<p><b>Alert '+esc(n.id)+' · Lift '+esc(n.lift)+'</b><br>'+
        (revised?esc(n.text):'Estimated end at '+time(n.end).slice(0,5)+'. No confirmation of service.')+'</p>').join('');
      return start+result('Boston time · '+time(snap.at),snap.title,revised?
        'Both alerts now mention a shuttle at Wood Island. Check that option with the issuer before rewriting the '+held.length+' lines.':
        'Same notices, later time. Both estimates expired without confirmation of service. Keep both lines under review.')+
        (revised?'<button id="openClock" class="walkLink" aria-haspopup="dialog">Compare '+numberOf(timing.periods.all.ids)+' Boston alerts <span aria-hidden="true">→</span></button>':'')+
        note+lines+details(revised?'Read the revised notices':'Why keep the holds?',evidence)+'</div>';
    }
    const quotes=uniqueEdges(snap.links.filter(e=>e.use==='exit')).map(e=>{
      const n=snap.notices.find(item=>item.id===e.source);
      return '<p><b>Alert '+esc(n.id)+' · Lift '+esc(n.lift)+'</b><br>'+excerpt(n,e)+'</p>';
    }).join('');
    return start+
      result('Boston time · '+time(snap.at),snap.title,both?
        'Pause '+held.length+' lines. One names a lift, the other only an entrance. Ask the operator for a step-free route.':
        'Lift '+a+' points to '+b+'. There is no second alert yet. Verify the alternative before relying on it.')+
      (both?'<div class="walkEvidenceLinks"><button id="openShortlist" class="walkLink" aria-haspopup="dialog">Find missed lines <span aria-hidden="true">→</span></button>'+
        '<button id="openShift" class="walkLink" aria-haspopup="dialog">Trace a Pinecone result <span aria-hidden="true">→</span></button></div>':'')+
      note+details('Read the original exit directions',quotes)+lines+'</div>';
  }
  function busan(){
    const state=pair.outcomes[picked[1]], [a,b]=pair.units, ids=pair.directions[0].rows;
    return board('Dadaepo Beach · Line '+pair.line,'Simulated failures',diagram(a,b,state.cycle))+'<div class="walkBody">'+
      controls('Simulate outages',['Lift '+a+' only','Both lifts'])+
      result('Plan rows '+ids.join(' and '),state.cycle?'Hold both directions':'Check lift '+b+' before reuse',
        state.cycle?'Each backup is also out in this scenario. Request a third option before scheduling work together.':
        'If lift '+a+' fails, the plan directs passengers to '+b+'. Its availability still needs confirmation.')+
      details('Check the planning records','<p lang="ko">'+esc(pair.name)+'</p><p>Concourse to street · Row '+ids[0]+' directs '+a+' to '+b+'. Row '+ids[1]+' directs '+b+' to '+a+'.</p><p>Equipment '+pair.equipment.map(esc).join(' and ')+'</p>')+
      '<p class="walkText">'+study.rows+' records · '+study.pairs.length+' reciprocal pairs across '+study.stations+' station names. The records describe plans.</p></div>';
  }
  function edit(){
    return board('Practice bulletin','Local calculation')+'<div class="walkBody"><span class="walkMini">Lift 401 · Outage</span>'+
      '<p>To exit, take elevator 402.</p><label for="walkInput">Lift 402 · Edit the second notice</label>'+
      '<textarea rows="2" maxlength="400" id="walkInput" spellcheck="false">'+esc(wording)+'</textarea>'+
      '<button class="walkLink" id="flipWording"></button><div id="walkCheck" role="status" aria-atomic="true"></div></div>';
  }
  function checkEdit(){
    const rows=[['401','To exit, take elevator 402.'],['402',wording]].map(([lift,text],i)=>
      ({id:'S'+(i+1),lift,text,modified:0,start:0,end:30,closed:null,header:''}));
    const data=globalThis.DetourAudit.inspect(rows,10);
    const loop=data.cycles.length>0;
    const selected=data.links.filter(v=>v.from==='402').map(v=>v.to);
    const reason=loop?'The second notice points back to 401. Hold both directions.':
      'The first notice still sends passengers to unavailable lift 402. Keep it on hold. '+
      (selected.length?'Verify the other referenced lifts independently.':'No return direction detected. Check the original wording.');
    $('#walkCheck').innerHTML=result('Rechecked on this device',loop?'401 → 402 → 401':'No loop detected. One conflict remains.',reason);
    $('#flipWording').textContent=wording===warning?'Restore the direction ↺':'Change to a warning →';
  }
  // Match equal-sized lists on the same saved questions. Show every disagreement.
  function comparePairs(){
    const sample=recording.research.depth.follow.cases.filter(q=>q.expected.length);
    const complete=(q,field)=>q.expected.every(id=>q.choices[field].includes(id));
    const groups=[[],[],[],[]];
    for(const q of sample){
      const k=(complete(q,'hybrid')?1:0)+(complete(q,'local')?2:0);
      groups[k].push(q);
    }
    const examples=[...groups[1],...groups[2],...groups[0]].map(q=>{
      const source=recording.research.wide.find(v=>v.split==='follow'&&v.id===q.id);
      const points=q.expected.map(id=>{
        const hybrid=q.choices.hybrid.includes(id),local=q.choices.local.includes(id);
        const label=hybrid?(local?'Both':'Pinecone only'):(local?'Word search only':'Neither');
        return '<li><b>'+label+'</b>'+esc(source.docs.find(doc=>doc.id===id).text)+'</li>';
      }).join('');
      return details(source.station[0].toUpperCase()+source.station.slice(1)+' · '+
        (complete(q,'hybrid')?'Pinecone found both steps':complete(q,'local')?'Word search found both steps':'Each missed a different step'),
        '<p>'+esc(source.query)+'</p><ul class="walkLines">'+points+'</ul>');
    });
    return '<p>Both methods return two lines. Of '+sample.length+' answerable questions, both covered '+groups[3].length+
      ' completely. Pinecone alone covered '+groups[1].length+' more, word search alone '+groups[2].length+
      ', and both fell short on '+groups[0].length+'.</p><p>Open any exception to see the required lines each method found.</p>'+examples.join('');
  }
  function evidence(){
    const snap=snapshots[1],lead=snap.additional_review[0], log=proof.connector;
    const queue=snap.drafts.filter(d=>d.action==='hold' || (picked[3] && d.id===lead.id))
        .sort((a,b)=>a.retrieval.position-b.retrieval.position);
    const lines=queue.map(d=>'<li><b'+(d.id===lead.id?' class="walkLead"':'')+'>'+
      (d.id===lead.id?'Check meaning · rank '+lead.rank:'Hold · '+esc(d.basis))+'</b>'+esc(d.text)+'</li>').join('');
    return board('Maverick · 05:05 draft','Recorded ranks')+'<div class="walkBody">'+
      controls('Initial review list',['Number + place','Add Pinecone ranks'])+
      '<ul class="walkLines">'+lines+'</ul><p class="walkText">'+(picked[3]?
        'The local review rule adds one question about the courtyard lift. The two holds are unchanged.':
        'Two lines match directly. A descriptive reference is still outside this list.')+'</p>'+
      details('What ran on the private Sprite?', '<p>The agent checked '+proof.observations+' historical observations. It queried Pinecone '+log.connected+' times through the Sprites connector, reused '+log.cached+' rankings and skipped '+log.idle+' searches.</p><p>This page replays saved results. The additional review rule uses those ranks locally. No credentials or live queries are needed.</p>')+
      details('Where does Pinecone help?',comparePairs())+
      details('How much reading is left?', '<p>Across five examples the shortlist showed '+proof.methods.revised.lines+' of '+proof.methods.all.lines+' draft lines and found all '+proof.expected+' marked relevant. A simple local rule tied it.</p><p>Across 45 further fictional questions, combining both lists showed '+search.combined.lines+' lines versus '+search.third.lines+' for always opening three. Pinecone alone tied the combined result at the same per-question lengths. Time savings and performance on unfamiliar operators remain unverified.</p>')+'</div>';
  }
  const content=[boston,busan,edit,evidence];
  function updateCard(){
    if(step===2&&section==='closure')return showClosures($('#walkCard'));
    if(step===2&&section==='location')return showPlaces($('#walkCard'));
    $('#walkCard').innerHTML=content[step]();
    if(step===0){story();refreshPractice()}
    if(step===2)checkEdit();
  }
  function render(focus){
    $('#walkAnnouncement').textContent='';
    path.querySelectorAll('button').forEach((btn,i)=>{
      if(i===step)btn.setAttribute('aria-current','step');else btn.removeAttribute('aria-current');
    });
    const report=step===4, deciding=step===3 && section==='decision';
    host.hidden=report||deciding;
    challenge.hidden=!deciding;
    challenge.replaceChildren();
    metrics.hidden=step!==0 && !report;
    outcomes.hidden=!report;
    showResults(report?section:null);
    if(deciding){
      host.replaceChildren();
      outcomes.replaceChildren();
      showDecision(focus);
      return;
    }
    if(report){
      host.replaceChildren();
      if(focus){window.scrollTo(0,0);$('#outTitle').focus({preventScroll:true})}
      return;
    }
    outcomes.replaceChildren();
    const locating=step===2&&section==='location';
    const closing=step===2&&section==='closure';
    const [tag,title,summary,next,more]=closing?
      ['Draft review · Closed lifts','Would this draft send riders to a closed lift?',
       'Compare an outage notice with two proposed directions. See when the desk can explain a conflict and when the editor needs more evidence.',
       'See the search evidence','Back to the location example']:locating?
      ['Draft review · Unnumbered lifts','Which lift would you look for?',
       'The notice identifies the lift by its location. Try changing or removing the landmark to see what an editor needs to check.',
       'See the search evidence','Back to the numbered example']:scenarios[step];
    const {now,before}=placeAudit.summary;
    const {current}=closureAudit.summary;
    const proofLine=closing?'<p class="placeProof">In a controlled test, the desk flagged '+current.caught+' of '+closureAudit.rows.length+
      ' reused lift IDs and '+current.extra+' of '+closureAudit.rows.length+' unrelated IDs.</p>':locating?'<p class="placeProof">The desk pinpointed '+(now.changed+now.omitted)+' of '+2*now.cases+
        ' location edits in a controlled test, up from '+(before.changed+before.omitted)+'.</p>':'';
    host.innerHTML='<div><div class="walkTag">'+tag+'</div><h1 tabindex="-1" id="walkTitle">'+title+'</h1><p class="walkIntro">'+summary+'</p>'+proofLine+
      (step===0?'<ol id="clockTrack" aria-label="What the editor knows in Boston" hidden></ol>'+
        '<button id="openMinute" class="walkPrimary" aria-haspopup="dialog">Try the one-minute review <span aria-hidden="true">→</span></button>'+
        '<button id="walkReview" class="walkPrimary" aria-controls="practiceLines"><b id="walkReviewLabel"></b><span aria-hidden="true">→</span></button>':'')+'</div>'+
      '<section class="walkPaper" id="walkCard" aria-label="Review example"></section>'+
      '<div class="walkFoot">'+(step===3?'<button id="tryDecision" class="walkPrimary">Try an editor’s decision <span aria-hidden="true">→</span></button>':'')+
      (locating?'<button id="tryClosure" class="walkLink">Check a closed lift →</button>':'')+
      (step===2&&!locating&&!closing?'<button id="tryPlaces" class="walkLink">Try a lift without a number →</button>':'')+
      (step===0?'<div class="practiceLinks">':'')+
      '<button id="walkNext" class="'+(step===3||step===0?'walkLink':'walkPrimary')+'">'+next+'<span aria-hidden="true">→</span></button><button id="walkExplore" class="walkLink">'+more+(locating||closing?'':' ↗')+'</button>'+(step===0?'</div>':'')+'</div>';
    updateCard();
    if(focus){window.scrollTo(0,0);$('#walkTitle').focus({preventScroll:true})}
  }
  function deskView(target='reviewTab'){
    $('#brief').hidden=true;
    $('#fullDesk').hidden=$('#deskReturn').hidden=false;
    const button=$('#'+target);
    if(target==='reviewTab'){
      button.click();
      $('#cases').value='maverick';
      $('#cases').dispatchEvent(new Event('change'));
    }else button.click();
    window.scrollTo(0,0);
    // The impact view focuses its heading when the comparison is ready.
    if(target!=='impactTab'&&!document.querySelector('dialog[open]'))button.focus({preventScroll:true});
  }
  function navigate(index, tab='impact', focus=true){
    step=index;
    section=tab;
    // Share only known view names. Typed bulletin text stays in memory.
    const key=['decision','location','closure'].includes(section)?section:steps[step]||section;
    if(location.hash!=='#'+key && (step!==0 || location.hash)){
      try{history.replaceState(null,'','#'+key)}catch{ /* Local file previews can restrict history. */ }
    }
    render(focus);
  }
  const showArrival=$('#arrival')?setupArrival():()=>false;
  function route(){
    const key=location.hash.slice(1);
    if(studyBox.open)studyBox.close();
    shortlist.dismiss();
    minute.dismiss();
    if(showArrival(key))return;
    if(['minute','shift','facts','split','brook','copies'].includes(key)){
      picked[0]=1;
      step=0;
      section='impact';
      render(false);
      minute.open(key);
    }else if(key==='shortlist'){
      picked[0]=1;
      step=0;
      section='impact';
      render(false);
      shortlist.open();
    }else if(key==='timing'){
      // Enter this view directly so an immediate reload cannot capture a
      // transient Boston fragment before the comparison opens.
      picked[0]=3;
      step=0;
      section='impact';
      render(false);
      openClock();
    }else if(key==='decision')navigate(3,key,false);
    else if(key==='location'||key==='closure')navigate(2,key,false);
    else if(sections.includes(key))navigate(4,key,false);
    else navigate(Math.max(0,steps.indexOf(key)),'impact',key==='boston');
  }
  path.onclick=event=>{
    const btn=event.target.closest('button');
    if(btn)navigate(Number(btn.dataset.stage));
  };
  metrics.onclick=event=>{
    const btn=event.target.closest('button');
    if(!btn)return;
    const switching=step===4;
    navigate(4,btn.dataset.outcome,!switching);
    if(switching)$('#walkAnnouncement').textContent=$('#outTitle').textContent;
  };
  outcomes.onclick=event=>{
    if(event.target.closest('#outHeading'))navigate(4,'heading');
    if(event.target.closest('#headingBack'))navigate(4);
    if(event.target.closest('#outCopies'))navigate(4,'copy');
    if(event.target.closest('#copyBack'))navigate(4);
    if(event.target.closest('#outDesk'))deskView('impactTab');
  };
  host.onclick=event=>{
    const btn=event.target.closest('button');
    if(!btn)return;
    if(btn.id==='openMinute')return minute.open();
    if(btn.id==='openShift')return minute.open('shift');
    if(btn.id==='openShortlist')return shortlist.open();
    if(btn.id==='openClock'){
      openClock();
    }else if(btn.id==='walkReview'){
      toggleLines();
    }else if(btn.id==='practiceMark'){
      const snap=snapshots[picked[0]];
      if(reviewed(picked[0]))marks.delete(snap.version);else marks.add(snap.version);
      refreshPractice();
      $('#practiceMark').focus({preventScroll:true});
      $('#practicePanel').scrollIntoView({block:'nearest'});
      $('#walkAnnouncement').textContent=reviewed(picked[0])?reviewNote(picked[0]):'Review mark removed for '+clockLabel(picked[0])+'.';
    }else if(btn.id==='practiceAdvance'&&picked[0]===3){
      navigate(3);
    }else if(btn.dataset.pick!==undefined||btn.id==='practiceAdvance'){
      const advancing=btn.id==='practiceAdvance';
      picked[step]=advancing?picked[0]+1:Number(btn.dataset.pick);
      updateCard();
      const selection=host.querySelector('[data-pick="'+picked[step]+'"]');
      selection.focus({preventScroll:true});
      if(advancing){
        $('#practiceLines').open=true;
        updateReviewLink();
        // Keep the search status visible when there is enough room for both controls.
        const card=$('#walkCard');
        const fits=$('#practicePanel').getBoundingClientRect().bottom-card.getBoundingClientRect().top<=innerHeight-12;
        (fits?card:selection).scrollIntoView({block:'start'});
      }
      const direction=$('#walkCard .walkScene')?.getAttribute('aria-label');
      const decision=($('#walkCard .walkResult')||$('#walkCard .walkText')).innerText;
      const activity=step===0?$('#walkCard .walkBoardTop span').textContent+'. ':'';
      const gap=step===0&&picked[0]>=2?' '+host.querySelector('.walkIntro').textContent:'';
      $('#walkAnnouncement').textContent=activity+(direction?direction+' '+decision:decision)+gap+(step===0?' '+reviewNote(picked[0]):'');
    }else if(btn.id==='flipWording'){
      wording=wording===warning?baseline:warning;
      $('#walkInput').value=wording;checkEdit();
    }else if(btn.id==='tryDecision')navigate(3,'decision');
    else if(btn.id==='tryClosure')navigate(2,'closure');
    else if(btn.id==='walkExplore' && section==='closure')navigate(2,'location');
    else if(btn.id==='tryPlaces')navigate(2,'location');
    else if(btn.id==='walkExplore' && section==='location')navigate(2);
    else if(btn.id==='walkExplore')deskView(scenarios[step][5]);
    else if(btn.id==='walkNext')navigate(step+1);
  };
  challenge.addEventListener('click',event=>{
    if(event.target.closest('#decisionBack'))navigate(3);
    if(event.target.closest('#decisionImpact'))navigate(4);
  });
  host.oninput=event=>{if(event.target.id==='walkInput'){wording=event.target.value;checkEdit()}};
  $('#openDesk').onclick=()=>deskView();
  $('#backBrief').onclick=()=>{
    stop();$('#fullDesk').hidden=$('#deskReturn').hidden=true;
    $('#brief').hidden=false;render(true);
  };
  window.addEventListener('hashchange',route);
  route();
})();
