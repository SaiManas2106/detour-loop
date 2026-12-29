'use strict';
(()=>{
 const modal=$('#busanDialog'), body=$('#busanBody'), station=$('#busanStation'), leg=$('#busanLeg');
 const choices=Array.from(document.querySelectorAll('#busanChoice button'));
 const place={'대합실':'Concourse','역사 외부':'Street','승강장':'Platform'};
 const level=(p,t,n)=>place[p]+' '+(t==='지하'?'B':'L')+n;
 const journey=([p,t,n,q,u,m])=>level(p,t,n)+' → '+level(q,u,m);
 let study, mode;
 const current=()=>study.pairs[station.selectedIndex];

 function review(){
   const pair=current(), state=pair.outcomes[mode], ids=pair.equipment;
   const flags=ids.filter(id=>study.integrity.line_labels[id]);
   const proof=pair.directions[leg.selectedIndex], [a,b]=pair.units;
   const path=state.cycle?[a,b,a]:mode===0?[a,b]:[b,a];
   choices.forEach((button,i)=>{
     button.setAttribute('aria-pressed',String(i===mode));
     button.textContent=['Lift '+a+' only','Both lifts','Lift '+b+' only'][i];
   });
   const statements=[0,1].map(i=>{
     const src=pair.units[i], to=pair.units[1-i];
     const active=state.instructions.some(([from])=>from===ids[i]);
     const hold=state.hold.includes(ids[i]);
     const status=hold?'Hold':active?'Check backup':'Dormant plan';
     return `<div class="busanCard ${hold?'busanHold':active?'busanCheck':'busanIdle'}">
       <div class="busanLabel">If lift ${esc(src)} fails <span>${status}</span></div>
       <strong>Use lift ${esc(to)}</strong>
       <small><span lang="ko">${esc(to)}호기 이용</span> · Row ${proof.rows[i]}</small>
     </div>`;
   }).join('');
   const heading=state.cycle?'Hold both instructions':flags.length?'Check the equipment identity':
     'Verify lift '+(mode===0?b:a)+' before copying';
   const message=flags.length?'This pair includes a lift listed on multiple lines. Verify the line and equipment with the operator before relying on either instruction.':state.cycle?
     'Each plan sends riders to the other failed lift. Ask the operator for an independent alternative before publishing.':
     'Only one plan applies. The table cannot confirm that its backup is running. Select Both lifts to test the conflict.';
   $('#busanReview').innerHTML=`<div class="busanCards">${statements}</div>
     <div class="busanDecision ${state.cycle?'busanStop':''}">
       <div class="busanPath" aria-hidden="true">${esc(path.join(' → '))}</div>
       <div><h3>${esc(heading)}</h3><p>${message}</p></div>
     </div>`;
   $('#busanRows').innerHTML=`<p>Line ${esc(pair.line)}, station ${esc(pair.station)} · <span lang="ko">${esc(pair.name)}</span><br>
     ${esc(journey(proof.leg))}</p>`+ids.map((id,i)=>
       `<div>Row ${proof.rows[i]} · ${esc(id)} → ${esc(ids[1-i])}</div>`).join('')+
     flags.map(id=>`<p><b>${esc(id)} · Verify line labels</b><br>`+
       Object.entries(study.integrity.line_labels[id]).map(([line,rows])=>
         'Line '+esc(line)+' · data rows '+esc(rows.join(', '))).join('<br>')+'</p>').join('')+
     `<p>${study.resolved} single-lift directions matched a unique backup for the same station and journey.
        ${study.unresolved} could not be matched and were set aside. Each pair counts once across directions.</p>`;
 }
 function changeStation(){
   leg.replaceChildren(...current().directions.map((d,i)=>new Option(journey(d.leg),String(i))));
   leg.selectedIndex=0;
   review();
 }
 station.onchange=changeStation;
 leg.onchange=review;
 choices.forEach((button,i)=>button.onclick=()=>{mode=i;review()});

 async function start(){
   stop();
   if($('#guide').open)$('#guide').close();
   mode=0;
   body.hidden=true;
   $('#busanSource').open=false;
   $('#busanError').hidden=true;
   modal.showModal();
   modal.setAttribute('aria-busy','true');
   try{
     study=(studyData || await dataset('research')).busan;
     station.replaceChildren(...study.pairs.map((p,i)=>new Option(
       'L'+p.line+' · '+p.station+' '+p.name+' · '+p.units.join(' ↔ ')+
       (p.equipment.some(id=>study.integrity.line_labels[id])?' · Check line':''),String(i))));
     station.selectedIndex=0;
     changeStation();
     $('#busanStats').innerHTML=`The ${study.rows} plans contain <b>${study.pairs.length} reciprocal pairs across ${study.stations} station names.</b>
       <button id="busanFlag" class="link">Check ${study.integrity.review_pairs.length} pairs with multiple line labels →</button>`;
     $('#busanFlag').onclick=()=>{
       const flagged=study.pairs.map((p,i)=>p.equipment.some(id=>study.integrity.line_labels[id])?i:-1).filter(i=>i>=0);
       station.selectedIndex=flagged[(flagged.indexOf(station.selectedIndex)+1)%flagged.length];
       changeStation();
       $('#busanSource').open=true;
       station.focus();
     };
     body.hidden=false;
     modal.scrollTop=0;
   }catch{
     $('#busanError').hidden=false;
   }finally{modal.setAttribute('aria-busy','false')}
 }
 $('#tryBusan').onclick=start;
 document.addEventListener('click',e=>{if(e.target.closest('#busanJump'))start()});
})();
