'use strict';
// A separate fictional replay, reachable from the handoff or a direct link.
function splitExercise(step) {
  const d=JSON.parse($('#splitAudit').textContent);
  const title=['Can the voucher pay for the express?', 'The express needs a separate ticket.',
    'Only the fare needs another look.', 'The rule is back. Is it current?'][step];
  const prompt=[
    'Pinecone found the issuer and a rule for local buses. That leaves the express fare unanswered.',
    'Search each part separately. The issuer stays in view, and the express rule replaces the local bus rule.',
    'Imagine an editor cited both lines. The express rule just disappeared. Keep the issuer and ask the operator about the fare.',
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
    '<div class="mrRight"><h3>Recorded Pinecone search</h3>'+
    '<h4>Both facts in two lines</h4><p>How often did the reading list include both required sources?</p>'+
    '<div class="spChart">'+chart(0,'One search')+chart(1,'One search per fact')+'</div>'+
    '<p class="spNote"><b>Six more questions covered.</b> Two searches instead of one, with the same two reading slots.</p>'+
    '<p class="mrHint">Of '+d.all+' new questions on 10 familiar drafts, '+d.total+' had both facts. The other '+d.missing+
    ' lacked one fact. All five still returned a candidate. Editors check every line.</p>'+
    '<details><summary>What did the Sprite remember?</summary><p>The private Sprite reused all '+d.reused+
    ' saved rankings after a program restart with search disabled. The withdrawal shown here is a local replay with scripted citations.</p></details></div>';
  return {html,action};
}
