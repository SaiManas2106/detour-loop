'use strict';
// A separate view over the same snapshots. No new classifier or editor state.
function createShortlistGuide(recording,audit,fragment){
  const dialog=$('#shortStudy'), station=$('#shortStation');
  const impact=recording.research.impact;
  const methods=[...$('#shortMethods').querySelectorAll('button')];
  const explain={
    number:'Search each draft for either affected lift number.',
    keyword:'Search for “lift” or “elevator”, including plurals, even if the number is unrelated.',
    place:'Search for the affected numbers and known place names. Shared names need a check.',
    revised:'Keep the number and place matches. Use recorded ranks to suggest two more lines for review.'
  };
  let method='number';
  for(const c of impact.cases)station.add(new Option(c.name,c.station));

  function highlight(text,term){
    const i=text.toLowerCase().indexOf(term);
    if(i<0)return esc(text);
    return esc(text.slice(0,i))+'<mark>'+esc(text.slice(i,i+term.length))+'</mark>'+esc(text.slice(i+term.length));
  }
  function card(label,content){
    return '<div><span>'+esc(label)+'</span><p>'+content+'</p></div>';
  }
  function example(snap,places,shown,clear){
    const draft=id=>snap.drafts.find(d=>d.id===id);
    const lead=snap.additional_review[0];
    const place=Object.keys(places).find(id=>clear.has(id));
    const shared=Object.keys(places).find(id=>places[id].lifts.length>1);
    const extra=snap.drafts.find(d=>shown.has(d.id)&&!clear.has(d.id)&&!impact.ambiguous.includes(d.id));
    if(method==='revised'&&lead){
      const d=draft(lead.id);
      return ['Check the wording before acting','question',
        card('Additional line · '+d.id,esc(d.text))+
        card('Pinecone · Rank '+d.retrieval.position,'Both higher-ranked lines already matched. The next line describes a lift without its number.'),
        'A local rule asks which lift this means. The extra question changes no hold.'];
    }
    if(place){
      const d=draft(place), {term,lifts}=places[place];
      const n=snap.notices.find(r=>r.lift===lifts[0]);
      const seen=shown.has(place);
      const note=!seen?(method==='number'?'The draft gives a place instead of a number. Try Numbers + places.':
        'This direction contains neither “lift” nor “elevator”. Try Numbers + places.'):
        method==='keyword'?'The equipment word brings this line into view. A person still needs to connect the place to the alert.':
        'The local place list connects the draft to lift '+n.lift+'. The hold comes from the notice.';
      return [seen?'Found the place reference':'Missed a clear reference',seen?'found':'miss',
        card('Draft line · '+d.id,highlight(d.text,term))+card('Alert '+n.id+' · Lift '+n.lift,highlight(n.header,term)),note];
    }
    if(shared){
      const d=draft(shared);
      return [shown.has(shared)?'One name, two possible lifts':'A shared name needs a check','question',
        card('Draft line · '+d.id,highlight(d.text,places[shared].term))+
        card('Local place list','“Garage lift” could refer to '+esc(places[shared].lifts.join(' or '))+'.'),
        'The editor must resolve the name. This ambiguous line is outside the nine clear references.'];
    }
    // A counterexample at Wonderland. Both affected numbers are printed.
    const entries=snap.drafts.filter(d=>clear.has(d.id));
    return ['Here, the numbers are enough','found',
      entries.map(d=>card('Draft line · '+d.id,highlight(d.text,d.matched[0]))).join(''),
      extra?'The keyword search also includes a different lift. Check line '+extra.id+' in the list below.':
        'Both lines print the affected numbers. Place names and ranking add no further matches here.'];
  }

  function update(){
    const c=impact.cases.find(v=>v.station===station.value);
    const snap=recording.observations[c.station][1];
    const meta=audit.stations[c.station];
    const ids=new Set(method==='keyword'?meta.keywords:c.methods[method]);
    const clear=new Set(c.expected.filter(id=>!impact.ambiguous.includes(id)));
    const totals=audit.totals[method];
    for(const b of methods)b.setAttribute('aria-pressed',String(b.dataset.method===method));
    const stat=(value,name)=>'<div><strong>'+esc(String(value))+'</strong>'+esc(name)+'</div>';
    $('#shortStats').innerHTML='<p>'+esc(explain[method])+'</p><div>'+
      stat(totals.opened+' / '+audit.lines,'lines opened')+stat(totals.found+' / '+audit.clear,'clear matches')+
      stat(totals.other,'other lines')+'</div><small>Across all five fictional drafts · First reading list</small>';
    const when=new Date(snap.at*1000).toLocaleString('en-US',{timeZone:'America/New_York',month:'short',day:'numeric',
      year:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
    $('#shortMoment').textContent=when+' · Boston time';
    const [title,style,comparison,why]=example(snap,meta.places,ids,clear);
    const box=$('#shortExample');
    box.className=style;
    box.innerHTML='<h3>'+esc(title)+'</h3><div>'+comparison+'</div><p>'+esc(why)+'</p>';
    $('#shortReadout').textContent=totals.opened+' lines opened. '+totals.found+' clear matches. '+totals.other+
      ' other lines. '+c.name+'. '+title+'. '+why;
    const list=$('#shortLines');
    list.querySelector('summary').textContent=c.name+' · '+ids.size+' of '+snap.drafts.length+' lines selected';
    list.querySelector('ol').innerHTML=snap.drafts.map(d=>{
      const selected=ids.has(d.id), relevant=clear.has(d.id);
      const status=selected?(relevant?'Found':'Extra'):(relevant?'Missed':'Outside');
      return '<li data-line="'+esc(d.id)+'" data-status="'+status+'"><b>'+esc(d.id)+' · '+status+'</b>'+
        '<span>'+esc(d.text)+'</span></li>';
    }).join('');
  }
  function close(){
    dialog.close();
    if(location.hash==='#shortlist')fragment('boston');
    $('#openShortlist')?.focus();
  }
  for(const b of methods)b.onclick=()=>{method=b.dataset.method;update();};
  station.onchange=update;
  $('#shortClose').onclick=close;
  dialog.oncancel=e=>{e.preventDefault();close();};
  return {
    open(){
      station.value='maverick';
      method='number';
      $('#shortLines').open=$('#shortRules').open=false;
      update();
      dialog.showModal();
      dialog.scrollTop=0;
      if(location.hash!=='#shortlist')fragment('shortlist');
    },
    dismiss(){if(dialog.open)dialog.close();}
  };
}
