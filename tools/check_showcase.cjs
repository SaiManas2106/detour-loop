// Run against the exact self-contained file a reviewer would receive.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const film=process.argv.includes('--with-film');
const published=process.argv.includes('--published');
const address='https://saimanas2106.github.io/detour-loop/demo/';
if(published&&film)throw Error('The older embedded tour is local only.');

// Exercise the actual tab order, including replacing a card while its control has focus.
async function keys(p){
  await p.locator('#walkTitle').waitFor();
  const press=key=>p.keyboard.press(key);
  const focused=selector=>p.evaluate(s=>document.activeElement.matches(s),selector);
  const tabTo=async selector=>{
    for(let n=0;n<16;n++){
      if(await focused(selector))return;
      await press('Tab');
    }
    assert.fail('Not reachable using Tab: '+selector);
  };
  const advance=async()=>{
    await tabTo('#walkNext');
    await press('Enter');
    assert.ok(await focused('#walkTitle'));
  };
  const card=p.locator('#walkCard');
  const image=card.getByRole('img');
  const status=p.locator('#walkAnnouncement');
  assert.match(await image.getAttribute('aria-label'),/965.*966.*points back to lift 965/);
  await tabTo('[data-pick="0"]');
  await press('Space');
  assert.ok(await focused('[data-pick="0"][aria-pressed="true"]'));
  assert.match(await status.textContent(),/status of lift 966 is unconfirmed/);
  await press('Tab');
  await press('Enter');
  assert.match(await status.textContent(),/points back to lift 965/);
  for(const action of ['Skipped search','Reused ranking']){
    await press('Tab');
    await press('Enter');
    assert.ok((await status.textContent()).includes(action));
    assert.ok(await focused('#walkCard button[aria-pressed=true]'));
  }
  await advance();
  assert.match(await image.getAttribute('aria-label'),/status of lift 2 is unconfirmed/);
  await tabTo('[data-pick="1"]');
  await press('Space');
  assert.match(await status.textContent(),/points back to lift 1/);
  await advance();
  await tabTo('#walkInput');
  assert.equal(await card.getByRole('textbox',{name:/Lift 402/}).count(),1);
  await press('Tab');
  await press('Enter');
  assert.match(await card.getByRole('status').innerText(),/One conflict remains/);
  await tabTo('#tryPlaces');
  await press('Enter');
  assert.ok(await focused('#walkTitle'));
  await tabTo('#placeExample');
  await tabTo('[data-place="omit"]');
  await press('Space');
  assert.ok(await focused('[data-place="omit"][aria-pressed=true]'));
  assert.match(await card.getByRole('status').innerText(),/Location missing/);
  await tabTo('#tryClosure');
  await press('Enter');
  await tabTo('[data-closure="1"]');
  await press('Space');
  assert.ok(await focused('[data-closure="1"][aria-pressed=true]'));
  assert.match(await card.getByRole('status').innerText(),/Replacement unverified/);
  await tabTo('#walkExplore');
  await press('Enter');
  await tabTo('#walkExplore');
  await press('Enter');
  assert.match(await card.getByRole('status').innerText(),/One conflict remains/);
  await advance();
  await tabTo('[data-pick="1"]');
  await press('Enter');
  assert.match(await status.textContent(),/courtyard lift/);
  await tabTo('#walkCard summary');
  await press('Space');
  assert.match(await card.innerText(),/11 times/);
  await tabTo('#tryDecision');
  await press('Enter');
  assert.ok(await focused('#decisionTitle'));
  await tabTo('[data-choice="2"]');
  await press('Space');
  assert.ok(await focused('#decisionResult'));
  await tabTo('#decisionThird');
  await press('Enter');
  assert.match(await status.textContent(),/Three lines.+A · Complete.+B · Complete/);
  await tabTo('#decisionBack');
  await press('Enter');
  assert.ok(await focused('#walkTitle'));
  await tabTo('#walkNext');
  await press('Enter');
  assert.ok(await focused('#outTitle'));
  await press('Tab');
  assert.ok(await focused('#outStation'));
  await press('Tab');
  await press('Space');
  assert.match(await p.locator('#outQueue').innerText(),/3 extra/);
  await press('Space');
  await tabTo('#outHeading');
  await press('Enter');
  await tabTo('#headingHold');
  await press('Space');
  assert.ok(await focused('#headingVerdict'));
  await tabTo('[data-fields="body"]');
  await press('Enter');
  assert.ok(await focused('[data-fields="body"][aria-pressed=true]'));
  assert.match(await p.locator('#headingRead').innerText(),/General hold/);
  await tabTo('#headingReset');
  await press('Space');
  assert.ok(await focused('#headingKeep'));
  await press('Enter');
  assert.ok(await focused('#headingVerdict'));
  await tabTo('#headingBack');
  await press('Enter');
  await tabTo('#outDesk');
  await press('Enter');
  await p.locator('#impactTitle:focus').waitFor();
  assert.ok(await focused('#impactTitle'));
}

