'use strict';
(()=>{
 const modal=$('#shiftDialog'), pick=$('#shiftSelect'), content=$('#shiftContent');
 const panel=$('#shiftResponse'), work=$('#shiftWork'), decide=$('#shiftDecide');
 let study, answers;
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
