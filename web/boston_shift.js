'use strict';
// A separate recorded exercise. The historical holds and the reader's practice choices never change.
function createBostonShift(data, conflict){
  const dialog=$('#minuteReview'), body=$('#minuteBody'), announce=$('#minuteResponse');
  const {questions,texts,uses,trials,totals}=data;
  const methods={local:'Local BM25',text:'Pinecone full text',meaning:'Pinecone meaning',
    hybrid:'Pinecone hybrid',ties:'Hybrid with ties'};
  const names={m01:'Entrance',m02:'Blue Line',m03:'Busway exit',m04:'Platform edge',m05:'Courtyard lift',m06:'Fare desk'};
  const alert=conflict.notices.find(n=>n.lift==='966');
  let step=-1, line, restored, key, method, fact;
  const examples=['N59','N01','N04','N26','N49'];
  const station=name=>name[0].toUpperCase()+name.slice(1);
  const option=(id,name,selected)=>'<option value="'+esc(id)+'"'+(id===selected?' selected':'')+'>'+esc(name)+'</option>';
  const left=(tag,title,copy)=>'<div class="mrLeft"><div class="mrTag">'+tag+
    '</div><h2 tabindex="-1" id="minuteTitle">'+title+'</h2>'+copy+'</div>';
  const right=content=>'<section class="mrRight" aria-labelledby="bsHeading">'+content+'</section>';
  const heading=s=>'<h3 id="bsHeading">'+s+'</h3>';
  const quote=id=>'<span class="bsId">'+esc(id)+'</span> '+esc(texts[id]);
  const card=(id,tag,kind)=>'<li class="bsLine '+kind+'" data-source="'+esc(id)+'"><b>'+tag+'</b>'+quote(id)+'</li>';
  function lookup(){
    const q=questions.N49, meaning=step===1;
    const results=q.order[meaning?'meaning':'text'];
    const entries=results.map(id=>card(id,id==='m01'?'Entrance · Hold':'Fare help',id==='m01'?'bsWarn':'bsHit')).join('');
    return left('Maverick · 05:05 · New question',meaning?'Found it. Can we use it?':'One question needs two lines.',
      '<blockquote>'+esc(q.question)+'</blockquote>'+
      '<p class="bsNote">N49 · Fictional question and draft<br>Recorded Pinecone search on a private Fly.io Sprite</p>')+
      right(heading('Pinecone · '+(meaning?'Meaning':'Full text')+' · '+results.length+' of 2 facts')+
      '<ol class="bsLines">'+entries+(meaning?'':'<li class="bsMissing"><b>Entrance missing</b>No second text match</li>')+'</ol>'+
      (meaning?'<div class="mrDecision"><b>Alert '+esc(alert.id)+' · Lift 966 is out</b><p>'+esc(alert.header)+
        '</p></div><p class="mrHint">The local place rule holds the entrance line. Local BM25 also found both facts. Neither ranking can clear a hold.</p>':
        '<p class="bsExplanation">The draft says <b>step-free</b>. The question says <b>without climbing steps</b>. Try the meaning ranking from the same search.</p>'));
  }
  function affected(){
    const trial=trials[line], open=restored?trial.after_restore:trial.reopened;
    const rows=Object.entries(uses).map(([id,use])=>{
      const review=open.includes(id);
      return '<li data-copy="'+id+'" class="'+(review?'bsAffected':'')+'"><div><b>'+esc(use.name)+'</b><small>'+
        use.lines.map(code=>code===line?'<strong>'+code+'</strong>':code).join(' · ')+'</small></div><span>'+
        (review?'Review again':'No change')+'</span></li>';
    }).join('');
    return heading((restored?'After restoration':'After withdrawal')+' · '+open.length+' of 4 pending')+
      '<ul class="bsItems">'+rows+'</ul><p class="mrHint">'+trial.stale+' outdated '+(trial.stale===1?'save blocked':'saves blocked')+
      '. '+(restored?'Restoring text never restores approval.':'Only copies citing this line reopen.')+
      ' Other holds stay in place.</p>';
  }
  function trialPage(){
    return left('What if the editor withdraws a line?','Which copies need review?',
      '<p class="mrIntro">The Sprite remembered four uses of this draft. After a program restart it reused '+
      data.reused+' results with no new searches.</p>'+
      '<label class="bsLabel" for="bsLine">Withdraw one source line</label><select id="bsLine">'+
      Object.entries(names).map(([id,name])=>option(id,id+' · '+name,line)).join('')+'</select>'+
      '<p id="bsSource">'+esc(texts[line])+'</p><button id="bsRestore" class="bsTrace">'+
      (restored?'Replay withdrawal':'Restore the same text')+'</button>')+right(affected());
  }
  function score(){
    const q=questions[key], needs=q.expected, shown=q.order[method];
    const missed=needs.filter(id=>!shown.includes(id)), total=totals[method];
    const match=!needs.length?'Unsupported · No answer in draft':missed.length?'Incomplete · '+missed.length+' missing':'All required lines shown';
    return '<p id="bsQuestion">'+esc(q.question)+'</p><p id="bsMatch">'+match+'</p>'+
      '<ol class="bsLines">'+shown.map(id=>card(id,needs.includes(id)?'Required':'Other suggestion',
        needs.includes(id)?'bsHit':'bsOther')).join('')+'</ol>'+
      (missed.length?'<div class="bsMissed"><b>Missing from results</b>'+missed.map(id=>'<p>'+quote(id)+'</p>').join('')+'</div>':'')+
      (!needs.length?'<div class="bsMissed">The requested fact is absent. Ask the operator before answering.</div>':'')+
      '<p class="mrHint">'+methods[method]+' · '+total.complete+'/40 complete ('+total.one+' single, '+total.pair+
      ' paired). '+total.found+'/60 required lines found among '+total.shown+' suggestions, including '+total.absent_lines+
      ' suggestions on unsupported questions.</p>';
  }
  function inspect(){
    return left('Forward test · 10 familiar drafts','15 more complete results.',
      '<p class="mrIntro">Questions with every required line in the first two results</p>'+
      '<div class="bsBars">'+['local','meaning'].map(m=>'<div><span>'+methods[m]+'</span><b>'+totals[m].complete+
        ' / 40</b><i style="width:'+(totals[m].complete*2.5)+'%"></i></div>').join('')+'</div>'+
      '<p class="bsNote">Meaning gained 15 and lost none against BM25. It still suggested lines on all 20 unsupported questions.</p>'+
      '<p class="bsNote">60 new AI-assisted questions. The score measures evidence coverage. An editor still checks the answer.</p>'+
      '<button class="bsTrace" id="bsFacts">Can we answer a rider? <span aria-hidden="true">→</span></button>'+
      '<a class="bsProof" target="_blank" rel="noopener noreferrer" href="https://github.com/SaiManas2106/detour-loop/blob/main/docs/boston-shift.md">Check the data and scoring ↗</a>')+
      right(heading('Inspect any of the 60 questions')+
        '<div class="bsPick"><label>Question<select id="bsQuery">'+Object.entries(questions).map(([id,q])=>
          option(id,id+' · '+station(q.station),key)).join('')+'</select></label>'+
        '<label>Method<select id="bsMethod">'+Object.entries(methods).map(([id,name])=>option(id,name,method)).join('')+'</select></label></div>'+
        '<div class="bsShortcuts" role="group" aria-label="Pinecone meaning examples">'+
        [['N36','Gain'],['N01','Miss 1'],['N04','Miss 2'],['N59','Unsupported']].map(([id,label])=>
          '<button data-example="'+id+'">'+label+'</button>').join('')+'</div><div id="bsResult">'+score()+'</div>');
  }
  function evidence(){
    const r=data.checks[fact], q=questions[fact];
    function hold(id){
      if(q.station!=='maverick')return '';
      const line=conflict.drafts.find(d=>d.id===id);
      if(line.action!=='hold')return '';
      const n=conflict.notices.find(item=>line.matched.includes(item.lift));
      return '<strong class="bsOnHold">On hold · Alert '+esc(n.id)+'</strong>';
    }
    let message='No automated check applies. Verify every part of the question yourself.';
    if(r.missing.length)message='Ask the operator. The draft has no matching detail for '+r.missing.join(', ')+'.';
    else if(r.outside.length)message='Check more lines for '+r.outside.join(', ')+'.';
    else if(r.checked.length)message='Check the wording for '+r.checked.join(', ')+'. A matching term can mislead.';
    return left('Fictional draft · '+esc(station(q.station)),'Can we answer this?',
      '<label class="bsQuestionPick">Practice question<select id="bsFactId">'+Object.entries(questions).map(([id,row])=>
        option(id,id+' · '+station(row.station),fact)).join('')+'</select></label>'+
      '<blockquote>'+esc(q.question)+'</blockquote>'+
      '<p class="bsNote">Pinecone · Top two semantic results</p><ol class="bsPair">'+r.shown.map(id=>'<li>'+hold(id)+quote(id)+'</li>').join('')+'</ol>')+
      right(heading('Local check · Before scoring')+
      '<div id="bsWarning" class="'+(r.missing.length?'mrDecision':'mrLead')+'">'+esc(message)+'</div>'+
      (r.more.length?'<details class="bsMore"><summary>Inspect '+r.more.length+' extra '+(r.more.length===1?'line':'lines')+
        '</summary>'+r.more.map(id=>'<p>'+quote(id)+'</p>').join('')+'</details>':'')+
      '<p class="bsPrompt">Do these lines cover every requested fact?</p>'+
      '<div id="bsDecision" role="group" aria-label="Your decision">'+
      [['pair','Yes, the facts are here'],['more','Look elsewhere in the draft'],['ask','Ask the operator for a missing fact']].map(([value,label])=>
        '<button aria-pressed="false" data-verdict="'+value+'">'+label+'</button>').join('')+'</div>'+
      '<div id="bsAnswer" tabindex="-1"></div>'+
      '<a class="bsProof" target="_blank" rel="noopener noreferrer" href="https://github.com/SaiManas2106/detour-loop/blob/main/docs/evidence-check.md">Check the rules and external test ↗</a>');
  }
  function decide(button){
    // The local check was recorded without answers. Consult the key only on this separate action.
    const expected=questions[fact].expected, r=data.checks[fact];
    const missing=expected.filter(k=>!r.shown.includes(k));
    const decision=!expected.length?'ask':missing.length?'more':'pair';
    const detail={ask:'The draft lacks a required fact. Ask the operator.',
      more:'Read the missing evidence below.',
      pair:'The pair contains the required wording. Check any holds before reuse.'}[decision];
    const note=(decision==='ask'&&!r.missing.length)?' The automated check missed this gap.':
      fact==='N49'?' The Lewis Courtyard line remains on hold.':'';
    body.querySelectorAll('[data-verdict]').forEach(n=>n.setAttribute('aria-pressed',String(n===button)));
    const answer=$('#bsAnswer');
    answer.innerHTML='<b>'+(button.dataset.verdict===decision?'Matches the practice key':'The practice key differs')+
      '</b><p>'+detail+note+'</p>'+missing.map(id=>'<p>'+quote(id)+'</p>').join('');
    answer.focus({preventScroll:true});
    answer.scrollIntoView({block:'nearest'});
  }
  function change(e){
    if(e.target.id==='bsFactId'){
      fact=e.target.value;
      render();
      $('#bsFactId').focus({preventScroll:true});
    }else if(e.target.id==='bsLine'){
      line=e.target.value;
      restored=false;
      $('#bsSource').textContent=texts[line];
      $('#bsRestore').textContent='Restore the same text';
      updateQueue();
    }else if(e.target.id==='bsQuery'||e.target.id==='bsMethod'){
      key=$('#bsQuery').value;
      method=$('#bsMethod').value;
      updateResult();
    }
  }
  function updateQueue(){
    body.querySelector('.mrRight').innerHTML=affected();
    announce.textContent=$('#bsHeading').textContent+'. '+[...body.querySelectorAll('.bsAffected b')].map(b=>b.textContent).join(', ');
  }
  function updateResult(){
    $('#bsResult').innerHTML=score();
    announce.textContent=key+'. '+methods[method]+'. '+$('#bsQuestion').textContent+' '+$('#bsMatch').textContent;
  }
  function click(e){
    if(e.target.closest('#bsFacts')){step=4;fact='N59';return render()}
    const verdict=e.target.closest('[data-verdict]');
    if(verdict)return decide(verdict);
    if(e.target.closest('#bsRestore')){
      restored=!restored;
      $('#bsRestore').textContent=restored?'Replay withdrawal':'Restore the same text';
      updateQueue();
    }
    const example=e.target.closest('[data-example]');
    if(example){
      key=$('#bsQuery').value=example.dataset.example;
      method=$('#bsMethod').value='meaning';
      updateResult();
    }
  }
  function render(){
    dialog.dataset.frame='shift';
    dialog.querySelector('.mrHead strong').hidden=step>=3;
    if(step===4){
      dialog.querySelector('.mrBottom small').textContent='Recorded search · Practice only · Nothing sent';
      $('#minuteProgress').textContent='Evidence check · '+fact;
      $('#minuteTrack').style.setProperty('--progress','100%');
      $('#minuteBack').disabled=false;
      $('#minuteRestart').hidden=true;
      $('#minuteNext span').textContent=fact===examples.at(-1)?'Return to Boston':'Next example';
      body.innerHTML=evidence();
      announce.textContent='';
      body.scrollTop=0;
      if(dialog.open)$('#minuteTitle').focus({preventScroll:true});
      return;
    }
    dialog.querySelector('.mrBottom small').textContent=step===3?'Recorded results · Fictional drafts':
      'Recorded run · Fictional copy · Practice only';
    $('#minuteProgress').textContent=(step+1)+' / 4 · '+['Full text','Meaning','Copies','Evidence'][step];
    $('#minuteTrack').style.setProperty('--progress',((step+1)*25)+'%');
    $('#minuteBack').disabled=false;
    $('#minuteRestart').hidden=true;
    $('#minuteNext span').textContent=['Compare meaning','Withdraw entrance line','See 60 results','Return to Boston'][step];
    body.innerHTML=[lookup,lookup,trialPage,inspect][step]();
    announce.textContent='';
    body.scrollTop=0;
    if(dialog.open)$('#minuteTitle').focus({preventScroll:true});
  }
  function advance(delta,leave){
    if(step===4&&delta>0){
      if(fact===examples.at(-1))return leave();
      fact=examples[examples.indexOf(fact)+1];
      return render();
    }
    if(step+delta<0||step+delta>3)return leave();
    if(step===1&&delta>0){line='m01';restored=false}
    step+=delta;
    render();
  }
  function start(facts=false,brook=false){
    key=brook?'N48':'N36';method='meaning';line='m01';restored=false;
    fact=examples[0];step=facts?4:brook?3:0;render();
  }
  return {start,render,advance,click,change,reset(){step=-1},get active(){return step>=0}};
}
