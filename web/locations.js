'use strict';
// A read-only view over the same Python comparisons the editor uses.
function markEvidence(text,place){
  if(!place)return esc(text);
  const start=text.indexOf(place);
  if(start<0)throw Error('Missing source evidence');
  return esc(text.slice(0,start))+'<mark>'+esc(place)+'</mark>'+esc(text.slice(start+place.length));
}

function createLocationGuide(data){
  const {before,now}=data.summary;
  const total=now.cases*2;
  const options=data.examples.map((row,i)=>
    '<option value="'+i+'">'+esc(data.languages[row.lang]+' · '+row.setting)+'</option>').join('');
  const choices={move:'Change it',omit:'Remove it',keep:'Keep it'};
  const advice={
    different:['Location changed','Check the two highlighted places. The draft could send a passenger to a different lift.'],
    missing:['Location missing','Restore the location before forwarding the draft for review. The lift has no printed number.'],
    same:['Location preserved','No location edit to correct. An editor still needs to confirm which lift is available.']
  };
  return function mount(card){
    let choice='move';
    card.innerHTML='<div class="walkBoard"><label for="placeExample">Fictional notice</label>'+
      '<select id="placeExample">'+options+'</select><p id="placeOriginal"></p></div>'+
      '<div class="walkBody"><div class="placeButtons" role="group" aria-label="Edit the lift location">'+
      Object.entries(choices).map(([k,v])=>'<button data-place="'+k+'">'+v+'</button>').join('')+
      '</div><div id="placeReview" role="status" aria-atomic="true"></div>'+
      '<details><summary>How the earlier reader compared</summary>'+
      '<p>Across '+now.cases+' fictional notices in '+Object.keys(data.languages).length+' languages, we changed each location once and removed it once.</p>'+
      '<p>Earlier, the desk identified the specific problem in <b>'+(before.changed+before.omitted)+' of '+total+
      '</b> edits. Now it identifies <b>'+(now.changed+now.omitted)+' of '+total+'</b>. Both versions flagged '+
      now.false_change+' false changes on '+now.same+' unchanged drafts.</p>'+
      '<p>All '+(3*now.cases)+' drafts still need human review. This measures how often the desk explains an edit. We have no measure of time saved or accuracy on new networks here.</p></details></div>';
    const sel=card.querySelector('#placeExample'), original=card.querySelector('#placeOriginal');
    function draw(){
      const row=data.examples[Number(sel.value)], draft=row.drafts[choice];
      const [title,action]=advice[draft.kind];
      original.lang=row.lang;
      original.innerHTML=markEvidence(row.text,row.locations[0]);
      card.querySelectorAll('[data-place]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.place===choice)));
      card.querySelector('#placeReview').innerHTML='<div id="placeDraft"><span>Draft for review</span><p lang="'+
        esc(row.lang)+'">'+markEvidence(draft.text,draft.places[0])+'</p></div>'+
        '<div class="walkResult"><span class="walkFlag">Editor check required</span>'+
        '<strong>'+esc(title)+'</strong><p>'+esc(action)+'</p></div>';
    }
    sel.onchange=draw;
    card.querySelectorAll('[data-place]').forEach(btn=>btn.onclick=()=>{choice=btn.dataset.place;draw()});
    draw();
  };
}

function createClosureGuide(data){
  const lang={de:'German',it:'Italian'};
  const {before,current}=data.summary;
  const options=data.rows.map((r,i)=>'<option value="'+i+'">'+
      esc(lang[r.lang]+' · '+r.label+' · '+r.unit)+'</option>').join('');
  return function mount(card){
    let choice=0;
    card.innerHTML='<div class="walkBoard"><label for="placeExample">Fictional outage</label>'+
      '<select id="placeExample">'+options+'</select><p id="placeOriginal"></p></div>'+
      '<div class="walkBody"><div class="placeButtons" role="group" aria-label="Choose a draft">'+
      '<button data-closure="0">Reuse the ID</button><button data-closure="1">Try another ID</button></div>'+
      '<div id="placeReview" role="status" aria-atomic="true"></div>'+
      '<details><summary>What the comparison measures</summary>'+
      '<p>We wrote four German and Italian outage patterns and tried six lift IDs in each. For every notice we checked one English draft with the closed ID and one with a different ID.</p>'+
      '<p>The earlier reader explained <b>'+before.caught+' of '+data.rows.length+'</b> conflicts. This reader explained <b>'+
      current.caught+' of '+data.rows.length+'</b>. Both held all '+current.drafts+' drafts for review.</p>'+
      '<p>These are controlled examples. A missing warning cannot establish that a lift works or that a route is accessible.</p></details></div>';
    const sel=card.querySelector('#placeExample'), original=card.querySelector('#placeOriginal');
    function draw(){
      const row=data.rows[Number(sel.value)], draft=row.edits[choice];
      const id=esc(row.unit), conflict=draft.blocked.includes(row.unit);
      original.lang=row.lang;
      original.innerHTML=markEvidence(row.text,row.unit);
      card.querySelectorAll('[data-closure]').forEach(btn=>btn.setAttribute('aria-pressed',String(Number(btn.dataset.closure)===choice)));
      card.querySelector('#placeReview').innerHTML='<div id="placeDraft"><span>Draft for review</span><p lang="en">'+
        markEvidence(draft.text,draft.proposed)+'</p></div><div class="walkResult">'+
        '<span class="walkFlag">Editor check required</span>'+
        (conflict?'<strong>This draft names the closed lift</strong><p>The notice says lift '+id+
          ' is out of service. Remove that instruction and confirm a replacement before sharing.</p>':
          '<strong>Replacement unverified</strong><p>The notice rules out lift '+id+
          '. It does not confirm lift '+esc(draft.proposed)+'. Check the operator’s directions before sharing.</p>')+'</div>';
    }
    sel.onchange=draw;
    card.querySelectorAll('[data-closure]').forEach(btn=>btn.onclick=()=>{choice=Number(btn.dataset.closure);draw()});
    draw();
  };
}