async function outcomes(p,fit,width){
  const at=s=>p.locator(s);
  const metric=name=>at('[data-outcome="'+name+'"]');
  const queue=at('#outQueue');
  assert.match(await queue.innerText(),/12 of 12 relevant lines found/);
  assert.match(await queue.innerText(),/45% fewer lines/);
  assert.equal(await at('#outStation option').count(),6);
  await at('#outHeading').click();
  assert.match(p.url(),/#heading$/);
  for(const [id,wording] of [['Keep','Reconsider'],['Hold','Keep the hold']]){
    assert.doesNotMatch(await at('#walkOutcomes').innerText(),/maintenance|is closed|specific warnings/);
    await fit();
    await at('#heading'+id).click();
    assert.equal(await at('#headingVerdict:focus').count(),1);
    assert.ok((await at('#headingVerdict').innerText()).includes(wording));
    assert.match(await at('#headingStudy').innerText(),/110 Boston[\s\S]+51 passenger links[\s\S]+96 specific warnings/);
    for(const [key,action,warnings,links] of [['original','Same lift',100,51],['body','General hold',4,51],
        ['heading','No recommendation',97,0],['original','Same lift',100,51]]){
      await at('[data-fields="'+key+'"]').click();
      const read=await at('#headingRead').innerText();
      assert.equal(await at('[data-fields][aria-pressed="true"]').count(),1);
      assert.equal(read.includes('maintenance'),key!=='body');
      assert.equal(read.includes('shuttle'),key!=='heading');
      assert.ok(read.includes(action)&&read.includes(warnings+' of 121')&&read.includes(links+' of 51'));
      await fit();
    }
    await at('#headingReset').click();
    assert.equal(await at('#headingKeep:focus').count(),1);
  }
  await at('#headingBack').click();
  assert.match(p.url(),/#impact$/);
  await at('#outCopies').click();
  assert.match(p.url(),/#copy$/);
  assert.equal(await at('#outTitle:focus').count(),1);
  assert.match(await at('#copySummary').innerText(),/123 simulated edits and 86 unchanged/);
  const examples=[['716','719','716','Hold for review'],['101','804','101','Check the change'],
    ['858','858','858','Hold for review'],['716','719','719','Continue review']];
  for(const [i,values] of examples.entries()){
    await at('#copyExample').selectOption(String(i));
    assert.deepEqual(await at('.copyRow strong').allTextContents(),values.slice(0,3));
    assert.equal(await at('.copyAction strong').textContent(),values[3]);
    await fit();
  }
  await at('#copyBack').click();
  assert.match(p.url(),/#impact$/);
  await at('#outStrict').check();
  assert.match(await queue.innerText(),/9 of 9 relevant lines found · 3 extra/);
  await at('#outStation').selectOption('maverick');
  await at('#outQueue summary').click();
  assert.equal(await at('#outQueue li').count(),6);
  assert.match(await queue.innerText(),/Maverick · Extra question/);
  await fit();
  await at('#outStrict').uncheck();
  await at('#outStation').selectOption('all');
  await metric('languages').click();
  assert.match(p.url(),/#languages$/);
  assert.match(await at('#outCase').innerText(),/Hotel Hewitt Koshien/);
  assert.equal(await at('#outCase .outTable .outOk').count(),3);
  assert.equal(await at('#outLanguage option').count(),15);
  assert.equal(await at('#outPublisher option').count(),72);
  await at('#outCase summary').click();
  assert.match(await at('#outCase').innerText(),/128 → 226 of 268/);
  assert.match(await at('#outCase').innerText(),/33 of 43/);
  await fit();
  if(width===1366||width===320){
    let rows=0;
    for(const l of await at('#outLanguage option').all()){
      const code=await l.getAttribute('value');
      if(code==='all'||code==='rail')continue;
      await at('#outLanguage').selectOption(code);
      rows+=await at('#outPublisher option').count();
      assert.equal(await at('#outCase .outLesson').count(),1);
      assert.match(await at('#outCase .outSource').getAttribute('href'),/github\.com\/SaiManas2106\/detour-loop\/blob\/49792ae6e6e86afaf41ef3746a50963166af613e\/docs\/[a-z]+-sources\.md\?plain=1#L\d+$/);
      await fit();
    }
    assert.equal(rows,268);
  }
  await at('#outLanguage').selectOption('sv');
  assert.equal(await at('#outPublisher').inputValue(),'nordic/sjrail');
  assert.match(await at('#outCase').innerText(),/Sweden/i);
  await at('#outLanguage').selectOption('rail');
  assert.equal(await at('#outPublisher option').count(),8);
  await at('#outPublisher').selectOption('ranges/kvv');
  assert.match(await at('#outCase').innerText(),/no numbered replacement/);
  await fit();
  await at('#outLanguage').selectOption('all');
  assert.equal(await at('#outPublisher option').count(),268);
  await at('#outPublisher').selectOption('dated/linkage');
  assert.match(await at('#outCase').innerText(),/Changed · check/);
  await metric('performance').click();
  assert.match(p.url(),/#performance$/);
  const speed=at('#outSpeed');
  for(const fact of ['119.86 s','4.76 s','25.2×','478,764','479,383','619'])assert.ok((await speed.innerText()).includes(fact),fact);
  assert.equal(await at('#outTiming option').count(),7);
  await at('#outTiming').selectOption('0');
  assert.match(await speed.innerText(),/127.94 s/);
  await at('#outSpeed summary').click();
  await fit();
  await at('#outDesk').click();
  await at('#queueSummary').waitFor();
  await at('#backBrief').click();
  assert.equal(await at('#outTiming').inputValue(),'0');
  await at('#outTiming').selectOption('median');
  await metric('languages').click();
  assert.equal(await at('#outPublisher').inputValue(),'dated/linkage');
  await metric('impact').click();
}

async function decisions(p,fit,width){
  const at=s=>p.locator(s);
  await at('#tryDecision').click();
  assert.equal(new URL(p.url()).hash,'#decision');
  assert.equal(await at('#decisionCase option').count(),85);
  for(const [i,answer] of [2,1,0,0,3].entries()){
    assert.equal(await at('#decisionCase').inputValue(),String(i));
    assert.equal(await at('#decisionLists li').count(),4);
    assert.doesNotMatch(await at('#walkDecision').innerText(),/Pinecone|BM25|Required|Correct ·/);
    await at('[data-choice="'+answer+'"]').click();
    assert.match(await at('#decisionResult').innerText(),/^Correct/);
    assert.equal(await at('#decisionResult:focus').count(),1);
    assert.match(await at('#decisionLists').innerText(),/Pinecone/);
    if(i===2){
      await at('#decisionThird').click();
      assert.equal(await at('#decisionLists li').count(),6);
      assert.deepEqual(await at('.choiceCount').allTextContents(),['Complete','Complete']);
      await at('#decisionThird').click();
      assert.equal(await at('#decisionLists li').count(),4);
    }else if(i===3){
      assert.match(await at('#decisionReply').innerText(),/Ask the operator/);
      assert.equal(await at('#decisionThird').count(),0);
    }
    await at('#decisionAll summary').click();
    assert.equal(await at('#decisionAll li').count(),12);
    await at('#decisionReport summary').click();
    assert.match(await at('#decisionReport').innerText(),/112[\s\S]*27\/27/);
    await fit();
    if(i<4)await at('#decisionNext').click();
  }
  if(width===1366){
    // Exercise every question against an independent reconstruction of the displayed pairs.
    const tally=await p.evaluate(()=>{
      const sample=JSON.parse(document.querySelector('#recording').textContent).research.wide;
      const picker=()=>document.querySelector('#decisionCase');
      const queries=sample.filter(q=>['test','follow'].includes(q.split));
      const seen=new Set(), totals={test:[0,0,0,0],follow:[0,0,0,0]};
      const text=s=>document.querySelector(s).textContent;
      for(let i=0;i<85;i++){
        picker().value=String(i);
        picker().dispatchEvent(new Event('change'));
        const q=queries.find(caseData=>caseData.query===text('#decisionTitle'));
        if(!q||seen.has(q.id))throw Error('Missing or duplicated question '+i);
        seen.add(q.id);
        const pairs=[...document.querySelectorAll('.choicePair')].map(card=>
          [...card.querySelectorAll('li div')].map(div=>q.docs.find(d=>d.text===div.textContent).id));
        const complete=ids=>q.expected.length>0&&q.expected.every(id=>ids.includes(id));
        const choice=Number(complete(pairs[0]))+Number(complete(pairs[1]))*2;
        document.querySelector('[data-choice="'+choice+'"]').click();
        if(!text('#decisionResult').startsWith('Correct'))throw Error(q.id);
        const pine=[...document.querySelectorAll('.choiceHeading')].findIndex(x=>x.textContent.includes('Pinecone'));
        const equal=(a,b)=>a.join()===b.join();
        if(!equal(pairs[pine],q.docs.slice(0,2).map(d=>d.id))||!equal(pairs[1-pine],q.bm25))throw Error(q.id);
        const add=document.querySelector('#decisionThird');
        if(Boolean(add)!==pairs[0].some(id=>!pairs[1].includes(id)))throw Error('Third line '+q.id);
        totals[q.split][0]+=Number(complete(pairs[pine]));
        totals[q.split][1]+=Number(complete(pairs[1-pine]));
        if(add)add.click();
        const count=[...document.querySelectorAll('.choiceCount')].map(n=>Number(n.textContent==='Complete'));
        totals[q.split][2]+=count[pine];totals[q.split][3]+=count[1-pine];
      }
      return totals;
    });
    assert.deepEqual(tally,{test:[22,19,23,22],follow:[25,24,27,27]});
    await at('#decisionNext').click();
    assert.equal(await at('#decisionCase').inputValue(),'0');
    await at('[data-choice="0"]').click();
    assert.match(await at('#decisionResult').innerText(),/You chose neither/);
  }
  await at('#decisionBack').click();
  assert.equal(await at('#walkDecision').innerHTML(),'');
  assert.equal(new URL(p.url()).hash,'#evidence');
}

async function closures(p,width,fit){
  const at=s=>p.locator(s);
  await at('#tryClosure').click();
  assert.equal(new URL(p.url()).hash,'#closure');
  assert.equal(await at('#placeExample option').count(),24);
  assert.match(await at('.placeProof').innerText(),/24 of 24.*0 of 24/);
  const rows=JSON.parse(await at('#closureAudit').textContent()).rows;
  for(const i of width===1366 ? rows.keys() : [0,5,10,15,16,23]){
    const row=rows[i];
    await at('#placeExample').selectOption(String(i));
    assert.equal(await at('#placeOriginal').textContent(),row.text);
    assert.equal(await at('#placeOriginal').getAttribute('lang'),row.lang);
    assert.equal(await at('#placeOriginal mark').textContent(),row.unit);
    for(const [j,edit] of row.edits.entries()){
      await at('[data-closure="'+j+'"]').click();
      assert.equal(await at('[data-closure][aria-pressed=true]').getAttribute('data-closure'),String(j));
      assert.equal(await at('#placeDraft p').textContent(),edit.text);
      assert.equal(await at('#placeDraft mark').textContent(),edit.proposed);
      assert.deepEqual(edit.blocked,j===0?[row.unit]:[]);
      assert.equal(await at('#placeReview strong').textContent(),j===0?'This draft names the closed lift':'Replacement unverified');
      assert.ok((await at('#placeReview .walkResult p').textContent()).includes('lift '+row.unit));
      await fit();
    }
  }
  await at('#walkCard details summary').click();
  assert.match(await at('#walkCard details').innerText(),/0 of 24[\s\S]+24 of 24[\s\S]+48 drafts/);
  await fit();
  await at('#walkExplore').click();
  assert.equal(new URL(p.url()).hash,'#location');
}

async function places(p,width,fit){
  const at=s=>p.locator(s);
  await at('#tryPlaces').click();
  assert.equal(new URL(p.url()).hash,'#location');
  assert.equal(await at('#placeExample option').count(),14);
  assert.match(await at('.placeProof').innerText(),/28 of 28.*up from 2/);
  const rows=JSON.parse(await at('#locationAudit').textContent()).examples;
  for(const i of width===1366 ? rows.keys() : [0,4,7,10,13]){
    const row=rows[i];
    await at('#placeExample').selectOption(String(i));
    assert.equal(await at('#placeOriginal').textContent(),row.text);
    assert.equal(await at('#placeOriginal').getAttribute('lang'),row.lang);
    assert.equal(await at('#placeOriginal mark').textContent(),row.locations[0]);
    for(const [key,decision] of [['move','changed'],['omit','missing'],['keep','preserved']]){
      await at('[data-place="'+key+'"]').click();
      assert.equal(await at('[data-place][aria-pressed=true]').getAttribute('data-place'),key);
      assert.equal(await at('#placeDraft p').textContent(),row.drafts[key].text);
      assert.deepEqual(await at('#placeDraft mark').allTextContents(),row.drafts[key].places);
      assert.equal(await at('#placeReview strong').textContent(),'Location '+decision);
      await fit();
    }
  }
  await at('#walkCard details summary').click();
  assert.match(await at('#walkCard details').innerText(),/2 of 28[\s\S]+28 of 28[\s\S]+42 drafts/);
  await fit();
  await closures(p,width,fit);
  await at('#walkExplore').click();
  assert.equal(new URL(p.url()).hash,'#edit');
}

async function reminders(p,fit){
  const at=s=>p.locator(s);
  assert.match(await at('#clockTrack').innerText(),/07:02:24.+08:00:00.+10:13:55/s);
  assert.match(await at('.walkIntro').innerText(),/3 h 11 min 31 s/);
  const study=at('#clockStudy');
  await at('#openClock').focus();
  await p.keyboard.press('Enter');
  await study.waitFor();
  assert.ok(p.url().endsWith('#timing'));
  assert.ok(await at('#clockClose').evaluate(el=>el===document.activeElement));
  await p.keyboard.press('Tab');
  assert.ok(await at('#clockPeriod').evaluate(el=>el===document.activeElement));
  const {periods}=JSON.parse(await at('#clockAudit').textContent());
  assert.deepEqual(await at('#clockPeriod option').evaluateAll(opts=>opts.map(o=>o.value)),['all','2021','2022','2023','2024','2025','2026']);
  const num=n=>n.toLocaleString('en-US');
  for(const key of ['all','2021','2022','2023','2024','2025','2026']){
    await at('#clockPeriod').selectOption(key);
    const s=periods[key];
    const cells=await at('#clockReport tbody td').allTextContents();
    assert.deepEqual(cells,[0,0,s.clock,s.stale,s.clock,0].map(num));
    for(const n of [s.ids,s.publications])assert.ok((await at('#clockPool').innerText()).includes(num(n)));
    for(const n of [s.starts,s.ends,s.quiet60])assert.ok((await at('#clockDetail').innerText()).includes(num(n)));
    assert.ok((await at('.clockSplit b').innerText()).includes(num(s.fixed-s.tied)));
    assert.ok((await at('#clockReadout').textContent()).includes(num(s.stale)+' obsolete'));
    assert.equal(await study.evaluate(d=>d.scrollWidth<=d.clientWidth+1),true);
  }
  await at('#clockStudy summary').click();
  assert.match(await study.innerText(),/December 27, 2026.+No staff time was measured/s);
  await fit();
  await p.keyboard.press('Escape');
  await study.waitFor({state:'hidden'});
  assert.ok(p.url().endsWith('#boston'));
  assert.ok(await at('#openClock').evaluate(el=>el===document.activeElement));
  await at('#openClock').click();
  assert.equal(await at('#clockPeriod').inputValue(),'all');
  assert.equal(await at('#clockStudy details').evaluate(d=>d.open),false);
  await at('#clockClose').click();
  assert.equal(await study.isVisible(),false);
  assert.equal(await at('#walkCard [aria-pressed=true]').textContent(),'10:15');
}

async function practice(p,fit){
  const at=s=>p.locator(s);
  const press=async (selector,key='Enter')=>{
    await at(selector).focus();
    await p.keyboard.press(key);
  };
  const note=at('#practiceNote');
  const label=at('#walkReviewLabel');
  const selection=()=>at('#walkCard [data-pick][aria-pressed=true]').textContent();
  const lines=()=>at('#practiceLines .practiceLine').allTextContents();
  assert.equal(await selection(),'05:05');
  assert.equal(await note.isVisible(),false);
  assert.match(await label.innerText(),/2 flagged lines/);
  await press('#walkReview');
  assert.ok(await at('#practiceLines summary').evaluate(e=>e===document.activeElement));
  assert.equal(await at('#walkReview').getAttribute('aria-expanded'),'true');
  await press('#walkReview');
  assert.equal(await at('#walkReview').getAttribute('aria-expanded'),'false');
  assert.equal(await at('#practiceMark').isVisible(),false);
  await press('#walkReview');
  const initial=await lines();
  assert.equal(initial.length,2);
  assert.match(initial.join(' '),/Lewis Courtyard/);
  assert.match(initial.join(' '),/Take elevator 965/);
  await press('#practiceMark','Space');
  assert.ok(await at('#practiceMark').evaluate(e=>e===document.activeElement));
  assert.match(await note.innerText(),/05:05 reviewed.+Both holds/);
  assert.deepEqual(await lines(),initial);
  await fit();
  await press('#practiceAdvance');
  assert.equal(await selection(),'08:00');
  assert.equal(await at('#walkReview').getAttribute('aria-expanded'),'true');
  assert.equal(await label.innerText(),'Close draft lines');
  assert.match(await note.innerText(),/Review again.+expired.+05:05/);
  assert.equal(await at('#practiceMark').innerText(),'Mark reviewed');
  assert.match(await at('#walkAnnouncement').textContent(),/Skipped search.+Review again/s);
  assert.match(await at('#walkAnnouncement').textContent(),/57 min 36 s/);
  assert.match(await at('#clockTrack').innerText(),/07:02:24.+08:00:00/s);
  assert.doesNotMatch(await at('#walkStage').textContent(),/10:13:55|3 h 11|First notice revised/);
  assert.equal(await at('#openClock').count(),0);
  assert.doesNotMatch(await at('#walkCard').textContent(),/shuttle|Wood Island/);
  assert.deepEqual(await lines(),initial.map(s=>s.replace('Hold','Recheck')));
  await fit();
  await press('#practiceMark');
  await press('#practiceAdvance');
  assert.equal(await selection(),'10:15');
  assert.match(await note.innerText(),/notices changed.+08:00/);
  assert.match(await at('#walkCard').innerText(),/Reused ranking.+Wood Island/s);
  await reminders(p,fit);
  assert.equal(await at('#walkReview').getAttribute('aria-expanded'),'true');
  assert.match(await note.innerText(),/notices changed.+08:00/);
  await press('#practiceMark');
  await fit();
  await press('#practiceAdvance');
  assert.match(await at('#walkTitle').innerText(),/second look/);
  assert.match(await at('#walkCard .walkBoardTop').innerText(),/05:05 draft/);
  await press('[data-stage="0"]');
  assert.match(await note.innerText(),/10:15 reviewed/);
  await press('[data-pick="0"]');
  assert.equal(await note.isVisible(),false);
  assert.match(await label.innerText(),/the flagged line/);
  await press('#walkReview');
  assert.equal((await lines()).length,1);
  assert.match(await label.innerText(),/Close draft lines/);
  await press('#practiceMark');
  await press('#practiceAdvance');
  assert.match(await note.innerText(),/05:05 reviewed/);
  await press('#practiceMark');
  assert.match(await at('#walkAnnouncement').textContent(),/removed for 05:05/);
  assert.match(await note.innerText(),/second alert.+05:02/);
  await press('[data-pick="2"]');
  assert.match(await note.innerText(),/08:00 reviewed/);
  await press('[data-pick="1"]');
  assert.doesNotMatch(await note.innerText(),/08:00|10:15/);
  assert.equal(await at('#practiceAdvance').count(),0);
  await fit();
}

async function shortLists(p,fit){
  const at=s=>p.locator(s);
  const study=at('#shortStudy');
  assert.equal(await at('#verifyReview').getAttribute('href'),'https://saimanas2106.github.io/detour-loop/verify/');
  assert.ok(await at('#walkReview').evaluate(b=>b.getBoundingClientRect().bottom<=innerHeight));
  await at('#openShortlist').focus();
  await p.keyboard.press('Enter');
  await study.waitFor();
  assert.ok(p.url().endsWith('#shortlist'));
  assert.ok(await at('#shortClose').evaluate(el=>el===document.activeElement));
  await p.keyboard.press('Tab');
  assert.equal(await p.evaluate(()=>document.activeElement.dataset.method),'number');
  const raw=JSON.parse(await at('#recording').textContent());
  const proof=raw.research.impact;
  const counts={number:[6,6,0],keyword:[13,8,5],place:[10,9,1],revised:[12,9,3]};
  const seen=new Set();
  await at('#shortLines summary').click();
  for(const [method,[opened,found,other]] of Object.entries(counts)){
    const button=at('#shortMethods [data-method="'+method+'"]');
    await button.focus();
    await p.keyboard.press('Space');
    assert.equal(await button.getAttribute('aria-pressed'),'true');
    assert.equal(await at('#shortMethods [aria-pressed=true]').count(),1);
    assert.deepEqual(await at('#shortStats strong').allTextContents(),[opened+' / 22',found+' / 9',String(other)]);
    const status={Found:0,Extra:0,Missed:0,Outside:0};
    for(const c of proof.cases){
      await at('#shortStation').selectOption(c.station);
      const snap=raw.observations[c.station][1];
      assert.equal(await at('#shortLines li').count(),snap.drafts.length);
      const lines=await at('#shortLines li').evaluateAll(nodes=>nodes.map(el=>({
        id:el.dataset.line,status:el.dataset.status,text:el.querySelector('span').textContent
      })));
      for(const [i,d] of snap.drafts.entries()){
        const match=method==='keyword'?/\b(?:lift|elevator)s?\b/i.test(d.text):c.methods[method].includes(d.id);
        const clear=c.expected.includes(d.id)&&!proof.ambiguous.includes(d.id);
        const state=match?(clear?'Found':'Extra'):(clear?'Missed':'Outside');
        assert.deepEqual(lines[i],{id:d.id,status:state,text:d.text});
        status[state]++;
        seen.add(d.id);
      }
      const result=await at('#shortExample').innerText();
      if(c.station==='maverick'&&method!=='revised'){
        assert.deepEqual(await at('#shortExample mark').allTextContents(),['Lewis Courtyard','Lewis Courtyard']);
        assert.ok(result.includes(snap.notices[1].header));
        assert.match(result,method==='place'?/Found the place/:/Missed a clear/);
      }
      if(c.station==='wonderland')assert.match(result,/numbers are enough/);
      if(c.station==='quincy-adams')assert.match(result,/806 or 807/);
      if(method==='revised'&&snap.additional_review.length){
        assert.match(result,/Rank 3/);
        assert.ok(result.includes(snap.drafts.find(d=>d.id===snap.additional_review[0].id).text));
      }
      assert.deepEqual(await study.evaluate(d=>[d,...d.querySelectorAll('div,ol,li,button,select')]
        .filter(el=>el.clientWidth&&el.id!=='shortReadout'&&el.scrollWidth>el.clientWidth+1)
        .map(el=>el.id||el.tagName)),[]);
    }
    assert.deepEqual(status,{Found:found,Extra:other,Missed:9-found,Outside:22-opened-(9-found)});
  }
  assert.equal(seen.size,22);
  await at('#shortRules summary').click();
  assert.match(await at('#shortRules').innerText(),/same 12 lines/);
  await fit();
  await p.keyboard.press('Escape');
  await study.waitFor({state:'hidden'});
  assert.ok(p.url().endsWith('#boston'));
  assert.ok(await at('#openShortlist').evaluate(el=>el===document.activeElement));
  await at('#openShortlist').click();
  assert.equal(await at('#shortStation').inputValue(),'maverick');
  assert.equal(await at('#shortLines').evaluate(e=>e.open),false);
  assert.equal(await at('#shortRules').evaluate(e=>e.open),false);
  assert.equal(await at('#shortMethods [aria-pressed=true]').getAttribute('data-method'),'number');
  await at('#shortClose').click();
  assert.equal(await study.isVisible(),false);
  assert.equal(await at('#walkCard [aria-pressed=true]').textContent(),'05:05');
}

async function minuteStory(p,width){
  const at=s=>p.locator(s), dialog=at('#minuteReview'), body=at('#minuteBody');
  const forward=()=>at('#minuteNext').click();
  const checkFrame=async n=>{
    assert.equal(await dialog.getAttribute('data-frame'),String(n));
    assert.ok(p.url().endsWith('#minute'));
    assert.ok(await at('#minuteTitle:focus').count());
    assert.deepEqual(await dialog.evaluate(el=>[el,...el.querySelectorAll('button,table,.mrLeft,.mrRight,#minuteBody')]
      .filter(e=>e.clientWidth&&e.scrollWidth>e.clientWidth+1).map(e=>e.id||e.tagName)),[]);
    assert.ok(await at('#minuteNext').evaluate(b=>b.getBoundingClientRect().bottom<=innerHeight+1));
    if(n<4)assert.doesNotMatch(await body.textContent(),/10:13:55|10:14:09|shuttle|Wood Island/);
  };
  await at('#openMinute').focus();
  await p.keyboard.press('Enter');
  await checkFrame(0);
  assert.ok(await at('#minuteBack').isDisabled());
  const read=()=>at('[data-minute-line][aria-pressed=true]').evaluateAll(lines=>lines.map(l=>l.dataset.minuteLine));
  assert.deepEqual(await read(),['m03']);
  await body.locator('summary').click();
  assert.match(await body.locator('details').innerText(),/695483[\s\S]*695484|695484[\s\S]*695483/);
  await body.locator('summary').click();
  for(const mask of (width===1366||width===390?[0,2,3,7,5,4,6,1]:[1])){
    const ids=['m03','m01','m02'], wanted=ids.filter((id,i)=>mask&(1<<i));
    for(const id of ids){
      const b=at('[data-minute-line="'+id+'"]');
      if((await b.getAttribute('aria-pressed')==='true')!==wanted.includes(id)){
        await b.focus();
        await p.keyboard.press('Space');
      }
    }
    assert.deepEqual(await read(),wanted);
    assert.equal(await at('#minuteCount').textContent(),wanted.length+' of 3 selected to pause');
    await forward();
    await checkFrame(1);
    const reply=await at('#minuteChoiceSummary').textContent();
    assert.match(reply,[/^Both directions/,/^One more line/,/^The busway direction/,/^You caught both/][mask&3]);
    assert.equal(reply.includes('Blue Line sentence can stay'),!!(mask&4));
    assert.deepEqual(await body.locator('mark').allTextContents(),['Lewis Courtyard','Lewis Courtyard']);
    assert.match(await body.textContent(),/695484.*966.*Hold both.*courtyard lift.*Sprite.*Pinecone.*local rule.*result 3/);
    if(mask!==1){
      await at('#minuteBack').click();
      await checkFrame(0);
      assert.deepEqual(await read(),wanted);
    }
  }
  for(const [frame,pattern] of [[2,/07:02:23.*Reviewed at 05:05.*1 second left/],
    [3,/07:02:24.*Fresh review needed.*Recheck both lines/],
    [4,/Wood Island.*10:13:55.*695483.*10:14:09.*695484.*3 h 11 min 31 s.*12,348.*Staff time saved is unmeasured/]]){
    await forward();
    await checkFrame(frame);
    assert.match(await body.textContent(),pattern);
  }
  assert.deepEqual(await body.locator('tbody tr').allTextContents(),['Updates only00','Every deadline885358','Detour Loop8850']);
  assert.deepEqual(await body.locator('a').evaluateAll(as=>as.map(a=>a.href)),
    ['reminders','search'].map(id=>address.replace('demo/','verify/#')+id));
  await at('#minuteRestart').click();
  await checkFrame(0);
  assert.deepEqual(await read(),['m03']);
  await p.keyboard.press('Escape');
  assert.ok(p.url().endsWith('#boston'));
  assert.ok(await at('#openMinute:focus').count());
  assert.equal(await body.textContent(),'');
  assert.equal(await at('#practiceNote').isVisible(),false);
}

async function tour(p,width){
  const at=s=>p.locator(s);
  const click=s=>at(s).click();
  const fit=async()=>{
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
    assert.deepEqual(await p.evaluate(()=>Array.from(document.querySelectorAll('#brief button,#walkCard,#walkStage textarea,#walkOutcomes .outPanel,#walkOutcomes table,#walkDecision .choicePair,#walkDecision table'))
      .filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+1).map(el=>el.id||el.textContent)),[]);
  };
  await at('#walkTitle').waitFor();
  await p.waitForSelector('#workspace[aria-busy=false]',{state:'attached'});
  assert.equal(await at('#fullDesk').isVisible(),false);
  assert.equal(await at('#film').count(),Number(film));
  assert.match(await at('#walkCard').innerText(),/Hold conflicting directions/);
  await minuteStory(p,width);
  await shortLists(p,fit);
  await fit();
  await at('[data-pick="0"]').focus();
  await p.keyboard.press('Enter');
  assert.match(await at('#walkCard').innerText(),/Verify the fallback/);
  assert.equal(await at('#openShortlist').count(),0);
  await at('#walkCard summary').first().click();
  assert.doesNotMatch(await at('#walkCard').innerText(),/695484/);
  assert.deepEqual(await at('#walkCard [data-pick]').allTextContents(),['05:02','05:05','08:00','10:15']);
  assert.doesNotMatch(await at('#walkCard').textContent(),/shuttle|695484|Wood Island|Reused ranking/);
  assert.match(await at('#walkCard .walkFlag').innerText(),/05:02/);
  assert.match(await at('#walkCard .walkBoardTop').innerText(),/Searched Pinecone/);
  await click('[data-pick="1"]');
  for(const el of await at('#walkCard summary').all())await el.click();
  const boston=await at('#walkCard').innerText();
  assert.doesNotMatch(boston,/shuttle|Wood Island/);
  for(const copy of ['695483','695484','Lewis Courtyard','Take elevator 965'])assert.ok(boston.includes(copy),copy);
  for(const [index,activity,label] of [[2,'Skipped search','Wait for fresh evidence'],[3,'Reused ranking','Review the revised wording']]){
    await click('[data-pick="'+index+'"]');
    assert.equal(await at('#walkCard .walkArrow svg').count(),0);
    assert.equal(await at('#walkCard .walkUnknown').count(),index===2?2:0);
    for(const el of await at('#walkCard summary').all())await el.click();
    const later=await at('#walkCard').innerText();
    for(const word of [activity,label,'Recheck · number','Recheck · place','695483','695484'])assert.ok(later.includes(word),word);
    assert.equal(later.includes('Wood Island'),index===3);
    assert.equal(later.includes('07:02'),index===2);
    await fit();
  }
  await click('[data-pick="1"]');
  assert.doesNotMatch(await at('#walkCard').textContent(),/shuttle|Wood Island/);
  assert.equal(await at('#clockTrack').textContent(),'');
  assert.doesNotMatch(await at('#walkStage').textContent(),/10:13:55|3 h 11|07:02:24/);
  await practice(p,fit);
  await fit();
  await click('#walkNext');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'walkTitle');
  assert.match(await at('#walkCard').innerText(),/Check lift 2/);
  await click('[data-pick="1"]');
  assert.match(await at('#walkCard').innerText(),/Hold both directions/);
  await click('#walkCard summary');
  await fit();
  await click('#walkExplore');
  await at('#busanBody').waitFor();
  assert.equal(await at('#busanStation option').count(),84);
  await at('#busanChoice button').nth(1).click();
  assert.match(await at('#busanReview').innerText(),/Hold both/);
  await p.keyboard.press('Escape');
  await click('#backBrief');
  assert.match(await at('#walkCard').innerText(),/Hold both directions/);
  await click('#walkNext');
  assert.match(await at('#walkCheck').innerText(),/401 → 402 → 401/);
  await click('#flipWording');
  assert.match(await at('#walkCheck').innerText(),/One conflict remains/);
  await at('#walkInput').fill('Use lift 401.');
  assert.match(await at('#walkCheck').innerText(),/401 → 402 → 401/);
  await at('#walkInput').fill('<img src=x onerror=alert(1)>');
  await click('[data-stage="1"]');
  await click('[data-stage="2"]');
  assert.equal(await at('#walkCard img').count(),0);
  await click('#flipWording');
  await fit();
  await places(p,width,fit);
  await click('#walkNext');
  assert.equal(await at('.walkBody > .walkLines > li').count(),2);
  await click('[data-pick="1"]');
  assert.equal(await at('.walkBody > .walkLines > li').count(),3);
  assert.equal(await at('.walkLines .walkLead').count(),1);
  assert.match(await at('#walkCard').innerText(),/courtyard lift/);
  for(const el of await at('#walkCard summary').all())await el.click();
  const proof=await at('#walkCard').innerText();
  for(const word of ['Pinecone only','Word search only','both covered 23','112','135','11 times','12 of 22'])assert.ok(proof.includes(word),word);
  assert.equal(await at('#walkCard details details').count(),4);
  await decisions(p,fit,width);
  await fit();
  await click('#walkNext');
  await outcomes(p,fit,width);
  await click('[data-stage="3"]');
  assert.equal(await at('.walkLines .walkLead').count(),1);
  await click('#walkExplore');
  await at('#depthDialog[open]').waitFor();
  assert.equal(await at('#depthQuestion option').count(),45);
  await p.keyboard.press('Escape');
  await click('#backBrief');
  await click('#openDesk');
  await p.waitForSelector('#workspace[aria-busy=false]');
  assert.equal(await at('#check').isVisible(),false);
  await click('#help');
  await click('#tryShift');
  await at('#shiftContent').waitFor();
  assert.equal(await at('#shiftSelect option').count(),5);
  await click('#shiftHold');
  await at('#shiftNorway summary').click();
  await at('#shiftMix').waitFor();
  await p.keyboard.press('Escape');
  await click('#help');
  await click('#tryArrival');
  await at('#arrivalDemo[open]').waitFor();
  await p.keyboard.press('Escape');
  await click('#impactTab');
  await at('#queueSummary').waitFor();
  await click('#labTab');
  await click('#breakCycle');
  assert.match(await at('#changes').innerText(),/Removed/);
  await click('#reviewTab');
  await at('#drafts .secondLook').first().waitFor();
  await fit();
  if(film){
    await click('#help');
    await p.waitForFunction(()=>document.querySelector('#film').duration>0);
    assert.deepEqual(await at('#film').evaluate(f=>[f.duration,f.videoWidth,f.videoHeight]),[76,1920,1080]);
    await click('#transcript summary');
    assert.equal(await at('#transcript h3').count(),15);
    assert.equal(await at('#guide').evaluate(el=>el.scrollWidth<=el.clientWidth),true);
    await at('#film').evaluate(f=>{f.currentTime=70;return f.play()});
    await p.waitForFunction(()=>document.querySelector('#film').currentTime>70.1);
    await p.keyboard.press('Escape');
    await p.waitForFunction(()=>document.querySelector('#film').paused);
  }
  await click('#backBrief');
  await click('[data-stage="0"]');
  await click('[data-outcome="performance"]');
  assert.match(await at('#outTitle').innerText(),/faster/);
  await click('[data-stage="0"]');
  await fit();
}

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  const filename=film?'Detour-Loop-with-film.html':'Detour-Loop-showcase.html';
  const errors=[],network=[];
  try{
    const url=pathToFileURL(path.resolve('artifacts',filename)).href;
    for(const width of (published?[1366,390]:[1366,1000,820,390,320])){
      const p=await browser.newPage({offline:!published,reducedMotion:'reduce',isMobile:width<500,hasTouch:width<500,viewport:{width,height:width===1366?768:844}});
      p.on('pageerror',e=>errors.push(String(e)));
      p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,120))});
      p.on('request',req=>{if(/^https?:/.test(req.url()))network.push(req.url())});
      p.setDefaultTimeout(11000);
      if(published){
        const res=await p.goto(address,{timeout:30000});
        assert.equal(res.status(),200);
        assert.ok((await res.body()).equals(require('node:fs').readFileSync(path.resolve('artifacts',filename))));
        await p.context().setOffline(true);
      }else await p.goto(url);
      if(!film)await p.locator('#dlExplore').click();
      if(width===390&&!published){
        await p.emulateMedia({forcedColors:'active'});
        await keys(p);
        await p.emulateMedia({forcedColors:'none'});
        await p.goto(url+(film?'':'#boston'));
        await p.reload();
        console.log('Keyboard-only review, accessible directions and live feedback in forced colors.');
      }
      await tour(p,width);
      if(!published){
        await p.reload();
        await p.locator('#walkReview').waitFor();
        for(const i of [0,1,2,3]){
          await p.locator('[data-pick="'+i+'"]').click();
          assert.equal(await p.locator('#practiceNote').isVisible(),false);
          assert.equal(await p.locator('#practiceAdvance').count(),0);
        }
      }
      if(!published&&width===1366){
        await p.goto(url+'#minute');
        await p.locator('#minuteReview[open]').waitFor();
        await p.locator('[data-minute-line=m01]').click();
        await p.reload();
        await p.locator('#minuteReview[open]').waitFor();
        assert.ok(p.url().endsWith('#minute'));
        assert.equal(await p.locator('[data-minute-line][aria-pressed=true]').count(),1);
        await p.locator('#minuteClose').click();
        assert.ok(p.url().endsWith('#boston'));
        await p.goto(url+'#shortlist');
        await p.locator('#shortClose').waitFor();
        await p.reload();
        await p.locator('#shortClose').waitFor();
        assert.ok(p.url().endsWith('#shortlist'));
        await p.keyboard.press('Escape');
        assert.ok(p.url().endsWith('#boston'));
        await p.goto(url+'#timing');
        await p.locator('#clockClose').waitFor();
        await p.reload();
        await p.locator('#clockClose').waitFor();
        await p.keyboard.press('Escape');
        assert.ok(p.url().endsWith('#boston'));
        assert.equal(await p.locator('#walkCard [aria-pressed=true]').textContent(),'10:15');
        for(const [hash,ready] of [['languages','#outLanguage'],['performance','#outSpeed'],['impact','#outQueue'],['copy','#copyExample'],['heading','#headingKeep'],['decision','#decisionTitle'],['location','#placeExample'],['closure','[data-closure="0"]']]){
          await p.goto(url+'#'+hash);
          await p.reload();
          await p.locator(ready).waitFor();
          assert.equal(await p.locator('#walkRoute [aria-current]').getAttribute('data-stage'),hash==='decision'?'3':['location','closure'].includes(hash)?'2':'4');
        }
      }
      await p.close();
      console.log('Guided review verified at',width);
    }
    assert.deepEqual(errors,[]);
    assert.deepEqual(network,published?[address,address]:[]);
    console.log('Four Boston checks, 858 heading decisions, Busan, editing, search, 85 editorial decisions, multilingual results, timings and full desk passed.',
      published?'Public bytes matched. Only the initial page loaded online.':'No HTTP requests.');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
