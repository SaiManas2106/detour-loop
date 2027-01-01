'use strict';
// A separate fictional replay, reachable from the handoff or a direct link.
function queueCounts(r, restored){
  const kept=r.whole-r.affected;
  function bar(label,n,style){
    return '<div class="spBar '+style+'"><span>'+label+'</span><b>'+n+'</b>'+
      '<div aria-hidden="true"><i style="width:'+(100*n/r.whole)+'%"></i></div></div>';
  }
  return '<h4>'+kept+' fewer facts to recheck</h4>'+
    '<p>Across '+r.events+' scripted withdrawals, how many facts return to the editor?</p>'+
    bar('Reopen both parts',r.whole,'')+bar('Reopen affected facts',r.affected,'spTarget')+
    (restored?'<p class="spNote"><b>'+r.stale+' stale saves rejected.</b> Every affected fact needed a fresh decision after its source returned.</p>':
     '<p class="spNote"><b>'+Math.round(100*kept/r.whole)+'% fewer checks</b> than reopening both parts. All '+r.affected+' affected citations still came back for review.</p>')+
    '<p class="mrHint">Local replay with fictional drafts. These counts measure work sent back for review. Staff time was not measured.</p>';
}

function queueExercise(d,restored){
  return '<div class="mrRight"><h3>Editor workload · Local replay</h3>'+
    '<div id="queueCounts" aria-live="polite" aria-atomic="true">'+queueCounts(d.workload[0],restored)+'</div>'+
    '<label class="spChoose">Simulated citation<select id="spScope">'+
    '<option>All three runs</option><option>First result</option><option>Second result</option><option>Third result</option>'+
    '</select></label>'+
    '<details><summary>How was this counted?</summary><p>We replayed the same 20 two-part questions three times. Each run cited a different Pinecone rank, even if it was wrong. We withdrew each distinct cited line once and reopened the saved book. A shared line can affect several facts. The comparison policy sends both parts of each affected question back to the editor.</p></details></div>';
}

function bindQueueExercise(body,d,restored){
  const scope=body.querySelector('#spScope');
  if(scope)scope.addEventListener('change',()=>{
    body.querySelector('#queueCounts').innerHTML=queueCounts(d.workload[scope.selectedIndex],restored);
  });
}

function splitExercise(step) {
  const d=JSON.parse($('#splitAudit').textContent);
  const title=['Can the voucher pay for the express?', 'The express needs a separate ticket.',
    'Only the fare needs another look.', 'The rule is back. Who confirms it?'][step];
  const prompt=[
    'Pinecone found the issuer and a rule for local buses. That leaves the express fare unanswered.',
    'Search each part separately. The issuer stays in view, and the express rule replaces the local bus rule.',
    'Imagine an editor cited both lines. The express rule just disappeared. Keep the issuer and recheck the fare.',
    'Restoring the line does not renew the review. An editor still needs to confirm it before reuse.'
  ][step];
  const shown=step?d.split:d.whole;
  const verdict=['Local buses only','Express rule found','Withdrawn','Restored · Check again'][step];
  function quote(id,tag,style){
    const words=esc(d.text[id]).replace(/local buses|separate ticket|Express buses/g,s=>'<mark>'+s+'</mark>');
    return '<li class="spQuote '+style+'"><div><b>'+tag+'</b><small>'+esc(id)+'</small></div><p>'+words+'</p></li>';
  }
  function chart(field,name){
    const wins=Object.values(d.coverage).map(v=>v[field]);
    return '<div class="spRow"><span>'+name+'</span><b>'+wins.filter(Boolean).length+' / '+d.total+'</b>'+
      '<div aria-hidden="true">'+wins.map(ok=>'<i class="'+(ok?'spOn':'')+'"></i>').join('')+'</div></div>';
  }
  const action=['Split the question','Withdraw express rule','Restore the rule','Return to Boston'][step];
  const html='<div class="mrLeft"><div class="mrTag">Orchard · Fictional draft</div>'+
    '<h2 tabindex="-1" id="minuteTitle">'+title+'</h2><p class="mrIntro">'+prompt+'</p>'+
    '<ol class="spList">'+quote(shown[0],step>1?'Issuer · Still cited':'Voucher issuer','')+
    quote(shown[1],verdict,step===1?'spFound':step===2?'spGone':'spCheck')+'</ol>'+
    '<details><summary>Read the passenger’s question</summary><p>'+esc(d.query)+'</p></details></div>'+
    (step>1?queueExercise(d,step===3):'<div class="mrRight"><h3>Recorded Pinecone search</h3>'+
    '<h4>Both facts in two lines</h4><p>How often did the reading list include both required sources?</p>'+
    '<div class="spChart">'+chart(0,'One search')+chart(1,'One search per fact')+'</div>'+
    '<p class="spNote"><b>Six more questions covered.</b> Two searches instead of one, with the same two reading slots.</p>'+
    '<p class="mrHint">Of '+d.all+' new questions on 10 familiar drafts, '+d.total+' had both facts. The other '+d.missing+
    ' lacked one fact. All five still returned a candidate. Editors check every line.</p>'+
    '<details><summary>What did the Sprite remember?</summary><p>The private Sprite reused all '+d.reused+
    ' saved rankings after a program restart with search disabled. The withdrawal shown here is a local replay with scripted citations.</p></details></div>');
  return {html,action,bind:body=>bindQueueExercise(body,d,step===3)};
}
