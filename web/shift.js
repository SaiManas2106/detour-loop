'use strict';
(()=>{
 const modal=$('#shiftDialog'), pick=$('#shiftSelect'), content=$('#shiftContent');
 const panel=$('#shiftResponse'), work=$('#shiftWork'), decide=$('#shiftDecide');
 let study, answers;
 const policy=$('#shiftPolicy'), field=$('#shiftField');
 const norway=$('#shiftNorway'), mix=$('#shiftMix');
 function compareQueues(){
   const {before,current,lost}=study.norway[mix.value];
   const row=(title,value)=>`<tr><th scope="row">${title}</th><td>${value(before)}</td><td>${value(current)}</td></tr>`;
   const {positive,controls,caught,useful_prompts,extra}=current;
   $('#shiftQueue').innerHTML=`<table>
     <caption>${positive+controls} publishers · ${positive} instructions · ${controls} descriptions</caption>
     <thead><tr><th scope="col">Editor queue</th><th scope="col">Prior</th><th scope="col">Now</th></tr></thead>
     <tbody>${row('Useful holds',c=>c.holds)}
     ${row('Useful prompts',c=>c.useful_prompts)}
     ${row('Unnecessary prompts',c=>c.false_prompts)}
     ${row('Instructions missed',c=>c.missed)}</tbody>
     <tfoot>${row('Total checks',c=>c.caught+c.extra)}</tfoot>
   </table>
   <p><b>${caught} of ${positive} instructions reached the editor.</b> ${useful_prompts} still relied on optional prompts. The filter dropped ${before.extra-extra} unnecessary check and lost ${lost} earlier hits.</p>`;
 }
 mix.onchange=compareQueues;
 function compareWork(){
   const {methods,additional}=study.field;
   const {seen,referred,caught,missed,extra}=methods[policy.value];
   const total=caught+missed;
   const descriptions=seen-total;
   const words={
     current:`The new check brings ${caught-methods.before.caught} more instructions to the editor. Look for an access need, an action and a time limit or obligation.`,
     combined:`The ${additional.referred} optional checks uncover ${additional.caught} more instructions. The other ${additional.extra} describe facilities. Both remaining misses are Norwegian.`,
     keywords:'A passenger term can describe a facility. It can also be absent when someone needs to arrange help.',
     before:'Without the Scandinavian check, these instructions would rely on the editor reading the full source.',
     all:'Checking every passage includes a Norwegian form heading and ferry arrangements missed by both automated checks.'
   };
   $('#shiftSample').textContent=`${seen} publishers · ${total} instructions and ${descriptions} descriptions. See how many extra checks each policy asks of an editor.`;
   const segments=(cls,n)=>`<i class="${cls}"></i>`.repeat(n);
   $('#shiftLoad').innerHTML=`<div class="shiftTotal"><strong>${referred} of ${seen}</strong> passages referred</div>
     <div class="shiftBar" aria-hidden="true">${segments('found',caught)+segments('missed',missed)+segments('extra',extra)+segments('quiet',descriptions-extra)}</div>
     <div class="shiftKeys">
       <span><i class="found"></i>${caught} found</span><span><i class="missed"></i>${missed} missed</span>
       <span><i class="extra"></i>${extra} unnecessary</span><span><i class="quiet"></i>${descriptions-extra} correctly skipped</span>
     </div><p>${words[policy.value]}</p>`;
 }
 policy.onchange=compareWork;
 for(const section of [field,norway])section.ontoggle=()=>{
   if(section.open&&modal.open)section.scrollIntoView({block:'nearest'});
 };
 function next(){
   pick.selectedIndex=(pick.selectedIndex+1)%study.cases.length;
   render();
   pick.focus();
 }
 function verdict(row){
   switch(row.action){
     case 'stop':return ['Hold the draft','It directs passengers to lift '+row.blocked.join(', ')+', which the source reports out of service. Remove that instruction and confirm the alternative.'];
     case 'verify':return ['Ask the operator','Lift '+row.restricted.join(', ')+' appears as a replacement with restricted use. Verify passenger authorization, served floors and dates before naming it.'];
     case 'restore':return ['Restore the missing step',row.omitted.length?
       'The draft keeps lift '+row.omitted.join(', ')+' and drops who the instruction is for. Preserve that qualification before reuse.':
       'The draft removes the request for help boarding. Restore the instruction to ask the crew.'];
     case 'match':return ['Wording matches','The draft preserves the original instruction. Continue the regular source and status checks.'];
     default:return ['Check the source','Review the instructions with the operator before reusing them.'];
   }
 }
 function render(){
   const i=pick.selectedIndex, row=study.cases[i];
   $('#shiftIndex').textContent='Draft '+(i+1)+' of '+study.cases.length;
   const card=(title,s,description,ids)=>`<section><div class="shiftLabel">${title} <span>${ids.length?'Lift '+ids.map(esc).join(', '):'No passenger ID'}</span></div>
     <p lang="${esc(row.lang)}">${esc(s)}</p>${description?'<small>'+esc(description)+'</small>':''}</section>`;
   $('#shiftPair').innerHTML=card('Source',row.source,row.meaning,row.sourceIds)+card('Draft',row.draft,row.translation,row.draftIds);
   const seen=answers.has(i);
   decide.hidden=seen;
   panel.replaceChildren();
   if(seen){
     const [title,why]=verdict(row);
     const agree=answers.get(i)===row.needsReview;
     const number=row.mismatched?'ID lists differ':'ID lists match';
     const correct=study.cases.findIndex(c=>c.action==='match'&&c.source===row.source);
     panel.innerHTML=`<div class="shiftVerdict ${row.action==='match'?'shiftClear':''}">
       <small>${agree?'You agree with the reference':'Your choice differs from the reference'} · ${number}</small>
       <strong>${esc(title)}</strong><p>${esc(why)}</p></div>
       <div class="shiftNext">${correct>=0&&correct!==i?'<button class="link" id="shiftFix">See corrected wording</button>':''}
       <button class="plain" id="shiftNext">${i+1===study.cases.length?'First draft':'Next draft'} →</button></div>`;
     $('#shiftNext').onclick=next;
     if($('#shiftFix'))$('#shiftFix').onclick=()=>{pick.selectedIndex=correct;render();pick.focus()};
   }
   work.innerHTML=`<b>What changes in the review queue?</b>
    <div><span>Comparing lift IDs</span><strong>${study.numbers.caught} of ${study.changed} issues</strong></div>
    <div><span>Checking the wording too</span><strong>${study.context.caught} of ${study.changed} issues</strong></div>
    <small>Across five scripted drafts, the wording check sends ${study.context.caught-study.numbers.caught} more issues to the editor. ${study.context.unnecessary} extra holds on the unchanged copy.</small>`;
   modal.scrollTop=0;
 }
 function answer(hold){
   answers.set(pick.selectedIndex,hold);
   render();
   $('#shiftNext').focus();
 }
 $('#shiftHold').onclick=()=>answer(true);
 $('#shiftPass').onclick=()=>answer(false);
 pick.onchange=render;
 $('#tryShift').onclick=async()=>{
   stop();
   if($('#guide').open)$('#guide').close();
   content.hidden=true;
   $('#shiftError').hidden=true;
   modal.showModal();
   try{
     study=(studyData || await dataset('research')).shift;
     field.open=false;
     norway.open=false;
     mix.value='all';
     compareQueues();
     policy.value='current';
     compareWork();
     answers=new Map();
     pick.replaceChildren(...study.cases.map((r,i)=>new Option(r.label,String(i))));
     pick.selectedIndex=0;
     content.hidden=false;
     render();
   }catch{
     $('#shiftError').hidden=false;
   }
 };
})();
