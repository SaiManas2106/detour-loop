const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const os=require('node:os'),fs=require('node:fs'),path=require('node:path');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'detour-qa-'));
console.log('QA screenshots',dir);
const server=spawn(process.env.PYTHON||'python',['-B','app.py','--port','0','--state',path.join(dir,'desk.sqlite')],{windowsHide:true,env:{...process.env,DETOUR_PINECONE:''}});
server.stderr.pipe(process.stderr);
const base=new Promise((resolve,reject)=>{
  server.once('error',reject);server.once('exit',()=>reject(Error('Server stopped')));
  server.stdout.once('data',v=>resolve(String(v).trim().split(' ').pop()));
});
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try {
 const p=await browser.newPage({viewport:{width:1366,height:940}});
 p.setDefaultTimeout(9000);
 const errors=[];
 p.on('pageerror',e=>errors.push(String(e)));
 p.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())});
 await p.goto((await base)+'/');
 const loaded=()=>p.waitForSelector('#workspace[aria-busy=false]');
 await loaded();
 async function shot(key){await p.screenshot({path:path.join(dir,key+'.png'),fullPage:true})}
 async function tryStationReplay(){
   assert.equal(await p.locator('#wideSplit').inputValue(),'test');
   assert.equal(await p.locator('#wideStation option').count(),5);
   assert.equal(await p.locator('#wideQuery option').count(),8);
   assert.equal(await p.locator('#wideComparison').isVisible(),false);
   assert.equal(await p.locator('.wideTotals>div').count(),3);
   assert.match(await p.locator('#wideScores').innerText(),/\/ 35 found/);
   const first=await p.locator('#wideQuery').inputValue();
   await p.locator('#wideReveal').press('Enter');
   assert.equal(await p.locator('#wideComparison').isVisible(),true);
   assert.equal(await p.locator('#wideReveal').getAttribute('aria-expanded'),'true');
   await p.locator('#wideRanks summary').click();
   assert.equal(await p.locator('#wideRanks li:visible').count(),12);
   await p.locator('#widePrev').click();
   assert.notEqual(await p.locator('#wideQuery').inputValue(),first);
   assert.equal(await p.locator('#wideComparison').isVisible(),false);
   assert.equal(await p.locator('#wideRanks li:visible').count(),0);
   await p.locator('#wideNext').click();
   assert.equal(await p.locator('#wideQuery').inputValue(),first);
   if(await p.locator('#wideError').isVisible()){
     await p.locator('#wideError').click();
     assert.equal(await p.locator('.wideVerdict.reviewDiff').isVisible(),true);
     assert.match(await p.locator('#wideComparison').innerText(),/Missed in new filter|Extra in new filter/);
   }
   await p.selectOption('#wideSplit','dev');
   assert.equal(await p.locator('#wideStation option').count(),4);
   assert.match(await p.locator('#wideScores').innerText(),/\/ 28 found/);
   assert.equal(await p.locator('#wideComparison').isVisible(),false);
   await p.selectOption('#wideSplit','follow');
   assert.equal(await p.locator('#wideStation option').count(),9);
   assert.match(await p.locator('#wideScores').innerText(),/19 \/ 36 found/);
   await p.locator('#wideCaseJump').click();
   assert.equal(await p.locator('#wideQuery').inputValue(),'summitQ06');
   assert.match(await p.locator('#widePrompt').innerText(),/Check closure wording/);
   assert.match(await p.locator('.wideRerun').innerText(),/covered ramp/);
   assert.doesNotMatch(await p.locator('.wideRerun').innerText(),/out of service/);
   await p.locator('#wideSearch').evaluate(el=>el.scrollIntoView({block:'start'}));
   if(p.viewportSize().width>=1200)await p.screenshot({path:path.join(dir,'station-inspection.png')});
   await p.locator('#trialJump').click();
   assert.equal(await p.locator('#trialQuery').evaluate(el=>el===document.activeElement),true);
   if(p.viewportSize().width>=1200)await p.screenshot({path:path.join(dir,'station-edit.png')});
   await p.locator('#trialDrafts').fill('Offsite lift closed.\nUse the ramp by Daffodil Road.\n<img src=x onerror=alert(1)>');
   await p.locator('#trialQuery').fill('Daffodil');
   await p.waitForFunction(()=>document.querySelector('#trialResults li')?.textContent.includes('Daffodil'));
   assert.equal(await p.locator('#trialResults img').count(),0);
   assert.equal(await p.locator('#trialResults li').count(),3);
   await p.locator('#trialReset').click();
   assert.equal(await p.locator('#trialResults li').count(),12);
   await p.locator('#trialDrafts').fill('Temporary change.');
   await p.locator('#wideNext').click();
   assert.equal(await p.locator('#trialDrafts').inputValue().then(v=>v.includes('Temporary change.')),false);
   // Visit all 117 recorded questions without copying their content into the test.
   const expectedRanks=Object.fromEntries(['wide-dev','wide-test','hold9'].flatMap(name=>
     require(`../data/${name}-scores.json`).results.map(row=>[row.id,row.bm25])));
   const checked=await p.evaluate(expectedRanks=>{
     const ids=new Set();
     const change=(select,value)=>{select.value=value;select.dispatchEvent(new Event('change'))};
     for(const key of ['dev','test','follow']){
       change($('#wideSplit'),key);
       for(const station of $('#wideStation').options){
         change($('#wideStation'),station.value);
         for(const query of $('#wideQuery').options){
           change($('#wideQuery'),query.value);
           if(!$('#wideComparison').hidden||$('#wideRanks').open)throw Error('Stale comparison');
           $('#wideReveal').click();
           $('#wideRanks').open=true;
           if(!$('.wideVerdict')||document.querySelectorAll('#wideRanks li').length!==12)throw Error('Incomplete replay');
           if(document.documentElement.scrollWidth>window.innerWidth)throw Error('Search overflow');
           const local=Array.from(document.querySelectorAll('#trialResults li')).slice(0,2).map(li=>li.dataset.id);
           const reference=expectedRanks[query.value];
           if(!reference||local.join(',')!==reference.join(','))throw Error('Local rank mismatch '+query.value);
           ids.add(query.value);
         }
       }
     }
     return ids.size;
   },expectedRanks);
   assert.equal(checked,117);
   await p.locator('#earlierSearch').click();
   assert.equal(await p.locator('#searchCases').evaluate(el=>el===document.activeElement),true);
 }
 async function tryLab(mobile=false){
   await p.locator('#labTab').click();
   await p.waitForSelector('#labForms .labRow');
   await p.locator('#noticeCheck>summary').click();
   await p.waitForSelector('#noticeChoice');
   await p.selectOption('#noticeChoice','0');
   assert.match(await p.innerText('#noticeResult'),/Affected and suggested/);
   assert.equal(await p.locator('#noticeResult mark').count(),2);
   await p.selectOption('#noticeChoice','1');
   assert.equal(await p.locator('#noticeResult .warning').count(),2);
   assert.match(await p.innerText('#noticeResult'),/Suggested by the text · 3/);
   if(p.url().startsWith('file:')){
     assert.equal(await p.locator('#noticeText').count(),0);
   }else{
     await p.fill('#noticeText','🚇 Detour: Do not use elevator 53. Use lift 8. <img src=x>');
     assert.match(await p.innerText('#noticeResult'),/edited wording/);
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#noticeResult .warning');
     assert.equal(await p.innerText('#noticeResult .suggested'),'8');
     assert.equal(await p.innerText('#noticeResult .warning'),'53');
     assert.equal(await p.locator('#noticeResult img').count(),0);
   }
   await p.selectOption('#noticeChoice','7');
   assert.equal(await p.locator('#noticeResult .map').count(),2);
   assert.match(await p.innerText('#noticeResult'),/Map labels to verify · 3, 5/);
   if(!p.url().startsWith('file:')){
     await p.selectOption('#noticeChoice','9');
     await p.fill('#liftDraft','06');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.match(await p.innerText('#liftFinding'),/Missing.*02.*Absent.*06/);
     await p.fill('#liftDraft','02');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.match(await p.innerText('#liftFinding'),/lift IDs match/);
     await p.fill('#liftDraft','none');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.match(await p.innerText('#liftFinding'),/Missing.*02/);
     await p.fill('#noticeText','Lift 07, from Union Ave. to the hall, is out of service. Take the other lift.');
     await p.fill('#liftDraft','07');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.match(await p.innerText('#liftFinding'),/No numbered alternative.*reported unavailable.*07.*Hold/);
     assert.equal(await p.locator('#noticeResult mark.affected').innerText(),'07');
     await p.fill('#noticeText','Lift 07 is closed. Use liftÂ\u00a041.');
     await p.fill('#liftDraft','41');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.match(await p.innerText('#liftFinding'),/lift IDs match/);
     assert.match(await p.innerText('#noticeResult'),/damaged space/);
     assert.equal(await p.locator('#noticeResult mark.suggested').innerText(),'41');
     await p.selectOption('#noticeChoice','10');
     assert.match(await p.innerText('#noticeResult'),/Track references to verify/);
     await p.selectOption('#noticeChoice','8');
     await p.fill('#noticeDraft','Use the lift at exit 2.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#noticeResult .exitFinding');
     assert.match(await p.innerText('#noticeResult .exitFinding'),/Exit 9 missing/);
     await p.fill('#noticeDraft','Use the lifts near exits 2 and 9.');
     assert.equal(await p.locator('.exitFinding').count(),0);
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#noticeResult .exitFinding');
     assert.match(await p.innerText('#noticeResult .exitFinding'),/Same exit numbers/);
   }
   await p.selectOption('#noticeChoice','14');
   assert.match(await p.innerText('#directionFinding'),/same lift numbers/);
   assert.equal(await p.locator('#noticeResult .suggested').count(),4);
   const surface=p.url().startsWith('file:')?'portable':'local';
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'directions-'+surface+'-'+p.viewportSize().width+'.png')});
   assert.equal(await p.locator('#directionFinding .changed').count(),2);
   assert.match(await p.locator('#directionFinding .changed').first().innerText(),/Porto\s*8 → 15\s*8 → 16/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   if(p.url().startsWith('file:')){
     await p.locator('#draftOriginal summary').click();
     assert.match(await p.innerText('#draftPreview'),/Porto: .*16/);
   }else{
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#directionFinding .changed');
     assert.equal(await p.locator('#directionFinding .changed').count(),2);
     await p.fill('#noticeDraft','Direzione <img src=x>: prendere l’ascensore 8.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#directionFinding');
     assert.equal(await p.locator('#noticeResult img').count(),0);
     assert.match(await p.innerText('#directionFinding'),/Verify the destination/);
   }
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#directionFinding'),/does not confirm staff assistance for 15, 16/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#directionFinding'),/sequences match/);
   assert.equal(await p.locator('#directionFinding .changed').count(),0);
   assert.match(await p.innerText('#directionFinding'),/Hold for review/);
   await p.selectOption('#draftVariant','-1');
   const directions=p.locator('#noticeResult .directions>div');
   assert.equal(await directions.count(),2);
   assert.match(await directions.first().innerText(),/Porto\s*8 → 15/);
   assert.match(await directions.last().innerText(),/Parco\s*8 → 16/);
   assert.match(await p.innerText('#noticeResult'),/Staff assistance indicated for 15, 16/);
   await p.locator('#noticeResult details summary').click();
   assert.match(await p.innerText('#noticeResult'),/contattare il personale/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   if(!p.url().startsWith('file:')){
     await p.fill('#liftDraft','8,15,16');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.match(await p.innerText('#liftFinding'),/IDs match.*Hold.*numbers alone/);
   }
   await p.selectOption('#noticeChoice','15');
   assert.equal(await p.locator('#draftPicker').isVisible(),false);
   assert.equal(await p.locator('#noticeResult mark.goods').innerText(),'31');
   assert.equal(await p.locator('#noticeResult .suggested').innerText(),'45');
   if(!p.url().startsWith('file:')){
     await p.fill('#liftDraft','31');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.match(await p.innerText('#liftFinding'),/goods.*Hold/);
   }
   await p.selectOption('#noticeChoice','12');
   assert.equal(await p.locator('#noticeResult mark.affected').innerText(),'３');
   assert.equal(await p.locator('#noticeResult .suggested').innerText(),'７');
   assert.match(await p.innerText('#noticeResult'),/Named in the work notice.*3/);
   if(!p.url().startsWith('file:')){
     await p.fill('#liftDraft','3');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.match(await p.innerText('#liftFinding'),/Missing.*7.*work notice.*3.*Hold/);
   }
   await p.selectOption('#noticeChoice','13');
   assert.equal(await p.locator('#noticeResult .location').innerText(),'Prendre l’ascenseur direction Jardin');
   assert.equal(await p.locator('#noticeResult .suggested').count(),0);
   await p.selectOption('#noticeChoice','4');
   assert.equal(await p.locator('#noticeResult .suggested').count(),3);
   await p.selectOption('#noticeChoice','5');
   assert.match(await p.innerText('#noticeResult'),/Check which lift this means/);
   assert.equal(await p.locator('#noticeResult .location').innerText(),'Use the other lift near platform 1');
   assert.equal(await p.locator('#noticeResult .suggested').count(),0);
   await p.selectOption('#noticeChoice','6');
   assert.equal(await p.locator('#noticeResult .location').innerText(),'Only between 9.30 and 17.00, use the lift inside the market');
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#noticeCheck>summary').click();
   await p.selectOption('#labCases','demo0');
   await p.locator('#resetLab').click();
   assert.equal(await p.locator('#labCases option').count()>=77,true);
   assert.match(await p.locator('#verdict').innerText(),/401 → 402 → 403 → 401/);
   assert.match(await p.locator('#verdict').innerText(),/lift 404/);
   if(!mobile)await shot('loop');
   await p.locator('#breakCycle').click();
   assert.match(await p.locator('#changes').innerText(),/Removed · 403 → 401/);
   assert.match(await p.locator('#suppressed').innerText(),/1 left out/);
   await p.locator('#suppressed summary').click();
   await p.locator('#suppressed input').last().check();
   assert.match(await p.locator('#verdict').innerText(),/Circular advice/);
   assert.match(await p.locator('#quotes').innerText(),/manual/i);
   await p.locator('#revert').click();
   assert.equal(await p.locator('#breakCycle').innerText(),'Restore the loop ↺');
   assert.doesNotMatch(await p.locator('#verdict').innerText(),/Circular/);
   await p.locator('#breakCycle').click();
   await p.selectOption('#labCases','demo5');
   assert.match(await p.locator('#verdict').innerText(),/Circular advice/);
   assert.match(await p.locator('#quotes').innerText(),/S02/);
   await p.selectOption('#labCases','demo6');
   assert.match(await p.locator('#guideResult').innerText(),/3-07 · absent/);
   assert.doesNotMatch(await p.locator('#verdict').innerText(),/Circular/);
   assert.match(await p.locator('#guideResult').innerText(),/East lobby/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   if(!mobile)await shot('guide');
   await p.locator('#labForms textarea').first().fill('Take lift 307 to the street.');
   assert.match(await p.locator('#guideResult').innerText(),/All directed IDs/);
   assert.match(await p.locator('#verdict').innerText(),/Circular/);
   await p.fill('#guideText','Gate 1\tLift No.3A\tNorth lobby\nLift B\t-\tEast exit');
   await p.locator('#labForms textarea').first().fill('Take lift 3A.');
   await p.locator('.liftInput').last().fill('3A');
   assert.match(await p.locator('#guideResult').innerText(),/All directed IDs/);
   assert.match(await p.locator('#verdict').innerText(),/Circular/);
   await p.fill('#guideText','Gate 9\tLift 4A\t<img src=x>\nMalformed');
   assert.match(await p.locator('#guideResult').innerText(),/Comparison paused/);
   assert.match(await p.locator('#verdict').innerText(),/Circular/);
   assert.equal(await p.locator('#guideResult img').count(),0);
   await p.locator('#clearGuide').click();
   assert.equal(await p.locator('#guideResult').innerText(),'');
   await p.selectOption('#labCases','demo2');
   assert.match(await p.locator('#verdict').innerText(),/EL018 → EL071X/);
   assert.match(await p.locator('#quotes').innerText(),/EL-071X/);
   await p.locator('.liftInput').last().fill('el-018');
   assert.match(await p.locator('#verdict').innerText(),/Check the lift IDs/);
   await p.selectOption('#labCases','demo0');
   const field=p.locator('#labForms textarea');
   await field.nth(2).fill('Do not use elevator 401. <img src=x>');
   assert.equal(await p.locator('#lab img').count(),0);
   assert.match(await p.locator('#changes').innerText(),/Removed · 403 → 401/);
   assert.doesNotMatch(await p.locator('#verdict').innerText(),/Circular/);
   await p.locator('#labForms select').first().selectOption('open');
   await shot(mobile?'lab-mobile':'lab');
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#addLab').click();
   assert.match(await p.locator('#verdict').innerText(),/Check the lift IDs/);
   await p.locator('.liftInput').last().fill('401');
   assert.match(await p.locator('#verdict').innerText(),/Check the lift IDs/);
   await p.locator('.liftInput').last().fill('404');
   assert.match(await p.locator('#changes').innerText(),/Added · 402 → 404/);
   await p.locator('.removeNotice').last().click();
   if(mobile){
     const results=await p.evaluate(()=>{
       const picker=document.querySelector('#labCases');
       const times=[];
       const errors=[];
       const rows=JSON.parse(document.querySelector('#recording').textContent).research;
       for(const entry of [...rows.new_sample,...rows.confirmation]){
         const start=performance.now();
         picker.value=entry.id;
         picker.dispatchEvent(new Event('change'));
         const count=document.querySelectorAll('#quotes mark').length;
         if(entry.expected.length!==count||document.documentElement.scrollWidth>window.innerWidth)errors.push(entry.id);
         times.push(performance.now()-start);
       }
       return {count:times.length,p95:times.sort((a,b)=>a-b)[Math.ceil(.95*times.length)-1],errors};
     });
     console.log('Offline Chrome case changes, ms',results);
     assert.equal(results.count,74);
     assert.deepEqual(results.errors,[]);
   }
   await p.selectOption('#labCases','Y23-24');
   assert.match(await p.locator('#quotes').innerText(),/heading/i);
   assert.equal(await p.locator('#quotes mark').count(),2);
   await p.locator('#reportTab').click();
   await p.waitForSelector('.scoreRow');
   assert.match(await p.locator('.scoreRow').innerText(),/213 \/ 215/);
   assert.match(await p.locator('#firstScores').innerText(),/91\.7%/);
   assert.match(await p.locator('#transferCard').innerText(),/95\.24%/);
   await p.locator('#guideStudy>summary').click();
   assert.match(await p.locator('#guideStudy').innerText(),/98\.1%/);
   if(mobile)assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#guideStudy>summary').click();
   await p.locator('#crossStudy>summary').click();
   assert.equal(await p.locator('#crossStudy tbody tr').count(),4);
   if(mobile)assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#crossStudy>summary').click();
   if(mobile)await shot('evidence-mobile');
   await p.locator('#agencyStudy>summary').click();
   assert.match(await p.locator('#agencyStudy').innerText(),/four recommendations/);
   assert.equal(await p.locator('#agencyStudy tbody tr').count(),5);
   if(mobile)assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#agencyStudy>summary').click();
   await p.locator('#forecastStudy>summary').click();
   assert.match(await p.locator('#forecastStudy').innerText(),/0.722/);
   await p.locator('#languageStudy>summary').click();
   assert.match(await p.locator('#languageStudy').innerText(),/51 \/ 51/);
   assert.match(await p.locator('#languageStudy').innerText(),/80 \/ 80/);
   await p.locator('[data-example="demo4"]').click();
   assert.equal(await p.locator('#suppressed input:checked').count(),0);
   await p.locator('#suppressed input').first().check();
   await p.locator('#suppressed input').last().check();
   assert.match(await p.locator('#verdict').innerText(),/Conflicting instruction/);
   assert.equal(await p.locator('#changes .delta').count(),2);
   if(!mobile)await shot('correction');
   const [simulation]=await Promise.all([p.waitForEvent('download'),p.locator('#saveComparison').click()]);
   const comparison=JSON.parse(fs.readFileSync(await simulation.path(),'utf8'));
   assert.equal(comparison.corrections.length,2);
   assert.equal(comparison.automatic.conflicts.length,0);
   assert.equal(comparison.reviewed.conflicts.length,2);
   assert.equal(comparison.initial[0].text,comparison.inputs[0].text);
   await p.locator('#labForms textarea').first().press('End');
   await p.locator('#labForms textarea').first().press('Space');
   assert.equal(await p.locator('#suppressed input:checked').count(),0);
   assert.equal(await p.locator('#revert').count(),0);
   await p.locator('#reportTab').click();
   await p.locator('#searchStudy>summary').click();
   await p.waitForSelector('#searchCases');
   await tryStationReplay();
   assert.equal(await p.locator('#searchCases option').count(),145);
   await p.selectOption('#searchCases','0');
   assert.match(await p.locator('#searchProof').innerText(),/No supported answer/);
   assert.match(await p.locator('#searchProof').innerText(),/No suggested line/);
   await p.selectOption('#searchCases','45');
   assert.equal(await p.locator('#shortList li').count(),2);
   assert.equal(await p.locator('#rawList li').count(),4);
   assert.match(await p.locator('#rawList').innerText(),/701/);
   if(mobile)assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.selectOption('#searchCases','73');
   assert.equal(await p.locator('#shortList li').count(),2);
   assert.equal(await p.locator('#rawList li').count(),4);
   await p.selectOption('#searchCases','120');
   assert.match(await p.locator('#rawList').innerText(),/Relevant line missing/);
   assert.match(await p.locator('#searchProof').innerText(),/2 missed/);
   if(!mobile)await shot('lookup');
   if(mobile)assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#archiveStudy>summary').click();
   await p.locator('[data-example="Y25-09"]').click();
   assert.equal(await p.locator('#labCases').inputValue(),'Y25-09');
   assert.match(await p.locator('#verdict').innerText(),/0 bounded · 0 to verify/);
   await p.locator('#reviewTab').click();
 }
 async function verifyImpact(){
   await p.locator('#compareQueue').click();
   await p.waitForSelector('#queueSummary');
   assert.match(await p.innerText('#queueSummary'),/10 fewer lines[\s\S]*12 of 12/);
   assert.equal(await p.locator('#queueLines li').count(),6);
   assert.equal(await p.locator('#queueLines li.needed').count(),3);
   await p.selectOption('#queueMethod','previous');
   assert.match(await p.innerText('#queueSummary'),/10 of 12/);
   assert.match(await p.innerText('#queueLines .miss'),/courtyard lift/);
   await p.selectOption('#queueStation','assembly');
   assert.match(await p.innerText('#queueLines .miss'),/paid lobby/);
   await p.locator('#strictReview').check();
   assert.match(await p.innerText('#queueSummary'),/9 of 9/);
   await p.selectOption('#queueMethod','revised');
   assert.equal(await p.locator('#queueLines li.extra').count(),1);
   await p.locator('#strictReview').uncheck();
   await p.selectOption('#queueStation','maverick');
   for(const method of ['number','words','place','all','simple','three','revised']){
      await p.selectOption('#queueMethod',method);
      assert.equal(await p.locator('.iStrip i').count(),44);
      assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   }
   await p.locator('#methodLimits summary').click();
   assert.match(await p.innerText('#methodLimits'),/six paired runs/);
   await p.locator('#methodLimits summary').click();
   await p.locator('#copyJump').click();
   assert.equal(await p.evaluate(()=>document.activeElement.id),'copyHeading');
   assert.match(await p.innerText('#copySource'),/Lift 02 unavailable/);
   await p.locator('#copyButtons [data-decision="same"]').click();
   assert.match(await p.innerText('#copyAnswer'),/Take another look.*01.*02/);
   await p.locator('#copyButtons [data-decision="check"]').click();
   assert.match(await p.innerText('#copyAnswer'),/Correct.*unavailable lift/);
   assert.match(await p.innerText('.copyResults'),/18 \/ 36[\s\S]*22 \/ 36[\s\S]*36 \/ 36/);
   await p.selectOption('#copyCase','1');
   assert.equal(await p.locator('#copyAnswer').isVisible(),false);
   await p.locator('#copyButtons [data-decision="same"]').click();
   assert.match(await p.innerText('#copyAnswer'),/Correct.*numbers match/);
   await p.selectOption('#copyCase','2');
   await p.locator('#copyButtons [data-decision="check"]').click();
   assert.match(await p.innerText('#copyAnswer'),/Correct.*Missing/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);

   await p.selectOption('#copyCase','3');
   assert.match(await p.innerText('#copySource'),/782 unavailable/);
   await p.locator('#copyButtons [data-decision="check"]').click();
   assert.match(await p.innerText('#copyAnswer'),/Correct.*Hold the draft.*main building/);
   assert.equal(await p.locator('#copyOriginal').isVisible(),false);
   assert.match(await p.innerText('#copyArchive'),/1,252[\s\S]*6,122 \/ 6,122[\s\S]*0 \/ 1,005/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.selectOption('#copyCase','4');
   await p.locator('#copyButtons [data-decision="same"]').click();
   assert.match(await p.innerText('#copyAnswer'),/Correct.*numbers match/);
   await p.selectOption('#copyCase','0');
   assert.equal(await p.locator('#copyArchive').isVisible(),false);
   await p.locator('#watchJump').click();
   assert.equal(await p.evaluate(()=>document.activeElement.id),'watchHeading');
   assert.match(await p.innerText('#watchCounts'),/5 of 45 guides to check/);
   assert.match(await p.innerText('#watchFlags'),/Budějovická · Lift 398[\s\S]*In service[\s\S]*Out of service[\s\S]*Reports differ/);
   assert.match(await p.innerText('#watchFlags'),/Lift 012[\s\S]*Both reported an outage/);
   await p.locator('#compareSnapshots').uncheck();
   assert.match(await p.innerText('#watchCounts'),/4 of 45 guides to check/);
   assert.doesNotMatch(await p.innerText('#watchFlags'),/398|Both reported/);
   await p.locator('#compareSnapshots').check();
   await p.locator('#watchGaps summary').click();
   assert.equal(await p.locator('#watchList .watchRow').count(),3);
   assert.match(await p.innerText('#watchList'),/Radlická[\s\S]*369[\s\S]*417/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#watchGaps summary').click();
   await p.locator('#exitJump').click();
   assert.equal(await p.evaluate(()=>document.activeElement.id),'exitHeading');
   assert.match(await p.innerText('#exitVerdict'),/Exit 6 missing/);
   assert.equal(await p.locator('#exitOriginal span').count(),2);
   await p.selectOption('#exitChoice','1');
   assert.match(await p.innerText('#exitVerdict'),/Exit 6 missing.*Exit 1 absent/);
   assert.equal(await p.locator('#exitProof .attention').count(),2);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.selectOption('#exitChoice','2');
   assert.match(await p.innerText('#exitVerdict'),/Same exit numbers/);
   assert.equal(await p.locator('#exitProof .attention').count(),0);
   await p.selectOption('#exitChoice','0');
   await p.locator('#archiveJump').click();
   assert.equal(await p.evaluate(()=>document.activeElement.id),'pairSummary');
   assert.equal(await p.locator('#pairList li').count(),1);
   assert.match(await p.innerText('#pairList'),/Westfalenhallen[\s\S]*Recommends lift 2[\s\S]*Lift 2 listed out/);
   await p.locator('#allNumbers').check();
   assert.equal(await p.locator('#pairList li').count(),4);
   assert.equal(await p.locator('#pairList .checkPair').count(),1);
   assert.match(await p.innerText('#pairList'),/Westfalenpark[\s\S]*Different stations/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#allNumbers').uncheck();
   await p.locator('#readerRetests summary').click();
   assert.match(await p.innerText('#readerRetests'),/from 3 to 1[\s\S]*from 6 to 1/);
   await p.locator('#readerRetests summary').click();
   await p.locator('#revisedCases summary').click();
   assert.equal(await p.locator('#revisionChoice option').count(),9);
   assert.match(await p.innerText('#versions'),/No other lift ID recommended[\s\S]*Lift 865/);
   await p.selectOption('#revisionChoice','5');
   assert.match(await p.innerText('#versions'),/Lift 716 and lift 717[\s\S]*No other lift ID recommended/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#revisedCases summary').click();
   await shot('impact-'+p.viewportSize().width);
   assert.match(await p.innerText('.iTiming'),/109 estimates expired and 24 scheduled/);
   await p.locator('#expiryExample').click();await loaded();
   await p.waitForSelector('#sourceChange details[open]');
   assert.match(await p.innerText('#sourceChange'),/Estimates expired · no new notice/);
   assert.doesNotMatch(await p.innerText('#workspace'),/Wood Island/);
   assert.equal(await p.locator('#sourceChange li').count(),2);
   await p.locator('#next').click();await loaded();
   assert.match(await p.innerText('#sourceChange'),/published wording changed/);
   await p.locator('#times button').first().click();await loaded();
   assert.equal(await p.locator('#sourceChange').isVisible(),false);
   assert.doesNotMatch(await p.innerText('#workspace'),/Wood Island/);
   await p.locator('#impactTab').click();
   await p.waitForSelector('#queueGo');
   await p.locator('#queueGo').click();await loaded();
   assert.equal(await p.inputValue('#cases'),'maverick');
   if(p.url().startsWith('file:')){
     assert.match(await p.innerText('#drafts .secondLook'),/courtyard lift/);
     assert.equal(await p.locator('#drafts .hold').count(),2);
     await p.locator('#drafts .secondLook summary').click();
     assert.match(await p.innerText('#drafts .secondLook'),/No hold was added/);
   }
 }
 async function tour(){
   await p.locator('#help').click();
   assert.equal(await p.locator('#guide').isVisible(),true);
   await p.keyboard.press('Escape');
   assert.equal(await p.locator('#guide').isVisible(),false);
   await p.locator('#help').click();
   await p.locator('#tourStart').click();await loaded();
   assert.equal(await p.locator('#times button').first().getAttribute('aria-pressed'),'true');
   await p.locator('#play').click();
   await p.locator('#times button').nth(1).locator('strong').click();await loaded();
   assert.match(await p.locator('#headline').innerText(),/circular detour/);
   assert.equal(await p.locator('#drafts .unchanged:visible').count(),0);
   await p.locator('#showOther').click();
   assert.equal(await p.locator('#drafts .unchanged:visible').count(),p.url().startsWith('file:')?3:4);
   await p.locator('#showOther').click();
   await p.locator('#help').click();
   await p.evaluate(()=>{
     document.querySelector('#tourTry').click();
     if(!document.querySelector('.labRow')&&!document.querySelector('#challenge').hidden)
       throw Error('Edit available before notices loaded');
     if(setupLab()!==setupLab())throw Error('Two simultaneous example requests');
     document.querySelector('#labTab').click();
   });
   await p.waitForSelector('#breakCycle');await p.locator('#reviewTab').click();
   await p.evaluate(()=>window.scrollTo(0,0));
 }
 await shot('desk');await verifyImpact();await tour();
 await tryLab();
 await p.locator('#copyToLab').click();
 assert.match(await p.locator('#verdict').innerText(),/965 → 966 → 965/);
 await p.locator('#reviewTab').click();
 await p.locator('#evidence summary').first().click();
 await p.locator('#check').click();await loaded();
 assert.match(await p.locator('#check').innerText(),/Undo/);
 await p.reload();await loaded();
 assert.match(await p.locator('#check').innerText(),/Undo/);
 await p.locator('#next').click();await loaded();
 assert.match(await p.locator('#check').innerText(),/Mark/);
 assert.doesNotMatch(await p.locator('#workspace').innerText(),/Wood Island/);
 await p.locator('#next').click();await loaded();
 assert.match(await p.locator('#action').innerText(),/Wood Island/);
 await p.locator('#edit').click();await loaded();
 await p.locator('#draftInput').fill('Use Lift 966. <script>alert(1)</script>');
 await p.locator('#scratch button').click();await loaded();
 assert.equal(await p.locator('#drafts script').count(),0);
 await p.locator('#edit').click();await loaded();
 const [download]=await Promise.all([p.waitForEvent('download'),p.locator('#save').click()]);
 const exported=JSON.parse(require('node:fs').readFileSync(await download.path(),'utf8'));
 assert.equal(exported.status,'updated');
 await p.locator('#reportTab').click();await p.waitForSelector('.scoreRow');await shot('results');
 await p.locator('#baselineStudy>summary').click();assert.match(await p.locator('#report').innerText(),/Plus Pinecone · hybrid/);
 assert.equal(await p.locator('#recent details').count(),2);
 await p.locator('#incidenceStudy>summary').click();
 await p.locator('#recent summary').first().click();
 assert.equal(await p.locator('#recent details[open] mark').count(),3);
 await p.locator('#reviewTab').click();
 await p.setViewportSize({width:390,height:844});
 for(const v of ['assembly','chinatown','quincy-adams','wonderland','maverick']){
   await p.selectOption('#cases',v);await loaded();
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
   if(v==='wonderland'||v==='chinatown')await shot(v);
   for(let i=0;i<4;i++){await p.locator('#times button').nth(i).click();await loaded();assert.equal(await p.locator('#times button').nth(i).getAttribute('aria-pressed'),'true')}
 }
 const portable=path.resolve('artifacts','Detour-Loop.html');
 if(fs.existsSync(portable)){
   const network=[];
   p.on('request',req=>{if(/^https?:/.test(req.url()))network.push(req.url())});
   await p.context().setOffline(true);
   await p.goto(require('node:url').pathToFileURL(portable).href);await loaded();
   assert.equal(await p.locator('#edit').isVisible(),false);
   assert.equal(await p.locator('#check').isVisible(),false);
   assert.equal(await p.locator('#mode').innerText(),'Replay · Pinecone');
   await shot('portable-mobile');await verifyImpact();await tour();
   for(const width of [320,375,430,768,820,960,1024,1280,1536]){
     await p.setViewportSize({width,height:890});
     assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
     await p.locator('#help').click();
     assert.equal(await p.evaluate(()=>document.querySelector('#guide').scrollWidth<=document.querySelector('#guide').clientWidth),true);
     await p.locator('.dismiss').click();
     assert.equal(await p.locator('#guide').isVisible(),false);
   }
   await p.setViewportSize({width:390,height:844});
   await tryLab(true);
   await p.setViewportSize({width:1366,height:940});
   await shot('portable');await verifyImpact();
   await p.locator('#prev').click();await loaded();
   assert.match(await p.locator('#drafts .candidate').innerText(),/courtyard lift/);
   await p.locator('#drafts .candidate summary').click();
   assert.match(await p.locator('#drafts .candidate').innerText(),/Search rank 2/);
   for(const v of ['assembly','chinatown','quincy-adams','wonderland','maverick']){
     await p.selectOption('#cases',v);await loaded();
     for(let i=0;i<4;i++){
       await p.locator('#times button').nth(i).click();await loaded();
       assert.match(await p.locator('#ack').innerText(),/Read-only replay/);
       assert.equal(await p.locator('#times button').nth(i).getAttribute('aria-pressed'),'true');
     }
   }
   const [file]=await Promise.all([p.waitForEvent('download'),p.locator('#save').click()]);
   assert.equal(JSON.parse(fs.readFileSync(await file.path(),'utf8')).recorded,true);
   await p.locator('#reportTab').click();await p.waitForSelector('.scoreRow');
   await p.locator('#baselineStudy>summary').click();assert.match(await p.locator('#report').innerText(),/Plus Pinecone · hybrid/);
   assert.deepEqual(network,[]);console.log('Portable replay passed with no HTTP requests.');
 }
 assert.deepEqual(errors,[]); console.log('Passed desktop, mobile, decisions, time gating, review export and all five replays.');
 }finally{await browser.close()}
})().finally(()=>server.kill()).catch(err=>{console.error(err);process.exitCode=1;})
