'use strict';
function copyVerdict(c){
 if(c.inside_range?.length)return 'Hold for review. Lift '+c.inside_range.map(esc).join(', ')+' falls inside a reported closure range. Check the original before using it.';
 const hold=c.affected?.length?' The draft names a lift reported unavailable ('+c.affected.map(esc).join(', ')+'). Hold for verification.':
   c.staff?.length?' The draft names a lift in a staff instruction ('+c.staff.map(esc).join(', ')+'). Hold for verification.':
   c.goods?.length?' The draft names a lift mentioned for goods ('+c.goods.map(esc).join(', ')+'). Hold for verification.':
   c.maintenance?.length?' The draft names a lift in the work notice ('+c.maintenance.map(esc).join(', ')+'). Hold for verification.':
   c.conditions?' Hold for verification. The numbers alone cannot confirm which instructions apply.':
   c.hold?' Hold for source verification regardless of the list.':'';
 if((c.affected?.length||c.goods?.length||c.staff?.length||c.maintenance?.length)&&!c.source.length)return 'No numbered alternative was identified.'+hold;
 if(c.status==='manual')return 'Review the replacement IDs manually.'+hold;
 if(c.status==='same')return 'The lift IDs match.'+hold+' Check the rest of the wording.';
 return [c.missing.length?'Missing from the draft — '+c.missing.map(esc).join(', ')+'.':'',
         c.extra.length?'Absent from the recommended list — '+c.extra.map(esc).join(', ')+'.':''].filter(Boolean).join(' ')+hold;
}

function exitVerdict(c){
 if(c.status==='manual')return 'Review manually. No reliable list of recommended exits to compare.';
 if(c.status==='same')return 'Same exit numbers. Check the rest of the wording.';
 const warning=(list,action)=>list.length?(list.length===1?'Exit ':'Exits ')+list.map(esc).join(', ')+' '+action+'.':'';
 return [warning(c.missing,'missing from the draft'),warning(c.extra,'absent from the source directions')].filter(Boolean).join(' ');
}

