'use strict';
// A read-only view over the same Python comparisons the editor uses.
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
  function marked(text,place){
    if(!place)return esc(text);
    const start=text.indexOf(place);
    if(start<0)throw Error('Missing location evidence');
    return esc(text.slice(0,start))+'<mark>'+esc(place)+'</mark>'+esc(text.slice(start+place.length));
  }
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
      original.innerHTML=marked(row.text,row.locations[0]);
      card.querySelectorAll('[data-place]').forEach(btn=>btn.setAttribute('aria-pressed',String(btn.dataset.place===choice)));
      card.querySelector('#placeReview').innerHTML='<div id="placeDraft"><span>Draft for review</span><p lang="'+
        esc(row.lang)+'">'+marked(draft.text,draft.places[0])+'</p></div>'+
        '<div class="walkResult"><span class="walkFlag">Editor check required</span>'+
        '<strong>'+esc(title)+'</strong><p>'+esc(action)+'</p></div>';
    }
    sel.onchange=draw;
    card.querySelectorAll('[data-place]').forEach(btn=>btn.onclick=()=>{choice=btn.dataset.place;draw()});
    draw();
  };
}