(() => {
 const panel=$('#impact');
 const fmt=n=>n.toLocaleString('en-US');
 const methods={
   revised:['Revised shortlist','Keep the first two hits. If both already matched by number or place, look for one more unnumbered lift description during a conflict.'],
   previous:['Original top two','Add the first two Pinecone hits to the number and place matches. Sometimes both results repeat lines already on the list.'],
   three:['Always take three','Add three hits to the number and place matches. This can surface an unrelated lift.'],
   number:['Lift number only','Find direct lift ID matches. Descriptions of an entrance or a lobby can be missed.'],
   place:['Number or place','Also check a short list of station-specific names, such as Lewis Courtyard.'],
   words:['Any lift wording','Add every line mentioning a lift or elevator to the number and place matches.'],
   simple:['Simple local rule','Add lines containing a lift word and no digits. This tied the revised list here. A platform number can change the result.'],
   all:['Read every line','Show the complete station draft at each second observation.']
 };
 function bars(label,score,total){
   const parts=[[score.tp,'needed','relevant'],[score.fp,'extra','extra'],[score.fn,'miss','missed']];
   return `<div class="iBar"><div class="row"><strong>${label}</strong><b>${score.tp+score.fp} lines</b></div>
    <div class="iStrip" aria-hidden="true">${parts.map(([n,cls])=>`<i class="${cls}"></i>`.repeat(n)).join('')}${'<i></i>'.repeat(total-score.tp-score.fp-score.fn)}</div>
    <div class="iKey">${parts.map(([n,cls,name])=>`<span class="${cls}">${n} ${name}</span>`).join('')}</div></div>`;
 }
 function showArchive(sample){
   const byId=new Map(sample.notices.map(r=>[r.id,r]));
   const flagged=sample.pairs.filter(p=>p.reason==='conflicts');
   const crosses=sample.pairs.filter(p=>p.reason==='station').length;
   const reasons={station:'Different stations',agency:'Different operators',possible:'End date unknown',unconfirmed:'Overlap unconfirmed',conflicts:'Verify before reuse'};
   const day=iso=>new Date(iso+'T00:00:00Z').toLocaleDateString('en-GB',{timeZone:'UTC',day:'numeric',month:'short'});
   const windowText=r=>r.start&&r.end?day(r.start)+' – '+day(r.end):r.start?'From '+day(r.start)+' · end approximate':'Dates unspecified';
   const render=()=>{
      const list=$('#allNumbers').checked?sample.pairs:flagged;
      $('#pairCount').textContent=list.length+' of '+sample.pairs.length+' number matches shown';
      $('#pairList').innerHTML=list.map(p=>{
         const a=byId.get(p.source),b=byId.get(p.target);
         return `<li class="${p.reason==='conflicts'?'checkPair':''}">
          <div><small>${esc(a.station)} · lift ${esc(a.lift)} notice</small><strong>Recommends lift ${esc(b.lift)}</strong><small>${windowText(a)}</small></div>
          <div><small>${esc(b.station)} · outage notice</small><strong>Lift ${esc(b.lift)} listed out</strong><small>${windowText(b)}</small></div>
          <b>${esc(reasons[p.reason])}</b></li>`;
      }).join('');
   };
   $('#pairSummary').textContent=sample.pairs.length+' number matches, '+flagged.length+' pair to verify';
   $('#pairWhy').textContent=crosses+' matches linked different stations. At Westfalenhallen, the two date ranges include '+day(sample.day)+'. Ask the operator to confirm the detour before copying it into a bulletin.';
   $('#allNumbers').onchange=render;
   $('#archiveJump').onclick=()=>{
      $('#pairSummary').focus({preventScroll:true});
      $('#archiveProof').scrollIntoView({block:'center'});
   };
   render();
 }
 function showCopy(study){
   const select=$('#copyCase');
   const numbers=ids=>ids.length?'Lift '+ids.map(esc).join(', '):'No lift number';
   const archive=study.archive;
   const examples=[...study.examples,...archive.examples];
   const titles=['Haiderpur Badli Mor · Delhi','Midorigaoka · second phase','Midorigaoka · first phase',
     ...archive.examples.map(r=>r.title+' · MBTA')];
   const count=n=>n.toLocaleString('en-US');
   $('#copyArchive').innerHTML=`
     <div class="copyResults">
       <div><small>Previously undecided</small><strong>${count(archive.before)}</strong></div>
       <div><small>Outage IDs held</small><strong>${count(archive.flagged)} / ${count(archive.inserted)}</strong></div>
       <div><small>Correct drafts flagged</small><strong>${count(archive.false_flags)} / ${count(archive.controls)}</strong></div>
     </div>
     <p class="mini">In a separate 2023–25 Boston test, we put the unavailable lift into each draft as the alternative. The earlier reader deferred ${count(archive.before)} of them. The revised reader held each for review. The test covered ${archive.bodies} distinct descriptions. Correct copies reused ${archive.matched_bodies} labeled descriptions. No human decisions or time savings were measured.</p>`;
   select.innerHTML=titles.map((title,i)=>`<option value="${i}">${esc(title)}</option>`).join('');
   const refresh=()=>{
     const r=examples[+select.value];
     $('#copyOriginal').hidden=!!r.alert;
     $('#copyArchive').hidden=!r.alert;
     $('#copySource').innerHTML=r.alert?`<small>MassDOT · alert ${esc(r.alert)}</small>
       <strong>${numbers(r.affected)} unavailable</strong>
       <p>${esc(r.description)} ${r.expected.length?'It named '+numbers(r.expected).toLowerCase()+'.':''}</p>
       <a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">MBTA LAMP archive ↗</a>`:`<small>Source summary · ${+select.value?'Facility notice':'News report'}</small>
       <strong>${numbers(r.affected)} unavailable</strong><p>Readers were directed to ${numbers(r.expected).toLowerCase()}.</p>
       <a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${+select.value?'Sapporo Ryokkakai':'New Delhi Times'} ↗</a>`;
     $('#copyDraft').innerHTML=r.alert?`<small>Proposed bulletin · invented</small>
       <strong>Use ${numbers(r.draft).toLowerCase()}.</strong><p>Does the notice recommend this lift?</p>`:`<small>Proposed bulletin · invented</small><strong>${numbers(r.draft)}</strong>
       <p>Does the draft preserve the recommended lift number?</p>`;
     $('#copyButtons [data-decision="check"]').textContent=r.alert?'Flag the draft':'Flag a change';
     $('#copyButtons [data-decision="same"]').textContent=r.alert?'ID supported':'Numbers match';
     $('#copyAnswer').textContent='';
     $('#copyAnswer').hidden=true;
     for(const btn of $('#copyButtons').querySelectorAll('button')){
       btn.setAttribute('aria-pressed','false');
       btn.onclick=()=>{
         for(const b of $('#copyButtons').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b===btn));
         const changed=r.result.status==='check';
         const verdict=changed?(r.alert?'Flag the draft.':'Flag the change.'):'The numbers match.';
         const label=btn.dataset.decision===(changed?'check':'same')?'Correct. ':'Take another look. ';
         const why=r.alert&&!r.expected.length?'Hold the draft for verification. It repeats the unavailable lift. Ask the operator to identify the lift in the main building.':
             !r.draft.length?'Missing from the draft — '+numbers(r.expected)+'. A number search has no proposed ID to check.':
             changed&&r.literal?'The source directs readers to '+numbers(r.expected).toLowerCase()+'. A plain search would accept '+numbers(r.draft).toLowerCase()+' because the notice also names the unavailable lift.':
             'Check dates and other restrictions before reusing the wording.';
         const answer=$('#copyAnswer');
         answer.hidden=false;
         answer.innerHTML=`<b>${label}${verdict}</b> ${why}`;
       };
     }
   };
   select.onchange=refresh;
   $('#copyJump').onclick=()=>{
      $('#copyHeading').focus({preventScroll:true});
      $('#copyProof').scrollIntoView({block:'center'});
   };
   refresh();
 }
 function showWatch(study){
   const compare=$('#compareSnapshots');
   const guide=r=>`<a href="https://www.dpp.cz${esc(r.path)}" target="_blank" rel="noopener noreferrer" aria-label="Open DPP guide for ${esc(r.station)} in a new tab">Station guide ↗</a>`;
   const labels={listed:'In service',out:'Out of service',mixed:'Mixed entries'};
   const state=(key,value)=>`<div><small>${key}</small><b>${labels[value]||'Unknown'}</b></div>`;
   const action={
     disagree:['Reports differ','Hold the instruction. Ask DPP which report applies before reusing this lift number.'],
     unavailable:['Both reported an outage','Keep the reference on hold. Check for an update before reusing it.'],
     incomplete:['Incomplete record','Check the full station guide and ask DPP for the missing information.']
   };
   const update=()=>{
      const both=compare.checked;
      const {flags,gaps,pages}=both?study.comparison:study.single;
      $('#watchCounts').innerHTML=`<strong>${pages} of ${study.guides} guides to check</strong><span>${flags.length} status ${flags.length===1?'flag':'flags'} · ${gaps.length} guides with unmatched numbers</span>`;
      $('#watchFlags').innerHTML=flags.slice().sort((a,b)=>Number(b.reason==='disagree')-Number(a.reason==='disagree')).map(r=>{
        const [title,advice]=!both&&r.reason==='unavailable'?['Reported outage','Check for an update before reusing this reference.']:action[r.reason];
        return `<article class="watchFlag ${r.reason==='disagree'?'different':''}">
          <div class="watchRow"><strong>${esc(r.station)} · Lift ${esc(r.id)}</strong>${guide(r)}</div>
          <div class="watchStates">${state('Direct capture',r.direct)}${both?state('Search index',r.indexed):''}</div>
          <b class="watchReason">${title}</b><p>${r.matched?advice:'No exact match. Check the entire guide.'}</p>
        </article>`;
      }).join('')+(!both?`<div class="watchOff"><strong>One capture only</strong><p>Turn on the comparison to see whether another capture raises a question.</p></div>`:'');
      $('#watchGaps summary').textContent='Inspect '+gaps.reduce((n,r)=>n+r.ids.length,0)+' unmatched lift numbers across '+gaps.length+' guides';
      $('#watchList').innerHTML=gaps.map(r=>`<div class="watchRow"><div><strong>${esc(r.station)}</strong>
        <p>In the guide only <b>${r.ids.map(esc).join(', ')}</b> · In the index ${r.inventory.map(esc).join(', ')||'none'}</p></div>${guide(r)}</div>`).join('');
   };
   compare.onchange=update;
   $('#watchJump').onclick=()=>{
      $('#watchHeading').focus({preventScroll:true});
      $('#watchProof').scrollIntoView({block:'center'});
   };
   update();
 }
 function showSchedules(study){
   const {example,summary,eligible}=study;
   const [first,live,gone]=example.points;
   const span=s=>s>=60?Math.floor(s/60)+'m'+(s%60?' '+(s%60)+'s':''):s+'s';
   const route=live.directions.map(pair=>pair.map(esc).join(' → '));
   const start=first.next_review.start.join(', ');
   const before=Object.keys(first.states).find(key=>first.states[key]==='active');
   const open=()=>{
      $('#timeHeading').focus({preventScroll:true});
      $('#scheduleStudy').scrollIntoView({block:'start'});
   };
   $('#scheduleStudy').innerHTML=`
    <div class="upper">${esc(example.station)} · ${day(first.at)} · Boston time</div>
    <h2 tabindex="-1" id="timeHeading">A loop between two hourly checks</h2>
    <div class="scheduleGrid">
     <div class="scheduleStory">
      <p>One notice was already active. The second was due to start in <b>${live.at-first.at} seconds</b>.</p>
      <ol>
       <li><time>${time(first.at)}</time><div><b>Second notice published</b>
        <p>Lift ${esc(before)} points to ${esc(start)}. Recheck when the second outage starts.</p></div></li>
       <li><time>${time(live.at)}</time><div><b>Hold both directions</b>
        <div class="clockRoutes">${route.map(s=>`<strong>${s}</strong>`).join('')}</div>
        <p>The windows now overlap. No new notice arrived.</p></div></li>
       <li><time>${time(gone.at)}</time><div><b>Both notices withdrawn</b>
        <p>The loop lasted ${span(gone.at-live.at)}. The next hourly check at ${time(Math.ceil(live.at/3600)*3600).slice(0,5)} would miss it. Verify service separately.</p></div></li>
      </ol>
      <div class="mini">MassDOT via MBTA LAMP · ${example.ids.map(id=>'#'+esc(id)).join(' / ')}</div>
     </div>
     <div class="scheduleCompare">
      <h3>How often would a check catch it?</h3>
      <p>Each filled segment is one historical pair caught. Change the response delay for the final row.</p>
      <label class="loopSubset"><input type="checkbox" id="loopsOnly"> Only pairs pointing both ways</label>
      <div class="scheduleChoices">
       <label>Regular checks<select id="intervalSize">
       <option value="60">Hourly</option><option value="30">Every 30 min</option>
       <option value="15">Every 15 min</option><option value="5">Every 5 min</option></select></label>
       <label>Response delay<select id="responseLag">
       <option value="0">Immediate</option><option value="1">1 minute</option>
       <option value="5">5 minutes</option><option value="15">15 minutes</option></select></label>
      </div>
      <div id="scheduleResult" aria-live="polite" aria-atomic="true"></div>
     </div>
    </div>
    <details><summary>What the comparison measures</summary>
    <p>From ${fmt(eligible)} eligible alerts with explicit ends, the number check found ${summary.all.windows} pairs with a cross-reference. The desk agreed on the directions in all ${summary.segment_count} selected segments. Only the first continuous overlap per pair counts. Several pairs share a disruption.</p>
    <p>Scheduled checks align to the hour. The response delay applies to the last row only. It starts when either notice is published during the overlap or a known start makes the instructions overlap. A check at the end is too late. For two-way pairs both directions must still be present.</p>
    <p>2019–2026 archive simulation. The result measures opportunities for review. It cannot establish reader response times, missed journeys or how an agency works. Open-ended notices require separate checks.</p></details>`;
   function compare(){
      const sample=$('#loopsOnly').checked?summary.reciprocal_at_start:summary.all;
      const fixed=sample.fixed[$('#intervalSize').value];
      const lag=Number($('#responseLag').value);
      const name=$('#intervalSize').selectedOptions[0].textContent;
      const row=(heading,score)=>`<div class="clockBar"><div><span>${heading}</span>
       <b>${score.seen} / ${sample.windows}</b></div>
       <div aria-hidden="true">${'<i></i>'.repeat(score.seen)}${'<i class="gap"></i>'.repeat(score.missed)}</div></div>`;
      const later=sample.triggered[lag], gap=later.seen-fixed.seen;
      const result=!gap?'Both schedules caught the same number.':`Checking on events caught ${Math.abs(gap)} ${gap>0?'more':'fewer'} than regular checks.`;
      const range=fixed.min_seen===fixed.max_seen?fixed.min_seen:`${fixed.min_seen}–${fixed.max_seen}`;
      $('#scheduleResult').innerHTML=row(name,fixed)+row('On publication only',sample.publication)+
        row('Publication + scheduled start'+(lag?' · '+lag+'m later':''),later)+
        `<p><b>${result}</b> Shifting the regular schedule by whole minutes gives ${range} of ${sample.windows}.</p>`;
   }
   for(const id of ['#loopsOnly','#intervalSize','#responseLag'])$(id).onchange=compare;
   $('#timingJump').onclick=open;
   compare();
 }
 function show(studies,chosen){
   const {Boston:boston,"New York":ny}=studies.reader_retests;
   const data=studies.impact;
   const byId=new Map(studies.bulletins.map(line=>[line.id,line]));
   const total=data.methods.all.lines;
   const score=studies['confirmation-results'].metrics;
   const changes=studies.timing;
   const examples=studies.changed_ids;
   const revision=studies.revision_scores;
   const carried=revision.transitions.copy_prior;
   const run=studies.workload;
   const count=run?.counts;
   const who=data.cases.find(c=>c.station===chosen)||data.cases[0];
   const median=ms=>{const a=[...ms].sort((a,b)=>a-b);return (a[2]+a[3])/2};
   const elapsed=values=>(median(values)/1000).toFixed(2);
   panel.innerHTML=`<div class="iIntro"><div>
     <div class="upper">Editorial workload · ${data.cases.length} stations</div>
     <h1 id="impactTitle" tabindex="-1">Which lines need a second look?</h1>
     <p>Compare the first review list against the same ${total} sample sentences. Then check exactly what each method missed.</p>
     <button id="depthJump" class="link" aria-haspopup="dialog">Find the missing step →</button>
     <button id="busanJump" class="link" aria-haspopup="dialog">Test two Busan outages →</button>
     <button id="timingJump" class="link">See an 11-minute loop →</button>
     <button id="copyJump" class="link">Try a draft check →</button>
     <button id="watchJump" class="link">Compare Prague reports →</button>
     <button id="exitJump" class="link">Check an omitted exit →</button>
     <button id="archiveJump" class="link">See a real example from Dortmund →</button></div>
     <label class="picker"><span class="upper">Review method</span><select id="queueMethod">${Object.entries(methods).map(([k,[v]])=>`<option value="${k}">${v}</option>`).join('')}</select></label>
   </div>
   <div class="iGrid"><div>
    <section class="iChart" aria-label="Lines shown across all stations">
     <div class="upper">All five drafts · second observation</div>
     <div id="queueSummary" role="status"></div>
     <div id="queueBars"></div>
    </section>
    <div class="iNotes">
     <label><input id="strictReview" type="checkbox"> Count only explicit references as relevant</label>
     <p id="methodNote"></p>
     <p class="mini">Three descriptions are ambiguous. A simple local rule ties the revised method on this small development set. The lines are fictional. No human time savings were measured.</p>
    </div>
   </div>
   <section class="iProof" aria-label="Inspect the station draft">
    <div class="row"><h2>Check the wording</h2><label class="picker"><select aria-label="Draft at station" id="queueStation">${data.cases.map(c=>`<option value="${esc(c.station)}">${esc(c.name)}</option>`).join('')}</select></label></div>
    <p class="mini" id="stationSummary"></p>
    <ul id="queueLines"></ul>
    <button class="link" id="queueGo">Open this incident →</button>
   </section></div>
   <section id="scheduleStudy" aria-labelledby="timeHeading"></section>
   <section id="promptProof" aria-labelledby="promptHeading">
    <div class="upper">Boston · Historical review log</div>
    <div class="promptTitle"><h2 id="promptHeading">When does the editor need to reread the text?</h2>
     <label><input id="skipWithdrawals" type="checkbox" checked> Skip unchanged withdrawals in the comparison</label>
    </div>
    <p>Compare a full read at each publication with a first read plus exact wording changes. Switch the assumption to see how much the result depends on the year.</p>
    <div id="promptReport" aria-live="polite" aria-atomic="true"></div>
    <p class="mini">The desk keeps timing checks and publication records visible. A text comparison at publication would find the same wording changes, but would miss the clock transitions. Counts measure review prompts. Human time savings are unknown.</p>
   </section>
   <section id="copyProof" aria-labelledby="copyHeading">
    <div class="upper">Try an editorial decision · historical sources</div>
    <div class="exitTop"><h2 id="copyHeading" tabindex="-1">Would you flag this draft?</h2>
      <label class="picker"><span class="upper">Source</span><select id="copyCase"></select></label>
    </div>
    <div class="exitRows"><div id="copySource"></div><div id="copyDraft"></div></div>
    <div id="copyButtons" role="group" aria-label="Compare the lift numbers">
     <button data-decision="check">Flag a change</button><button data-decision="same">Numbers match</button>
    </div>
    <div id="copyAnswer" role="status" hidden></div>
    <div id="copyOriginal"><div class="copyResults">
     <div><small>Number search</small><strong>${studies.copy_demo.literal} / ${studies.copy_demo.total}</strong></div>
     <div><small>Previous reader</small><strong>${studies.copy_demo.original} / ${studies.copy_demo.total}</strong></div>
     <div><small>Revised · retest</small><strong>${studies.copy_demo.revised} / ${studies.copy_demo.total}</strong></div>
    </div>
    <p class="mini">Correct list checks on four invented drafts per passage. Nine passages cover a reported metro disruption, facility notices and a timed restriction. The number search missed ${studies.copy_demo.missed} of ${studies.copy_demo.changes} changes. These are software results. Your answer stays here and is never recorded.</p></div>
    <div id="copyArchive" hidden></div>
   </section>
   <section id="watchProof" aria-labelledby="watchHeading">
    <div class="upper">Prague · DPP · historical records</div>
    <div class="watchTop">
     <h2 id="watchHeading" tabindex="-1">Which reports need a second check?</h2>
     <label><input id="compareSnapshots" type="checkbox" checked> Compare both captures</label>
    </div>
    <p>Before reusing lift directions, compare two saved views of the same status page. The order of events is unknown.</p>
    <div id="watchCounts" role="status" aria-atomic="true"></div>
    <div id="watchFlags"></div>
    <details id="watchGaps"><summary></summary>
     <p>These numbers appear in station guides but have no matching lift row in the saved index. Verify their scope with DPP. Absence alone says nothing about service.</p>
     <div id="watchList"></div>
    </details>
    <p class="watchNote">The <a href="https://www.dpp.cz/cestovani/bezbarierove-cestovani/stav-vytahu-a-plosin" target="_blank" rel="noopener noreferrer">operator index</a> and guides can change. Matching by station finds the status flags. The reader also finds lift numbers missing from the index. Verify current conditions before publishing.</p>
   </section>
   <section id="exitProof" aria-labelledby="exitHeading">
    <div class="upper">Sapporo · March 2026 · historical bulletin</div>
    <div class="exitTop"><h2 id="exitHeading" tabindex="-1">Which exit did the draft leave out?</h2>
    <label class="picker"><span class="upper">Sample draft</span><select id="exitChoice">${studies.exit_examples.map((x,i)=>`<option value="${i}">${esc(x.name)}</option>`).join('')}</select></label></div>
    <div class="exitRows">
      <div><small>Original meaning · Nishi 18-chome</small>
       <p>Lift by exit 1 unavailable. The notice points to lifts near exits 4 and 6.</p>
       <div id="exitOriginal"></div>
      </div>
      <div><small>Invented English draft</small><p id="exitCopy"></p><div id="exitNumbers"></div></div>
    </div>
    <div id="exitVerdict" role="status"></div>
    <p class="mini">The check compares exit numbers in the directions. It cannot confirm access, equipment status or a complete translation. The first reader missed this direction. The revised reader found both exits on retest.</p>
   </section>
   <section id="archiveProof" aria-labelledby="pairSummary">
    <div class="upper">Dortmund · archived wording · June 2026</div>
    <h2 tabindex="-1" id="pairSummary"></h2>
    <p id="pairWhy"></p>
    <label><input id="allNumbers" type="checkbox"> Include matches from other stations</label>
    <ul id="pairList"></ul>
    <span class="mini" id="pairCount" role="status"></span>
    <p class="mini">Four notices from a third-party archive. The local reader extracted the suggested IDs. We entered stations, affected IDs and dates by hand. This comparison checks the text only. We cannot verify simultaneous publication or actual lift status.</p>
   </section>
   <section class="iMeasures"><h2>What changed in testing?</h2>
   <div class="iCards">
    <article><span class="upper">Unnecessary flags</span><strong>${score.number.fp} → ${score.review.fp}</strong>
    <p>Both checks found ${score.review.tp} of ${score.review.tp+score.review.fn} links on 32 historical pairs. Adding time checks to number matching tied the agent.</p><span class="mini">2023 archive · first reading</span></article>
    ${count?`<article><span class="upper">Processing time</span><strong>${elapsed(run.full_ms)} s → ${elapsed(run.cached_ms)} s</strong>
    <p>${fmt(count.reads)} readings needed ${fmt(count.parses)} fresh parses. All ${fmt(count.observations)} hourly results matched a full reread.</p><span class="mini">6 paired runs · laptop · 2026 archive</span></article>`:''}
    <article><span class="upper">Pinecone searches</span><strong>${data.connector.connected} fresh calls</strong>
    <p>Of ${data.observations} checks, ${data.connector.cached} reused a ranking and ${data.connector.idle} had no active query. The revised shortlist uses the same saved ranks.</p><span class="mini">Private Fly Sprite · recorded run</span></article>
   </div>
   <section class="iTiming" aria-labelledby="timingHeading">
    <div><h3 id="timingHeading">Why check again when nobody posts an update?</h3>
    <p>In the 2022 Boston archive, ${changes.expiry} estimates expired and ${changes.clock-changes.expiry} scheduled windows began without a new publication. Watch what happens at Maverick when the estimates expire.</p>
    <p class="mini">Separate 2026 example · no confirmation of restored service</p></div>
    <button class="primary" id="expiryExample">See the 08:00 check →</button>
   </section>
   <details id="revisedCases" class="iMethod">
    <summary>What if we kept the old directions? · ${examples.length} of ${revision.transitions.n} edits changed the lift list</summary>
    <p>Copying the previous list would have kept ${carried.extra} old references and missed ${carried.missed} new one. Both the English desk and the local model matched the revised list on all ${revision.transitions.n} edits in this Boston sample.</p>
    <label class="picker"><span class="upper">Inspect a change · 2022 archive</span>
      <select id="revisionChoice">${examples.map((x,i)=>`<option value="${i}">Lift ${esc(x.lift)} · notice #${esc(x.id)}</option>`).join('')}</select>
    </label>
    <div id="versions" role="status"></div>
    <p class="mini">The IDs show what the text recommends. A missing ID cannot establish that the earlier lift reopened or that no other route exists. Labels were AI-assisted. Of ${revision.versions.n} versions, ${revision.prior_text_count} repeated earlier text. Just ${revision.distinct_unmatched.notice.correct} correct links remained after removing known and duplicate wording.</p>
   </details>
   <details class="iMethod" id="readerRetests"><summary>Did the local reader miss fewer lift IDs?</summary>
    <p>On ${boston.cases} familiar Boston notices, extra IDs dropped from ${boston.notice.extra} to ${boston.context.extra}. Both versions found all ${boston.context.correct} correct references. The remaining extra ID also appears as unavailable, so the reader flags it for review.</p>
    <p>On ${ny.cases} familiar New York directions, missed IDs fell from ${ny.notice.missed} to ${ny.context.missed}. The reader kept the printed 231X where the inventory expected EL231X. Verify the station record before adding a prefix.</p>
    <p class="mini">These are retests. Both readers also found the two alternatives in the new Dortmund sample. Two IDs from one archive cannot establish accuracy across agencies.</p>
   </details>
   <details class="iMethod" id="methodLimits"><summary>How to interpret these numbers</summary>
   <p>In a separate 2022 timing audit we compared the app with an independent SQL query at ${fmt(changes.points)} instants for 1,804 alert IDs. The state and source version agreed at every check, including when later revisions were withheld. Four ambiguous IDs were excluded. The audit checks timing only.</p>
   <p>Five historical situations, 22 invented lines. A positive means an editor should inspect that sentence. Search results alone never authorize a hold. The original top two occupied slots already covered by place or lift matches at Maverick and Assembly.</p>
   <p>The standalone multilingual reader is a separate test. Its first readings on 36 operator outage passages found 22 correct IDs and two extra, all positives at one operator. This leaves transfer to other operators uncertain.</p>
   ${count?`<p>In six paired runs, median engine time went from ${elapsed(run.full_ms)} s to ${elapsed(run.cached_ms)} s on one laptop. Only text parsing was reused. The time windows and conflicts were always checked again. This excludes loading the archive, human work and network activity.</p>`:''}
   <p>Data provided by MassDOT. No claim of agency adoption, accessible routes, passenger impact or financial savings. Reproduce in the repository with <code>python -B tools/impact.py</code> and <code>python -B tools/workload.py</code> for the recorded totals.</p>
   </details></section>`;
   showSchedules(studies.schedules);
   function showPrompts(){
     const skip=$('#skipWithdrawals').checked;
     $('#promptReport').innerHTML=Object.entries(studies.attention).map(([year,r])=>{
       const c=r.counts;
       const repeats=skip?c.unchanged_nonwithdrawn:c.unchanged_at_publication;
       const baseline=c.read+repeats;
       return `<article><div class="promptRow"><b>${esc(year)}</b><span>${fmt(c.published)} published versions</span></div>
        <div class="promptValue">${fmt(repeats)} <span>fewer full-text prompts</span></div>
        <div class="promptRow"><span>Full text prompts</span><strong>${fmt(baseline)} → ${fmt(c.read)}</strong></div>
        <meter aria-label="Share still requiring a full read in ${esc(year)}" min="0" max="${baseline}" value="${c.read}"></meter>
        <p>${fmt(c.first)} first reads and ${fmt(c.updated_text)} wording changes.</p>
        <p class="promptTime"><b>${fmt(c.clock)} changes without a new publication</b><br>${fmt(c.expiry)} estimates expired and ${fmt(c.clock-c.expiry)} scheduled windows began.</p>
        <details><summary>Account for all ${fmt(c.events)} changes</summary>
         <p>${fmt(c.read)} text reviews, ${fmt(c.timing)} timing checks and ${fmt(c.log)} publication-only updates. ${fmt(c.both)} wording edits also changed timing and count once under text.</p>
         <p>${fmt(c.unchanged_at_publication-c.unchanged_nonwithdrawn)} withdrawals kept identical wording. The switch changes the comparison only. Every event remains in the log.</p>
         <p>All ${fmt(c.points)} historical checks matched the SQL reference across ${fmt(r.alerts)} alerts. ${r.excluded} ambiguous alert IDs were excluded.</p>
        </details>
       </article>`;
     }).join('');
   }
   $('#skipWithdrawals').onchange=showPrompts;
   showPrompts();
   function compareCopy(){
      const choice=studies.exit_examples[+$('#exitChoice').value];
      const check=choice.result;
      const badges=(values,extra)=>values.map(v=>`<span class="${extra.includes(v)?'attention':''}">Exit ${esc(v)}</span>`).join('');
      $('#exitOriginal').innerHTML=badges(check.source,check.missing);
      $('#exitCopy').textContent=choice.text;
      $('#exitNumbers').innerHTML=badges(check.draft,check.extra);
      $('#exitVerdict').className=check.status;
      $('#exitVerdict').innerHTML=exitVerdict(check);
   }
   $('#exitChoice').onchange=compareCopy;
   $('#exitJump').onclick=()=>{
      $('#exitHeading').focus({preventScroll:true});
      $('#exitProof').scrollIntoView({block:'center'});
   };
   compareCopy();
   showCopy(studies.copy_demo);
   showWatch(studies.station_watch);
   showArchive(studies.archive_example);
   $('#queueStation').value=who.station;
   const update=()=>{
     const key=$('#queueMethod').value;
     const strict=$('#strictReview').checked;
     const reference=strict?'strict':'original';
     const item=data.methods[key], row=item[reference];
     const delta=total-item.lines;
     const leads=row.tp+row.fn;
     $('#queueSummary').innerHTML=`<h2>${delta?delta+' fewer lines to open':'All '+total+' lines shown'}</h2><p>${row.tp} of ${leads} relevant lines found · ${row.fn} missed</p>`;
     $('#queueBars').innerHTML=bars('Full draft',data.methods.all[reference],total)+bars(methods[key][0],row,total);
     $('#methodNote').textContent=methods[key][1];
     const c=data.cases.find(c=>c.station===$('#queueStation').value);
     const selected=c.methods[key];
     const ids=c.methods.all;
     $('#stationSummary').textContent=selected.length+' of '+ids.length+' shown first at '+time(c.at)+' Boston time. All lines remain available.';
     $('#queueLines').innerHTML=ids.map(id=>{
        const on=selected.includes(id), ambiguous=data.ambiguous.includes(id);
        const wanted=c.expected.includes(id)&&(!strict||!ambiguous);
        const [label,cls]=on?(wanted?['Review','needed']:['Extra','extra']):(wanted?['Missed','miss']:['Set aside','other']);
        const more=ambiguous?' · ambiguous wording':'';
        const rank=c.ranks[id]?'Rank '+c.ranks[id]:'Unranked';
        return `<li class="${cls}"><span>${label}</span><div>${esc(byId.get(id).text)}<small>${rank}${more}</small></div></li>`;
     }).join('');
   };
   for(const id of ['#queueMethod','#strictReview','#queueStation']) $(id).onchange=update;
   const versions=()=>{
     const x=examples[+$('#revisionChoice').value];
     const ids=rows=>rows.length?'Lift '+rows.map(esc).join(' and lift '):'No other lift ID recommended';
     $('#versions').innerHTML=`<div><span class="upper">Previous · Boston</span><strong>${ids(x.prior)}</strong><small>${stamp(x.before)}</small></div>
        <div><span class="upper">Revised · Boston</span><strong>${ids(x.current)}</strong><small>${stamp(x.after)}</small></div>`;
   };
   $('#revisionChoice').onchange=versions;
   versions();
   $('#expiryExample').onclick=async()=>{
      station='maverick';
      view('workspace');editing(false);
      await load(2);
      const note=$('#sourceChange details');
      if(!note || current?.station!=='maverick' || current.step!==2)return;
      note.open=true;
      note.querySelector('summary').focus({preventScroll:true});
      note.scrollIntoView({block:'center'});
   };
   $('#queueGo').onclick=async()=>{
      station=$('#queueStation').value;
      view('workspace');editing(false);
      await load(1);
      $('#headline').focus({preventScroll:true});window.scrollTo(0,0);
   };
   update();
 }
 async function start(event){
    const timing=event?.currentTarget?.id==='whyTime';
    const selected=station;
    view('impact');
    panel.textContent='Checking the recorded comparisons…';
    window.scrollTo(0,0);
    try{
       const data=studyData || await dataset('research');
       if(panel.hidden)return;
       show(data,selected);
       if(timing)$('#timingJump').click();
       else $('#impactTitle').focus({preventScroll:true});
    }catch{panel.textContent='The review comparison is unavailable. Check the recorded study files.'}
 }
 $('#impactTab').onclick=start;
 $('#compareQueue').onclick=start;
 $('#whyTime').onclick=start;
})();
(() => {
 const panel=$('#noticeCheck'), dest=$('#noticeDemo');
 let ticket=0, jump=false, edited=false;
 const openComparison=()=>{
    const choice=$('#noticeChoice');
    if(!jump||!choice||$('#lab').hidden)return;
    jump=false;
    if(!edited){
       const swap=Array.from(choice.options).find(o=>o.textContent==='Same numbers, wrong lift');
       if(!swap)return;
       choice.value=swap.value;
       choice.onchange();
    }
    panel.scrollIntoView({block:'start'});
    (edited?$('#noticeText'):$('#draftVariant')).focus({preventScroll:true});
 };
 $('#tryCopy').onclick=async()=>{
    $('#guide').close();
    await openLab();
    if($('#lab').hidden)return;
    jump=true;
    panel.open=true;
    openComparison();
 };
 const compareDirections=c=>{
    const manual=c.status==='manual';
    const changed=c.status==='different';
    const title=manual?'Verify the destination names':changed?'The lift sequence changed':'The lift sequences match';
    const why=manual?'Some directions were missing, repeated or unclear. Compare the original lines manually.':
      changed&&c.same_ids?'The draft contains the same lift numbers. Check each destination before publishing.':
      changed?'Check the changed steps against the original notice.':'The same destinations have the same lifts in order. Check the surrounding instructions too.';
    const ids=items=>items.length?items.map(esc).join(' → '):'Unclear';
    const missing=c.unconfirmed_assistance.length?'The draft does not confirm staff assistance for '+c.unconfirmed_assistance.map(esc).join(', ')+'.':
      c.conditions&&!c.draft_conditions?'The original access conditions could not be confirmed in the draft.':'Verify the access conditions and source dates.';
    return `<section class="pathDiff" id="directionFinding"><h2>${title}</h2><p>${why}</p>
      ${c.rows.length?`<table><caption>Lift order by direction</caption><thead><tr><th scope="col">Toward</th><th scope="col">Notice</th><th scope="col">Draft</th></tr></thead><tbody>
      ${c.rows.map(r=>`<tr class="${r.same?'':'changed'}"><th scope="row">${esc(r.direction)}</th><td>${ids(r.source)}</td><td>${ids(r.draft)}<small>${r.same?'Matches':manual?'Check':'Changed'}</small></td></tr>`).join('')}</tbody></table>`:''}
      <p class="pathHold"><b>Hold for review.</b> ${missing}</p></section>`;
 };
 const assignmentFinding=(a,source,draft)=>{
    const section=(text,[from,to],mark)=>{
       const chars=Array.from(text);
       if(!mark)return esc(chars.slice(from,to).join('').trim());
       const [start,end]=mark;
       const left=Math.max(from,start-96),right=Math.min(to,end+102);
       return (left>from?'…':'')+esc(chars.slice(left,start).join(''))+
         '<mark>'+esc(chars.slice(start,end).join(''))+'</mark>'+
         esc(chars.slice(end,right).join(''))+(right<to?'…':'');
    };
    const title={direction:'The draft switched two instructions',position:'A lift changed within this instruction',
        aligned:'The lift assignments match',uncertain:'Compare these directions manually'}[a.kind];
    const why={direction:'The same lift numbers appear in both versions. The draft puts the original directions under a different heading.',
        position:'Both versions name the same lifts. Check the first changed reference below.',
        aligned:'The identified lifts stayed with the same wording. Verify the destination and any restrictions.',
        uncertain:'The list of lifts matches, but the wording has changed or the order is unclear.'}[a.kind];
    return `<section class="pathDiff" id="assignmentFinding"><h2>${title}</h2><p>${why}</p>
        ${a.notice?`<div class="assignmentRow"><b>Notice</b><div>${section(source,a.notice,a.left)}</div></div>
        <div class="assignmentRow edited"><b>Draft</b><div>${section(draft,a.draft,a.right)}</div></div>`:''}
        <p class="pathHold"><b>Hold for review.</b> Check each direction before sharing.</p></section>`;
 };
 const supportFinding=output=>{
    const names={staff:'staff assistance',limit:'equipment limits',stairlift:'the stairlift',
      dimensions:'size restrictions',capacity:'the load limit',duration:'the time estimate'};
    const missing=output.missing_support.map(k=>names[k]).join(', ');
    const changed=output.changed_support.map(k=>names[k]).join(', ');
    const title=missing?'Check what the draft leaves out':changed?'The stairlift wording changed':'Check the stairlift instructions';
    const message=missing?'The reader could not confirm these details in the draft. Check '+missing+'.':
      changed?'':'Read the original wording about access and any restrictions.';
    return `<section class="pathDiff" id="supportFinding"><h2>${title}</h2>
      ${message?'<p>'+message+'</p>':''}${changed?'<p>Compare '+changed+' with the original notice.</p>':''}
      <p class="pathHold"><b>Hold for review.</b> Verify the equipment, assistance and restrictions with the operator.</p></section>`;
 };
 const entryPhrases=(body,rows)=>{
    const chars=Array.from(body);
    const spans=rows.map(r=>r.cue);
    const sentences=new Map(rows.map(r=>[r.context.join(),r.context]));
    return [...sentences.values()].map(([start,end])=>{
       let at=start,line='';
       for(const [a,b] of spans){
          if(a<at||b>end)continue;
          line+=esc(chars.slice(at,a).join(''))+`<mark>${esc(chars.slice(a,b).join(''))}</mark>`;
          at=b;
       }
       return `<p>${line}${esc(chars.slice(at,end).join(''))}</p>`;
    }).join('');
 };
 const unresolvedEntries=(data,notice,draft)=>{
    if(!data?.notice.length&&!data?.draft.length)return '';
    const evidence=(label,body,rows)=>rows.length?`<h3>${label}</h3>${entryPhrases(body,rows)}`:'';
    return `<section class="entryReview" id="entryFinding">
       <b>Match the starting points by hand</b>
       <p>These passages mention different ways in. Check which lift belongs to each before sharing the draft.</p>
       ${evidence('Notice',notice,data.notice)}${evidence('Draft',draft,data.draft)}
       <strong>Hold for review.</strong> The reader could not verify these assignments.</section>`;
 };
 const approachTable=check=>{
    const ids=row=>row.length?row.map(k=>`<b>Lift ${esc(k)}</b>`).join(' · '):'Unclear';
    const rows=check.rows.map(r=>{
       const changed=JSON.stringify(r.source)!==JSON.stringify(r.draft);
       const label=!r.draft.length?'No match':changed?'Changed':'Same';
       return `<tr><th scope="row">${esc(r.label)}</th><td>${ids(r.source)}</td>
          <td>${ids(r.draft)}</td><td><span class="routeTag ${changed?'altered':''}">${label}</span></td></tr>`;
    }).join('');
    return `<table class="arrivalTable" aria-label="Lift assignments by starting point">
       <thead><tr><th scope="col">Starting point</th><th scope="col">Notice</th><th scope="col">Draft</th><th scope="col">Result</th></tr></thead>
       <tbody>${rows}</tbody></table>`;
 };
 const arrivalMessage=check=>({
    changed:['The draft switches the lifts','Restore the lift assigned to each starting point.'],
    missing:['Check the missing starting points','A list of lifts alone cannot tell riders which one to take.'],
    uncertain:['Compare each starting point by hand','The labels are ambiguous or changed. Check both versions against the source.'],
    matched:['The starting points still match','Check the rest of the wording, access conditions and service status separately.']
 })[check.status];
 const example=$('#arrivalDemo');
 let arrivalData;
 function previewArrival(index){
    const sample=arrivalData.drafts[index], check=sample.check;
    const [title,why]=arrivalMessage(check);
    const line=body=>esc(body).replace(/\blift (\d+)\b/gi,'<strong>lift $1</strong>');
    const fix=index===3;
    const detail=index===0?'A rider at the tram stop would be sent to lift 21. The notice assigns that lift to the car park.':
       index===2?'The lines changed order. Each starting point still leads to the same lift.':
       fix?'Both instructions now match the original. An editor still needs to confirm the notice is current.':why;
    for(const button of $('#arrivalOptions').children){
       button.setAttribute('aria-pressed',String(Number(button.dataset.edit)===index));
    }
    $('#arrivalResult').innerHTML=`<div class="arrivalPair"><div><h3>Original notice</h3><p>${line(arrivalData.source)}</p></div>
       <div><h3>${fix?'Restored draft':'Bulletin draft'}</h3><p>${line(sample.text)}</p></div></div>
       <div class="arrivalCompare"><span>Number check</span><strong>${check.same_ids?'Same lift IDs':'Different lift IDs'}</strong></div>
       <div class="arrivalDecision ${check.status==='matched'?'retained':''}">
         <h3>${fix?'The original assignments are restored':title}</h3><p>${detail}</p>
       </div>${approachTable(check)}
       <div class="arrivalAction"><p><b>Hold for review.</b> Confirm with the operator before sharing.</p>
         <button class="primary" id="arrivalRepair">${fix?'Replay swap':'Restore wording'}</button></div>`;
    $('#arrivalRepair').onclick=()=>{
       previewArrival(fix?0:3);
       $('#arrivalRepair').focus({preventScroll:true});
    };
 }
 async function startArrival(){
    stop();
    if($('#guide').open)$('#guide').close();
    $('#arrivalResult').textContent='Loading the comparison…';
    $('#arrivalOptions').replaceChildren();
    const evidence=$('#arrivalEvidence');
    evidence.hidden=true;
    evidence.open=false;
    example.showModal();
    example.scrollTop=0;
    try{
       arrivalData=(studyData || await dataset('research')).arrival_demo;
       if(arrivalData.drafts.some(d=>!d.hold))throw Error('Missing editorial hold');
       const scores=arrivalData.scores, total=group=>Object.values(group).reduce((a,b)=>a+b,0);
       $('#arrivalOptions').innerHTML=['Swap lifts','Remove labels','Reorder lines'].map((t,i)=>
          `<button type="button" data-edit="${i}">${t}</button>`).join('');
       for(const button of $('#arrivalOptions').children)button.onclick=()=>previewArrival(Number(button.dataset.edit));
       evidence.querySelector('p').textContent=`All ${scores.id_sets_equal} fictional drafts kept the same lift numbers. The reader flagged all ${total(scores.changes)} swaps or omissions and recognized all ${total(scores.preserved)} preserved assignments. These edits use ${scores.patterns} patterns with three number pairs each. This tests the comparison only. No time savings or live route checks were measured.`;
       const para=arrivalData.paragraph;
       $('#arrivalLimit').innerHTML=`<div class="entryReview"><b>Try the same problem in a paragraph</b>
          ${entryPhrases(para.text,para.hints)}
          <strong>Check by hand.</strong> The reader can mark possible starting points here. It cannot verify the assignments.</div>
          <p>On ten new publishers, six suggested IDs were correct and one was missed. The reader missed all five access conditions. Only one publisher was a transit operator, and its notice named no replacement ID.</p>`;
       evidence.hidden=false;
       previewArrival(0);
    }catch{
       $('#arrivalResult').textContent='This comparison is unavailable. Check the original assignments manually.';
    }
 }
 $('#tryArrival').onclick=startArrival;
 document.addEventListener('click',e=>{if(e.target.closest('#openArrival'))startArrival()});
 const proseFinding=(c,text,draft)=>{
    const priority=c.blocked.length||c.disputed.length||c.contrary.length||c.staff?.length||c.goods?.length||
        c.reversed_status.length||c.changed_outage||c.changed_cautions.length||c.audiences||c.places;
    if(c.approaches&&!priority&&c.approaches.same_ids){
       const [title,why]=arrivalMessage(c.approaches);
       const table=c.approaches.status==='uncertain'?'':approachTable(c.approaches);
       return `<section class="pathDiff" id="proseFinding"><h2>${title}</h2><p>${why}</p>
          ${table}<p class="pathHold"><b>Hold for review.</b> Confirm the instructions with the operator before sharing.</p></section>`;
    }
    if(c.assignment&&!priority&&!c.qualifier?.omitted?.length)return assignmentFinding(c.assignment,text,draft);
    const ids=items=>items.map(esc).join(', ')||'Unclear';
    const name=items=>(items.length===1?'lift ':'lifts ')+ids(items);
    const loc=c.places;
    const moved=loc&&JSON.stringify(loc.source)!==JSON.stringify(loc.draft);
    const [title,why]=c.blocked.length?
      ['Check '+name(c.blocked)+' in the draft','The draft recommends a lift the notice lists as unavailable.']:
      c.disputed.length?['Conflicting instructions','The same passage recommends and rules out '+name(c.disputed)+'.']:
      c.staff?.length?['Check staff access to '+name(c.staff),'The draft uses a lift named for staff or contractors. Confirm passenger access with the operator.']:
      c.goods?.length?['Check deliveries via '+name(c.goods),'The draft uses a lift named for moving goods. Confirm passenger access with the operator.']:
      c.contrary.length?['Check the restriction on '+name(c.contrary),'A warning, work notice or goods instruction calls the passenger recommendation into question.']:
      c.reversed_status.length?['Check '+name(c.reversed_status),'The draft lists a recommended lift as unavailable.']:
      c.audiences?['The draft changes who uses each lift','Check the lift assigned to each passenger group. The table shows the changed assignments.']:
      c.offer_check==='unlisted'?['The notice does not offer this choice','Compare the draft with the listed alternatives before forwarding it.']:
      c.offer_check==='listed'?['The draft names a listed option','Check the full list below. The operator still needs to confirm access and availability.']:
      c.offer_check==='missing_place'?['The draft drops the location','Restore the distinguishing place so the editor can check which lift the notice means.']:
      c.offer_check==='same_place'?['The draft keeps the location','The wording points to the same side. Confirm the full direction with the operator.']:
      moved&&loc.source.length&&loc.draft.length?['The draft moves the lift','Check where passengers enter the lift. A walking destination can be a different platform.']:
      moved?['Verify the lift location','One passage lacks a matching lift location. Check the original directions before adding or dropping a place.']:
      loc?.omitted.length?['Check the missing access condition','The lift location matches. The draft appears to drop a restriction on who can use it or when.']:
      c.status==='changed'?['The lift numbers changed','Check which lift is out of service and which one passengers should use.']:
      c.qualifier?.omitted?.length?['Check the missing condition','Both passages name '+name(c.qualifier.omitted)+'. The draft appears to drop a restriction on its use.']:
      c.changed_cautions.length?['Check the restrictions','The warnings, work details or goods instructions differ. Read both passages before using the draft.']:
      c.qualifier?.different?['The condition may have changed','Check who can use the lift and when. A change in wording can change access.']:
      loc?['Verify the replacement with the operator','The lift location matches. Confirm the full directions and access conditions.']:
      c.qualifier&&c.status==='same'?['The draft keeps the condition','The lift numbers and conditional wording match. Confirm that the restriction still applies.']:
      c.status==='same'?['The lift IDs match','Check the destination, order and any restrictions separately.']:
      c.source_affected.length>1&&!c.source.length&&!c.draft.length?
      ['Verify the replacement with the operator','No replacement ID was identified in either passage. Check which lift passengers should use before sharing the draft.']:
      ['Compare the wording manually','A lift number is unclear, or an instruction needs more context.'];
    const row=(label,left,right,differs=JSON.stringify(left)!==JSON.stringify(right))=>{
       return `<tr class="${differs?'changed':''}"><th scope="row">${esc(label)}</th><td>${ids(left)}</td><td>${ids(right)}${differs?'<small>Check</small>':''}</td></tr>`;
    };
    const heading=c.audiences?'Passengers':loc?'Lift detail':'Lift role';
    const affected=(!c.audiences&&!loc)||c.source_affected.length||c.draft_affected.length?
      row('Unavailable',c.source_affected,c.draft_affected):'';
    const alternatives=c.audiences?c.audiences.map(a=>row(a.label[0].toUpperCase()+a.label.slice(1),[a.source],[a.draft])).join(''):
      loc&&!c.source.length&&!c.draft.length?'':row('Use instead',c.source,c.draft);
    return `<section class="pathDiff" id="proseFinding"><h2>${title}</h2><p>${why}</p>
        <table aria-label="${c.audiences?'Lift by passenger group':loc?'Lift locations and IDs':'Lift IDs by role'}"><thead><tr><th scope="col">${heading}</th><th scope="col">Notice</th><th scope="col">Draft</th></tr></thead>
        <tbody>${affected}${alternatives}${loc?row('Lift location',loc.source_print,loc.draft_print,moved):''}</tbody></table>
        <p class="pathHold"><b>Hold for review.</b> Confirm the instructions with the operator before sharing.</p></section>`;
 };
 const stepFinding=(steps,c)=>{
    const movement=s=>s==='up'?'↑ Up':'↓ Down';
    const line=values=>values.map((s,i)=>`<span class="${c?.first===i+1?'atChange':''}">${movement(s)}</span>`).join('');
    if(steps.manual||c?.status==='manual')return '<section id="stepFinding" class="pathDiff"><h2>Check the instructions manually</h2><p>A step is unclear, missing or conditional. Compare one journey at a time. Check warnings and any other lifts mentioned.</p></section>';
    const title=!c?'Read the lift steps in order':c.first?'Check lift step '+c.first:
      c.status==='platforms'?'The platform references changed':'The up and down steps match';
    const lead=!c?'Each movement below comes from an explicit instruction.':
      c.first?(c.draft.length===c.source.length?'The movement first differs at this step.':
        'The notice has '+c.source.length+' movements. The draft has '+c.draft.length+'. Check the first difference and everything after it.'):
      c.status==='platforms'?'The movements match. Check which platforms the draft names.':'These movements alone cannot establish the route.';
    const platforms=values=>values.map(esc).join(', ')||'None found';
    const examples=c?.status==='platforms'?`<p><b>Platform references</b> · Notice ${platforms(c.source_platforms)} · Draft ${platforms(c.draft_platforms)}</p>`:'';
    return `<section class="pathDiff" id="stepFinding"><h2>${title}</h2><p>${lead}</p>
        <div class="stepStrip"><b>Notice</b><div>${line(steps.moves.map(x=>x.move))}</div></div>
        ${c?`<div class="stepStrip"><b>Draft</b><div>${line(c.draft)}</div></div>`:''}
        ${examples}<p class="pathHold"><b>Hold for review.</b> Compare one journey at a time. Check the boarding point, destination and access conditions. Platform numbers do not identify lifts.</p></section>`;
 };
 const groupProof=p=>`<section id="groupProof" class="reviewEvidence" aria-labelledby="groupTitle">
    <h3 id="groupTitle">Which drafts get a specific warning?</h3>
    <p>Scripted drafts from ${esc(p.notices)} archived Sound Transit notices · Retest</p>
    <table aria-label="Warnings on proposed lift numbers"><thead><tr><th scope="col">Method</th><th scope="col">Conflicts caught</th><th scope="col">False alarms</th></tr></thead><tbody>
      ${[['Flag every ID',[p.conflicts,p.controls]],['Previous reader',p.previous],['Detour Loop',p.revised]].map(([name,[hits,falseFlags]])=>`<tr><th scope="row">${name}</th><td>${esc(hits)} / ${esc(p.conflicts)}</td><td>${esc(falseFlags)} / ${esc(p.controls)}</td></tr>`).join('')}
    </tbody></table>
    <p><b>${esc(p.revised[0]-p.previous[0])} more conflicts identified.</b> The editor sees which lift to question.</p>
    <details><summary>How we counted warnings</summary>
    <p>We tried each affected lift as a substitute, then tried each recommended lift. Only a warning naming the affected lift counted. A generic request to reread the notice earned no credit.</p>
    <p>All ${esc(p.controls)} recommended IDs came from one notice. The example above is invented. These checks do not measure staff time or confirm that any lift works.</p></details></section>`;
 const proofNote=p=>p.kind==='lists'?groupProof(p):p.kind==='instructions'?`<section id="instructionProof" class="reviewEvidence"><h3>Which changes need an editor’s attention?</h3>
    <p>Scripted edits to 35 archived Boston notices · Retest</p>
    <table aria-label="Controlled edit results"><thead><tr><th>Method</th><th>Errors caught</th><th>False alarms</th></tr></thead><tbody>
      ${[['Number order',p.sequence],['Detour Loop',p.desk]].map(([name,d])=>`<tr><th scope="row">${name}</th><td>${esc(d.change_flagged||0)} / ${esc(d.change)}</td><td>${esc(d.control_flagged||0)} / ${esc(d.control)}</td></tr>`).join('')}
    </tbody></table>
    <details><summary>What counts as a false alarm?</summary><p>A valid draft triggered a discrepancy. Moving a complete boarding paragraph is fine if it keeps its instructions. One ambiguous edit was set aside. All drafts still need editorial review.</p></details>
    <button class="link" id="tryGroup">Try a notice with two closed lifts →</button></section>`:
    `<section id="proseProof"><h3>Would a number search catch this?</h3>
    <p>We swapped lift roles in copies of ${esc(p.n)} Boston notices. Checking the printed numbers caught <b>${esc(p.printed)}</b>. Checking the instructions caught <b>${esc(p.caught)}</b>.</p>
    <details><summary>How we tested the drafts</summary>
    <p>We edited copies. Every swap kept the same numbers. The previous reader also distinguished ${esc(p.previous)} swaps. The new comparison shows the editor exactly what changed.</p>
    <p>In a separate test, we changed “elevator” to “lift” and “unavailable” to “out of service.” Both roles still matched in ${esc(p.matching)} of ${esc(p.n)} drafts. These tests use familiar wording from one operator.</p></details>
    <button class="link" id="tryDirections">Try a harder swap with matching lift IDs →</button></section>`;
 const periodDate=(spans,chars)=>{
    if(!spans.length)return 'During work · exact dates unconfirmed';
    const printed=chars.slice(spans[0][0],spans[spans.length-1][1]).join('');
    // Keep unfamiliar calendars and separators exactly as printed. No date arithmetic.
    const parts=printed.split(/\s*(?:至|到)\s*/);
    const parsed=parts.map(p=>p.match(/^(?:(20\d\d)年)?(\d{1,2})月(\d{1,2})日$/));
    if(parts.length!==spans.length||parsed.some(d=>!d)||!parsed[0][1])return esc(printed);
    const months='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
    return parsed.map(([,year,month,day])=>`${+day} ${months[+month-1]}${year?' '+year:''}`).join(' to ');
 };
 const periodPanel=(periods,chars)=>{
    const ids=[...new Set(periods.flatMap(w=>[w.use,w.closed]))];
    return `<section id="workPeriods" aria-label="Work periods">
      <label class="picker">Trace a lift across dates
        <select id="traceLift">${ids.map(id=>`<option value="${esc(id)}">Lift ${esc(id)}</option>`).join('')}</select>
      </label>
      ${periods.map(w=>`<div class="periodRow">
        <strong>${periodDate(w.date_spans,chars)}</strong>
        <div><span class="traceRole"></span><span class="otherRole"></span></div>
      </div>`).join('')}
      <p class="mini">Hold for a date check. Verify the draft’s dates and the latest notice before copying a lift number.</p>
    </section>`;
 };
 // A visual cross-check only. Never feed unclassified numbers back as IDs.
 const reviewNumbers=(text,draft,marks)=>{
    if(!/[\p{Script=Han}\p{Script=Hangul}\p{Script=Katakana}\p{Script=Hiragana}]/u.test(text+(draft||'')))return '';
    const chars=Array.from(text);
    const covered=new Set();
    for(const {span:[a,b],id} of marks){
       if(id!=null)for(let i=a;i<b;i++)covered.add(i);
    }
    const unmarked=[];
    for(let i=0;i<chars.length;){
       if(!/\p{Nd}/u.test(chars[i])){i++;continue;}
       const start=i;
       while(i<chars.length&&/\p{Nd}/u.test(chars[i]))i++;
       if(!chars.slice(start,i).some((_,j)=>!covered.has(start+j)))continue;
       const left=Math.max(0,start-16),right=Math.min(chars.length,i+16);
       unmarked.push(`<li>${left?'…':''}${esc(chars.slice(left,start).join(''))}<strong>${esc(chars.slice(start,i).join(''))}</strong>${esc(chars.slice(i,right).join(''))}${right<chars.length?'…':''}</li>`);
    }
    return `<section id="manualNumberReview">
      <b>Verify the numbers in the original language</b>
      <p>The reader can miss lift numbers in lists and mistake delivery instructions for passenger directions. Check access rules, dates and locations before sharing.</p>
      ${unmarked.length?`<details><summary>Check numbers without an ID label (${unmarked.length})</summary>
       <p>These may include floors, times and exits. Read each line in context.</p>
       <ul>${unmarked.join('')}</ul></details>`:''}</section>`;
 };
 const workFinding=(flags,source,draft)=>{
    const messages=[];
    for(const [side,label,body] of [['notice','Notice',source],['draft','Draft',draft]]){
       const chars=Array.from(body||'');
       for(const item of flags?.[side]||[]){
          const cue=chars.slice(...item.context).join('').trim();
          const explanation=item.reason==='sign'?'This code appears on a sign. Check whether it identifies equipment.':
            item.reason==='work'?'Work is mentioned for this lift. Check the dates.':
            'This step appears in delivery instructions. Check passenger access.';
          messages.push('<p><b>'+label+(item.reason==='sign'?' · Code ':' · Lift ')+esc(item.id)+'</b> — '+esc(cue)+'<br>'+explanation+'</p>');
       }
    }
    return messages.length?'<section class="exitFinding" id="workFinding"><b>Hold for review before copying these IDs</b>'+
      messages.join('')+'<p>These IDs are withheld from the suggestions for that passage. Confirm their use with the operator.</p></section>':'';
 };
 const draw=(text,output,proof,draft='')=>{
    const chars=Array.from(text);
    const periods=output.work_windows||[];
    let at=0, html='';
    for(const {span:[a,b],role} of output.marks){
       if(a<at||b>chars.length)continue;
       html+=esc(chars.slice(at,a).join(''))+`<mark class="${esc(role)}">${esc(chars.slice(a,b).join(''))}</mark>`;
       at=b;
    }
    const warnings=output.marks.filter(m=>m.role==='warning').map(m=>m.id);
    const map=output.marks.filter(m=>m.role==='map').map(m=>m.id);
    const described=output.marks.some(m=>m.role==='location');
    const title=output.staff?.length?'Check who can use the lift':output.goods?.length?'Separate goods and passenger use':output.copied?.maintenance?.length?'Check the lift named in the work notice':output.copied?.affected?.length?'Check the unavailable lift in the draft':output.conflicts.length?'Check the same lift in both fields':output.paths?.length?'Check the lifts for each direction':output.conditions?.length?'Check access conditions':output.suggested.length?'Check the suggested IDs':described?'A lift is described without an ID':'No recommendation identified';
    const unnamed=(output.purpose_limits||[]).filter(p=>!p.ids.length);
    const result=$('#noticeResult');
    const qualified=output.qualified||[];
    const separateConditions=output.conditions?.filter(([a,b])=>![...periods,...qualified].some(w=>w.span[0]===a&&w.span[1]===b));
    const snippets=spans=>[...new Set(spans.map(([a,b])=>chars.slice(a,b).join('').trim()))]
      .map(s=>`<p>${esc(s)}</p>`).join('');
    const literal=span=>esc(chars.slice(...span).join(''));
    const advice=(output.advice||[]).map(hit=>{
       const verify=hit.reason==='signal'?'Preserve the instruction for signalling the driver.':
         hit.reason==='secure'?'Verify the wheelchair securement instruction.':
         hit.reason==='arrival'?'Preserve when the passenger is asked to arrive.':
         hit.reason==='boarding'?'Check who must assist with boarding.':
         hit.reason==='route'?'Check who the travel recommendation applies to.':
         hit.reason==='mobility'?'Check the boarding requirement and who it applies to.':
         hit.reason==='seating'?'Keep the assigned seating with the passenger group.':
         hit.reason==='capacity'?'Check the weight limit and whether it includes the passenger.':
         hit.reason==='entrance'?'Keep the entrance and the passenger group together.':
         hit.reason==='transfer'?'Check who must be able to transfer or walk.':
         hit.reason==='boarding_limit'?'Check the boarding restriction and which equipment it covers.':
         hit.reason==='barrier'?'Keep the access restriction and the place it applies to.':
         hit.reason==='dimension'?'Verify the wheelchair measurements and limits.':
         hit.reason==='power'?'Check which types of wheelchair can board.':
         hit.reason==='entry'?'Preserve who has priority and when.':
         hit.reason==='escort'?'Keep the requirement for an accompanying person.':
         'Check whether advance notice is required or preferred.';
       return `<div><b>${hit.adjacent?'Read both sentences together':'Keep the passenger and the action together'}</b>
         <p><span>${literal(hit.audience)}</span> → <span>${literal(hit.action)}</span></p><p>${verify}</p></div>`;
    }).join('');
    const checks=(output.substitute_check?.length?'<section class="exitFinding" id="substituteAlert">'+
      '<b>Hold the proposed substitute</b>'+snippets(output.substitute_check.map(q=>q.span))+
      '<p>The same instruction mentions restricted use. Ask the operator who may ride, which floors it serves and when the exception applies.</p></section>':'')+
      workFinding(output.review_only,text,draft)+
      (output.prose?.phase_check?.changed?'<section class="exitFinding" id="phaseMismatch"><b>Hold the draft · check the dates</b><p>A closure, replacement or work period differs. Check which lift belongs to each period before copying these instructions.</p></section>':'')+
      (output.overlapping_lifts?.length?'<section class="exitFinding" id="phaseOverlap"><b>Check overlapping dates</b><p>A suggested lift also has work listed on overlapping days. Confirm the timing for '+output.overlapping_lifts.map(esc).join(', ')+'.</p></section>':'')+
      (periods.length?periodPanel(periods,chars):'')+
      unresolvedEntries(output.entry_review,text,draft)+
      (output.directions?compareDirections(output.directions):'')+
      (output.prose?proseFinding(output.prose,text,draft):'')+
      (output.support?.length?supportFinding(output):'')+
      (output.steps?stepFinding(output.steps,output.movements):'');
    const bounds=(output.access_points?.length&&!output.prose?.places?`<section class="exitFinding" id="accessFinding">
       <b>Lift location to verify</b>${snippets(output.access_points.map(q=>q.place))}
       <p>Keep this place separate from lift IDs and onward destinations.</p></section>`:'')+
       (advice?`<section class="exitFinding" id="adviceFinding">${advice}</section>`:'')+
       (output.passenger_cue?`<section class="exitFinding" id="passengerCue">
       <b>Optional check · passenger wording</b>
       <p>Look near “${literal(output.passenger_cue)}” for booking, boarding or assistance instructions. This mention alone may just describe a facility.</p>
       </section>`:'')+
       (qualified.length?`<section class="exitFinding" id="conditionFinding">
       <b>${output.prose?'Condition in the source':'Conditional instruction · hold for review'}</b>
       ${snippets(qualified.map(q=>q.span))}
       </section>`:'')+
       (output.availability?.length?`<section class="exitFinding" id="availabilityFinding">
       <b>Availability described · check floors and dates</b>${snippets(output.availability.map(q=>q.context))}
       <p>These details alone do not authorize a detour.</p></section>`:'')+
      (output.lift_ranges?.length?`<section class="exitFinding" id="liftRanges">
       <b>Keep the lift range together</b>
       ${output.lift_ranges.map(g=>`<p>${g.staggered?'Successive work · check each date':g.role==='affected'?'Closure':g.role==='available'?'Reported operating':'Passenger direction'} · ${literal(g.span)}</p>`).join('')}
       <p>Only the endpoints are printed. Verify any lift between them before reusing a direction.</p>
       ${output.range_conflicts?.length?`<p>Conflicting direction in the source. Check lift ${output.range_conflicts.map(esc).join(', ')} before copying.</p>`:''}
       ${output.prose?.inside_range?.length?`<p>Hold the draft. Check lift ${output.prose.inside_range.map(esc).join(', ')} against the closure range.</p>`:''}
       </section>`:'')+
      (output.partial_service?.length?`<section class="exitFinding" id="partialService">
       <b>Reduced service · check the work period</b>
       ${output.partial_service.map(g=>`<p>${esc(g.ids.join(', '))} · ${g.running} of ${g.ids.length} in service.
       ${g.rotating?'The lifts take turns. Verify which lift is affected on each date.':'The count alone does not identify which lift is available.'}</p>`).join('')}
       ${snippets(output.partial_service.filter(g=>g.rotation_span).map(g=>g.rotation_span))}
       </section>`:'')+
      (output.status_limits?.length?`<section class="exitFinding" id="statusScope">
       <b>Verify the restriction before naming a closed lift</b>${snippets(output.status_limits)}</section>`:'');
    result.innerHTML=`${reviewNumbers(text,draft,output.marks)}${checks||bounds?checks+bounds+'<span class="sourceLabel">Original notice</span>':`<h2>${title}</h2>`}<p class="original">${html}${esc(chars.slice(at).join(''))}</p>
      ${output.conflicts.length?`<p><b>Affected and suggested</b> · ${esc(output.conflicts.join(', '))}. Hold for verification.</p>`:''}
      ${output.affected?.length&&!output.conflicts.length&&!output.prose?`<p><b>${output.partial_service?.length?'Affected during the works':output.lift_ranges?.some(g=>g.role==='affected')?'Printed closure endpoints and other affected IDs':'Reported unavailable in this text'}</b> · ${output.affected.map(esc).join(', ')}</p>`:''}
     ${output.staff?.length?`<p><b>Staff or contractors</b> · ${output.staff.map(esc).join(', ')}. Confirm who can use this lift.</p>`:''}
     ${output.goods?.length?`<p><b>Named for moving goods</b> · ${output.goods.map(esc).join(', ')}. This instruction does not establish passenger access.</p>`:''}
     ${unnamed.length?`<section class="exitFinding"><b>Check passenger access before copying this instruction</b>${snippets(unnamed.map(p=>p.span))}</section>`:''}
     ${output.maintenance?.length?`<p><b>Named in the work notice</b> · ${esc(output.maintenance.join(', '))}. ${output.maintenance.some(id=>output.suggested.includes(id))?'This ID also appears in a recommendation. Hold for verification.':'Verify the work dates and the alternative separately.'}</p>`:''}
     ${output.spacing_repaired?'<p class="mini">The reader treated a damaged space as whitespace. Check the original numbers above.</p>':''}
     ${described&&!output.prose?.places?'<p><b>Check which lift this means.</b> The highlighted description needs a station record or confirmation from the operator.</p>':''}
      ${map.length?`<p><b>Map labels to verify</b> · ${map.map(esc).join(', ')}. These share the location named in the notice.</p>`:''}
      ${output.places?.length?`<p><b>Places in the directions</b> · ${output.places.map(x=>(x.kind==='exit'?'Exit ':'')+esc(x.key)).join(', ')}</p>`:''}
      ${output.update?'<p><b>Restoration wording found.</b> Check whether an update supersedes the earlier direction.</p>':''}
      ${output.tracks?.length?`<p><b>Track references to verify</b> · ${output.tracks.map(x=>'Lift '+esc(x.id)+' and track '+esc(x.track)).join(', ')}. These are location clues only.</p>`:''}
      ${output.paths?.length&&!output.directions?`<div class="directions"><b>Keep each direction separate</b>
        ${output.paths.map(p=>`<div><span>Toward ${esc(p.direction)}</span><strong>${p.ids.map(esc).join(' → ')}</strong></div>`).join('')}
        <p class="mini">Arrows show the order printed in this notice. Verify each step before copying it.</p></div>`:''}
      ${separateConditions?.length?`<div class="exitFinding"><b>${output.assisted?.length?'Staff assistance indicated for '+output.assisted.map(esc).join(', '):'Check access conditions'}</b>
        <p>Hold for verification. Keep eligibility and contact instructions with the draft.</p>
        <details><summary>Read the conditions in the original</summary>${separateConditions.map(([a,b])=>`<p>${esc(chars.slice(a,b).join('').trim())}</p>`).join('')}</details></div>`:''}
      ${output.copied?`<p class="exitFinding" id="liftFinding"><b>Lift ID check</b> · ${periods.length&&!output.copied.extra?.length&&!output.copied.affected?.length&&!output.copied.goods?.length&&!output.copied.staff?.length&&!output.copied.maintenance?.length?'Hold for verification. Check the ID for the intended date.':copyVerdict(output.copied)}</p>`:''}
      ${output.comparison?`<p class="exitFinding"><b>Exit check</b> · ${exitVerdict(output.comparison)}</p>`:''}
      ${warnings.length?`<p><b>Explicit warnings</b> · ${esc(warnings.join(', '))}</p>`:''}
      ${periods.length||output.paths?.length||output.prose?'':`<p><b>${qualified.length?'Check conditions before using these IDs':described?'Suggested IDs':'Suggested by the text'}</b> · ${esc(output.suggested.join(', ')||'None detected')}</p>`}
      ${proof?proofNote(proof):'<p class="mini">Confirm passenger use, registration and hours in the source. A matching number can also refer to freight or staff access.</p>'}`;
    if(periods.length){
       const picker=$('#traceLift');
       picker.onchange=()=>result.querySelectorAll('.traceRole').forEach((el,i)=>{
          const w=periods[i], id=picker.value;
          const role=w.closed===id?(w.use===id?'conflict':'affected'):w.use===id?'suggested':'not named here';
          el.dataset.role=role;
          el.textContent=`Lift ${id} · ${role}`;
          el.nextElementSibling.textContent=[
             w.closed!==id?`Lift ${w.closed} affected`:'',
             w.use!==id?`Lift ${w.use} suggested`:''
          ].filter(Boolean).join(' · ');
       });
       picker.onchange();
    }
 };
 panel.ontoggle=async()=>{
    if(!panel.open||$('#noticeChoice'))return;
    try{
       const entries=(studyData || await dataset('research')).reader_examples;
       const local=!recording && ['127.0.0.1','localhost'].includes(location.hostname);
       dest.innerHTML=`<div class="iReaderGrid"><div><label class="picker"><span class="upper">Invented example</span><select id="noticeChoice">${entries.map((e,i)=>`<option value="${i}">${esc(e.name)}</option>`).join('')}</select></label>
       <div id="draftPicker" hidden><label class="picker"><span class="upper">Compare a draft</span><select id="draftVariant"></select></label>
       ${local?'':'<details id="draftOriginal" hidden><summary>Read the draft</summary><p id="draftPreview"></p></details>'}</div>
       ${local?'<label class="mini">Source notice<textarea id="noticeText" rows="3" maxlength="1600"></textarea></label><label class="mini">Draft wording to compare (optional)<textarea id="noticeDraft" rows="3" maxlength="1600" placeholder="Paste the proposed bulletin here."></textarea></label><label class="mini">Separate lift ID check (optional)<input id="liftDraft" maxlength="160" placeholder="02, 07 or none" autocomplete="off"></label><button class="primary" id="noticeRead">Check wording</button>':''}
       <p class="mini">${local?'Checked by the Python reader on this computer. Use public text. Nothing is saved.':'Saved local model readings. Run the Python desk on your computer to check new text.'}</p>
       </div><div id="noticeResult" role="status" aria-live="polite"></div></div>`;
       const choice=$('#noticeChoice');
       const picker=$('#draftPicker'),templates=$('#draftVariant');
       const showDraft=()=>{
          ticket++;
          edited=false;
          $('#tryCopy').textContent='Catch a lift swap';
          const entry=entries[+choice.value];
          const sample=entry.drafts?.[+templates.value];
          if(local){
             $('#noticeText').value=entry.text;
             $('#noticeDraft').value=sample?.text||'';
             $('#noticeText').rows=$('#noticeDraft').rows=entry.proof?.kind==='instructions'?5:3;
             $('#liftDraft').value='';
          }else{
             $('#draftPreview').textContent=sample?.text||'';
             $('#draftOriginal').hidden=!sample;
             $('#draftOriginal').open=!!sample?.reading;
          }
          draw(entry.text,sample?.reading || (sample?{...entry.result,directions:sample.comparison,movements:sample.movements}:entry.result),sample?.reading&&entry.proof,sample?.text);
          for(const [id,kind] of [['#tryDirections','instructions'],['#tryGroup','lists']]){
            const action=$(id);
            if(!action)continue;
            action.onclick=()=>{
             choice.value=String(entries.findIndex(e=>e.proof?.kind===kind));
             choice.onchange();
             panel.scrollIntoView({block:'start'});
             templates.focus({preventScroll:true});
            };
          }
       };
       templates.onchange=()=>{if(templates.value!=='custom'){templates.querySelector('option[value="custom"]')?.remove();showDraft()}};
       choice.onchange=()=>{
          const entry=entries[+choice.value];
          picker.hidden=!entry.drafts;
          templates.innerHTML='<option value="-1">Notice only</option>'+(entry.drafts||[]).map((d,i)=>`<option value="${i}">${esc(d.name)}</option>`).join('');
          templates.value=entry.drafts?'0':'-1';
          showDraft();
       };
       choice.onchange();
       openComparison();
       if(local){
          $('#liftDraft').oninput=$('#noticeDraft').oninput=$('#noticeText').oninput=()=>{
             ticket++;
             edited=true;
             $('#tryCopy').textContent='Resume my wording check';
             if(!picker.hidden){
                if(!templates.querySelector('option[value="custom"]'))templates.add(new Option('Edited text','custom'));
                templates.value='custom';
             }
             $('#noticeResult').textContent='Check the edited wording to see an updated reading.';
          };
          $('#noticeRead').onclick=async()=>{
             const text=$('#noticeText').value,draft=$('#noticeDraft').value,lifts=$('#liftDraft').value.trim(), id=++ticket;
             if(!text.trim()){$('#noticeResult').textContent='Enter one notice to check.';return}
             $('#noticeResult').textContent='Checking this notice…';
             try{
                const request={text};
                if(draft.trim())request.draft=draft;
                if(lifts)request.lift_ids=lifts.toLowerCase()==='none'?'':lifts;
                const r=await fetch('/api/notice',{method:'POST',headers:{'Content-Type':'application/json','X-Desk':'1'},body:JSON.stringify(request)});
                if(!r.ok){
                   if(r.status===400&&lifts&&ticket===id){$('#noticeResult').textContent='Enter simple lift IDs with digits, separated by commas, or type none.';return}
                   throw Error();
                }
                const data=await r.json();
                if(id===ticket)draw(text,data,undefined,draft);
             }catch{if(id===ticket)$('#noticeResult').textContent='Check unavailable. Review this text manually.'}
          };
       }
    }catch{dest.textContent='Saved examples are unavailable.'}
 };
})();
