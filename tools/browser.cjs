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
     await p.fill('#noticeText','♿ Wheelchairs are available at the terminal. Let us know your needs when you book.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#adviceFinding');
     assert.match(await p.innerText('#adviceFinding'),/both sentences.*Wheelchairs.*Let us know.*advance notice/s);
     assert.equal(await p.locator('#passengerCue').count(),0);
     await p.fill('#noticeText','♿ Een rolstoel. <img src=x>');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#passengerCue');
     assert.match(await p.innerText('#passengerCue'),/Optional check.*“rolstoel”/s);
     assert.equal(await p.locator('#noticeResult img,#conditionFinding,#adviceFinding').count(),0);
     for(const [text,reason] of [
       ['Bruk knappen ved døren hvis du har rullestol.',/signalling the driver/],
       ['Ta bussen hvis du trenger heis.',/travel recommendation applies to/],
       ['For å reise med rullestol må du kunne gå om bord.',/Check the boarding requirement/],
       ['Adkomst med rullestol går via heis, maks. 180 kg.',/Check the weight limit/],
       ['Rullestolbrukere benytter inngang 7.',/entrance and the passenger/],
       ['Galleriet er ikke tilgjengelig for rullestolbrukere.',/access restriction and the place/],
       ['Rullestolens bredde kan ikke være over 85 cm.',/measurements and limits/],
       ['Rullestolbrukere må sitte på rad 11.',/Keep the assigned seating/],
       ['Dersom du trenger heis, kan du gå via hagen.',/travel recommendation applies to/],
       ['Rullestoler må festes før avgang.',/wheelchair securement/]
     ]){
       await p.fill('#noticeText',text);
       await p.locator('#noticeRead').click();
       await p.waitForSelector('#adviceFinding');
       assert.match(await p.innerText('#adviceFinding'),reason);
       assert.equal(await p.locator('#passengerCue').count(),0);
     }
     await p.fill('#noticeText','エレベーターの休止日時\n午前１０時\n対象号機\n９号機、１２号機\n３号機');
     await p.locator('#noticeRead').click();
     await p.locator('#noticeResult').getByText('Reported unavailable in this text',{exact:true}).first().waitFor();
     assert.match(await p.innerText('#noticeResult'),/Reported unavailable in this text · 12, 3, 9/);
     await p.fill('#noticeText','🚇 エレベーター③号機～⑫号機は停止します。');
     await p.fill('#liftDraft','5');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftRanges');
     assert.match(await p.innerText('#liftRanges'),/Closure · ③号機～⑫号機/);
     assert.match(await p.innerText('#liftFinding'),/Lift 5 falls inside/);
     await p.fill('#liftDraft','');
     const phaseA='エレベーター０３号機は６月１日～８日運転停止、１１号機をご利用ください。';
     const phaseB='エレベーター１１号機は６月８日～１５日運転停止、０３号機をご利用ください。';
     await p.fill('#noticeText',phaseA+phaseB);
     await p.fill('#noticeDraft',phaseA+phaseB.replace('８日','９日'));
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#phaseMismatch');
     assert.match(await p.innerText('#phaseOverlap'),/03, 11/);
     assert.equal(await p.locator('#workPeriods .periodRow').count(),2);
     await p.selectOption('#traceLift','11');
     assert.deepEqual(await p.locator('#workPeriods .traceRole').allTextContents(),['Lift 11 · suggested','Lift 11 · affected']);
     await p.fill('#noticeDraft','');
     await p.fill('#noticeText','エレベーター⑤号機の工事期間中、⑫号機をご利用ください。');
     await p.locator('#noticeRead').click();
     await p.getByText('During work · exact dates unconfirmed',{exact:true}).waitFor();
     assert.equal(await p.locator('#phaseMismatch,#phaseOverlap').count(),0);
     await p.fill('#noticeText','駅エレベーター（０９号機）は運転休止です。５号機、８号機をご利用ください。');
     await p.locator('#noticeRead').click();
     await p.locator('#noticeResult').getByText(/駅エレベーター/).first().waitFor();
     const japanese=await p.innerText('#noticeResult');
     assert.match(japanese,/Reported unavailable in this text · 09/);
     assert.match(japanese,/Suggested by the text · 5, 8/);
     await p.fill('#noticeText','エレベーターの使用停止期間\n０７号機\n３月１２日～１６日');
     await p.locator('#noticeRead').click();
     await p.locator('#noticeResult').getByText(/エレベーターの使用停止期間/).first().waitFor();
     assert.match(await p.innerText('#noticeResult'),/Reported unavailable in this text · 07/);
     await p.fill('#noticeText','使用禁止のエレベーター（７号機）をご利用ください。エレベーター３号機をご使用ください。');
     await p.locator('#noticeRead').click();
     await p.locator('#noticeResult #statusScope').waitFor();
     assert.match(await p.textContent('#noticeResult #statusScope'),/使用禁止のエレベーター/);
     const veto=await p.innerText('#noticeResult');
     assert.match(veto,/Suggested by the text · 3(?![0-9,])/);
     assert.doesNotMatch(veto,/Suggested by the text · 7/);
     await p.fill('#noticeText','エレベーター（２・４号機）の工事中は１台のみの運転となります。\n２・４号機の工事\nもう一方のエレベーターを運転します。');
     await p.locator('#noticeRead').click();
     await p.locator('#partialService').waitFor();
     assert.match(await p.innerText('#partialService'),/2, 4 · 1 of 2 in service.*take turns/s);
     assert.doesNotMatch(await p.innerText('#noticeResult'),/Reported unavailable in this text/);
     await p.fill('#noticeText','Bussene har egne rullestolplasser og lavgulv.');
     await p.locator('#noticeRead').click();
     await p.locator('#noticeResult').getByText(/Bussene har egne/).first().waitFor();
     assert.equal(await p.locator('#passengerCue,#conditionFinding,#adviceFinding').count(),0);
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
   await p.selectOption('#noticeChoice','16');
   assert.match(await p.innerText('#stepFinding'),/Check lift step 2/);
   assert.equal(await p.locator('#stepFinding .atChange').count(),2);
   assert.equal(await p.locator('#noticeResult .suggested').count(),0);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'steps-'+surface+'-'+p.viewportSize().width+'.png')});
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#stepFinding'),/Check lift step 3/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#stepFinding'),/platform references changed[\s\S]*6\/7.*3\/4/);
   await p.selectOption('#draftVariant','3');
   assert.match(await p.innerText('#stepFinding'),/steps match[\s\S]*Hold for review/);
   if(!p.url().startsWith('file:')){
     await p.fill('#noticeDraft','Do not take the lift down.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#stepFinding');
     assert.match(await p.innerText('#stepFinding'),/manually/);
   }
   await p.selectOption('#noticeChoice','17');
   assert.match(await p.innerText('#proseFinding'),/Check lift 12 in the draft/);
   assert.deepEqual(await p.locator('#proseFinding tbody td').allTextContents(),['12','37Check','37','12Check']);
   assert.equal(await p.locator('#noticeResult .affected').innerText(),'12');
   assert.equal(await p.locator('#noticeResult .suggested').innerText(),'37');
   if(surface==='portable')assert.match(await p.innerText('#draftPreview'),/Use lift 12/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'prose-'+surface+'-'+p.viewportSize().width+'.png')});
   assert.match(await p.innerText('#proseProof'),/printed numbers caught 0.*instructions caught 132/);
   await p.locator('#proseProof summary').click();
   assert.match(await p.innerText('#proseProof'),/previous reader also distinguished 132[\s\S]*matched in 132 of 132/);
   await p.selectOption('#draftVariant','1');
   assert.equal(await p.locator('#proseFinding .changed').count(),1);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#proseFinding'),/manually/);
   await p.selectOption('#draftVariant','3');
   assert.match(await p.innerText('#proseFinding'),/IDs match[\s\S]*Hold for review/);
   if(surface==='local'){
     const sentence='Lift 71 is unavailable. Use lift 02. <img src=x>';
     await p.fill('#noticeText','Lift 02 is unavailable. Use lift 71.');
     await p.fill('#noticeDraft',sentence);
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#proseFinding .changed');
     assert.match(await p.innerText('#proseFinding'),/Check lift 02/);
     assert.equal(await p.locator('#proseProof').count(),0);
     assert.equal(await p.locator('#noticeResult img').count(),0);
     await p.locator('#help').click();
     await p.locator('#tryCopy').click();
     await p.waitForFunction(()=>document.activeElement?.id==='noticeText');
     assert.equal(await p.inputValue('#noticeDraft'),sentence);
   }
   await p.selectOption('#noticeChoice','17');
   await p.locator('#tryDirections').click();
   assert.equal(await p.inputValue('#noticeChoice'),'18');
   assert.match(await p.innerText('#assignmentFinding'),/switched two instructions/);
   assert.deepEqual(await p.locator('.assignmentRow mark').allTextContents(),['23','41']);
   assert.match(await p.locator('.assignmentRow.edited').innerText(),/To exit, take lift 41/);
   assert.deepEqual(await p.locator('#instructionProof tbody td').allTextContents(),['43 / 73','23 / 62','73 / 73','0 / 62']);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'assignment-'+surface+'-'+p.viewportSize().width+'.png')});
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#assignmentFinding'),/A lift changed/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#assignmentFinding'),/assignments match[\s\S]*Hold for review/);
   await p.selectOption('#draftVariant','3');
   assert.match(await p.innerText('#assignmentFinding'),/manually/);
   if(surface==='local'){
     const src='🚇 Take elevator 42 to the plaza. Take elevator 32 to the bridge. Then take the lift down to the train. <img src=x>';
     await p.fill('#noticeText',src);
     await p.fill('#noticeDraft',src.replace('42','XX').replace('32','42').replace('XX','32'));
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#assignmentFinding');
     assert.deepEqual(await p.locator('.assignmentRow mark').allTextContents(),['42','32']);
     assert.match(await p.innerText('#stepFinding'),/manually/);
     assert.equal(await p.locator('#noticeResult img,#instructionProof').count(),0);
   }
   await p.selectOption('#noticeChoice','18');
   await p.locator('#tryGroup').click();
   assert.equal(await p.inputValue('#noticeChoice'),'20');
   assert.equal(await p.evaluate(()=>document.activeElement.id),'draftVariant');
   assert.match(await p.innerText('#proseFinding'),/Check lift 18 in the draft/);
   assert.deepEqual(await p.locator('#noticeResult .original mark.affected').allTextContents(),['14','18']);
   assert.deepEqual(await p.locator('#groupProof td').allTextContents(),['8 / 8','3 / 3','2 / 8','0 / 3','8 / 8','0 / 3']);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'groups-'+surface+'-'+p.viewportSize().width+'.png')});
   await p.locator('#groupProof summary').click();
   assert.match(await p.innerText('#groupProof'),/one notice/);
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#proseFinding'),/Check lift 14 in the draft/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#proseFinding'),/Verify the replacement[\s\S]+Hold for review/);
   await p.selectOption('#noticeChoice','21');
   assert.deepEqual(await p.locator('.periodRow strong').allTextContents(),['2 Mar 2027 to 4 Mar','5 Mar 2027 to 8 Mar']);
   assert.deepEqual(await p.locator('.otherRole').allTextContents(),['Lift 07 affected','Lift 07 suggested']);
   assert.deepEqual(await p.locator('#noticeResult .original mark.affected').allTextContents(),['07','19']);
   assert.deepEqual(await p.locator('#noticeResult .original mark.suggested').allTextContents(),['19','07']);
   assert.deepEqual(await p.locator('.traceRole').allTextContents(),['Lift 19 · suggested','Lift 19 · affected']);
   assert.match(await p.innerText('#noticeResult .original'),/2027年3月2日至3月4日[\s\S]*2027年3月5日至3月8日/);
   assert.match(await p.innerText('#workPeriods'),/Hold for a date check/);
   assert.doesNotMatch(await p.innerText('#noticeResult'),/Suggested by the text|eligibility and contact/);
   await p.selectOption('#traceLift','07');
   assert.deepEqual(await p.locator('.traceRole').allTextContents(),['Lift 07 · affected','Lift 07 · suggested']);
   assert.deepEqual(await p.locator('.otherRole').allTextContents(),['Lift 19 suggested','Lift 19 affected']);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'periods-'+surface+'-'+p.viewportSize().width+'.png')});
   if(surface==='local'){
     const input=await p.inputValue('#noticeText');
     await p.fill('#noticeText','🚇 '+input.replaceAll('2027年','116年'));
     await p.fill('#liftDraft','19');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#liftFinding');
     assert.deepEqual(await p.locator('.periodRow strong').allTextContents(),['116年3月2日至3月4日','116年3月5日至3月8日']);
     assert.match(await p.innerText('#liftFinding'),/Hold for verification. Check the ID for the intended date/);
     assert.doesNotMatch(await p.innerText('#noticeResult'),/Missing from the draft/);
   }
   await p.selectOption('#noticeChoice','22');
   assert.equal(await p.locator('#workPeriods').count(),0);
   assert.match(await p.innerText('#proseFinding'),/Check the missing condition[\s\S]*Both passages name lift 27/);
   assert.match(await p.innerText('#conditionFinding'),/only if a station attendant is present/);
   assert.deepEqual(await p.locator('#proseFinding td').allTextContents(),['08','08','27','27']);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'qualifiers-'+surface+'-'+p.viewportSize().width+'.png')});
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#proseFinding'),/The condition may have changed/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#proseFinding'),/keeps the condition[\s\S]*Hold for review/);
   await p.selectOption('#draftVariant','3');
   assert.match(await p.innerText('#proseFinding'),/Check lift 08 in the draft/);
   await p.selectOption('#noticeChoice','23');
   assert.match(await p.innerText('#proseFinding'),/The draft moves the lift/);
   assert.deepEqual(await p.locator('#proseFinding td').allTextContents(),['7-01, 7-02','7-01, 7-02','platforms 4A to 4B','platform 6Check']);
   assert.deepEqual(await p.locator('#noticeResult .original mark.affected').allTextContents(),['7-01','7-02']);
   assert.deepEqual(await p.locator('#noticeResult .original mark.location').allTextContents(),['platforms 4A to 4B']);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'access-'+surface+'-'+p.viewportSize().width+'.png')});
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#proseFinding'),/missing access condition/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#proseFinding'),/Check lift 7-02 in the draft/);
   await p.selectOption('#draftVariant','3');
   assert.equal(await p.locator('#proseFinding .changed').count(),0);
   assert.match(await p.innerText('#proseFinding'),/The lift location matches[\s\S]+Hold for review/);
   await p.selectOption('#draftVariant','-1');
   assert.match(await p.innerText('#accessFinding'),/platforms 4A to 4B/);
   await p.selectOption('#noticeChoice','24');
   assert.match(await p.innerText('#proseFinding'),/changes who uses each lift/);
   assert.deepEqual(await p.locator('#proseFinding tbody th').allTextContents(),['Passengers needing assistance','Passengers with luggage']);
   assert.deepEqual(await p.locator('#proseFinding td').allTextContents(),['12','1Check','1','12Check']);
   assert.deepEqual(await p.locator('#noticeResult .original mark.suggested').allTextContents(),['①','⑫']);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'access-people-'+surface+'-'+p.viewportSize().width+'.png')});
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#proseFinding'),/missing condition/);
   await p.selectOption('#draftVariant','2');
   assert.equal(await p.locator('#proseFinding .changed').count(),0);
   assert.match(await p.innerText('#noticeResult'),/Hold for review/);
   await p.selectOption('#noticeChoice','25');
   assert.match(await p.innerText('#proseFinding'),/Check staff access to lift 21/);
   for(const [role,id] of [['staff','21'],['goods','31'],['affected','17'],['suggested','04']]){
     assert.deepEqual(await p.locator('#noticeResult .original mark.'+role).allTextContents(),[id]);
   }
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'purpose-'+surface+'-'+p.viewportSize().width+'.png')});
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#proseFinding'),/Check deliveries via lift 31/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#proseFinding'),/missing condition/);
   await p.selectOption('#draftVariant','3');
   assert.match(await p.innerText('#noticeResult'),/Hold for review/);
   await p.selectOption('#noticeChoice','26');
   assert.match(await p.innerText('#manualNumberReview'),/delivery instructions/);
   assert.match(await p.innerText('#proseFinding'),/Check lift 8 in the draft/);
   assert.deepEqual(await p.locator('#noticeResult .original mark.suggested').allTextContents(),['７','９']);
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#proseFinding'),/numbers changed/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#noticeResult'),/Hold for review/);
   await p.selectOption('#noticeChoice','27');
   assert.equal(await p.locator('#manualNumberReview').count(),0);
   assert.match(await p.innerText('#proseFinding'),/Check deliveries via lift 08/);
   assert.deepEqual(await p.locator('#noticeResult .original mark.goods').allTextContents(),['08','12']);
   assert.deepEqual(await p.locator('#noticeResult .original mark.suggested').allTextContents(),['04']);
   await p.locator('#noticeCheck').screenshot({path:path.join(dir,'layout-'+surface+'-'+p.viewportSize().width+'.png')});
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#proseFinding'),/missing condition/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#noticeResult'),/Hold for review/);
   await p.selectOption('#noticeChoice','28');
   assert.match(await p.innerText('#proseFinding'),/The draft moves the lift/);
   assert.deepEqual(await p.locator('#noticeResult .original mark.location').allTextContents(),['lobby by platform 4']);
   await p.selectOption('#draftVariant','1');
   assert.match(await p.innerText('#proseFinding'),/missing access condition/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#noticeResult'),/Hold for review/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   if(surface==='local'){
     await p.fill('#noticeText','From the east gate: Take lift 51.\nOn foot: Take lift 17.');
     await p.fill('#noticeDraft','On foot: Take lift 51.\nFrom the east gate: Take lift 17.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#proseFinding .arrivalTable');
     assert.match(await p.innerText('#proseFinding'),/switches the lifts/);
     assert.deepEqual(await p.locator('#proseFinding .routeTag').allTextContents(),['Changed','Changed']);
     await p.fill('#noticeText','🚈 From the side gate, take lift 08. From the front gate, take lift 21. <img src=x>');
     await p.fill('#noticeDraft','Take lift 08 or lift 21.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#entryFinding');
     assert.deepEqual(await p.locator('#entryFinding mark').allTextContents(),['From the side gate','From the front gate']);
     assert.equal(await p.locator('#noticeResult img').count(),0);
     await p.fill('#noticeText','🚇 Take lift ０１. Lift ０１ is under maintenance.');
     await p.fill('#noticeDraft','Take lift 92. Lift 92 is undergoing renovation.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#workFinding');
     assert.match(await p.innerText('#workFinding'),/Notice · Lift 01.*maintenance.*Draft · Lift 92.*renovation/s);
     assert.deepEqual(await p.locator('#noticeResult mark.check').allTextContents(),['０１','０１']);
     assert.equal(await p.locator('#noticeResult mark.suggested').count(),0);
     assert.doesNotMatch(await p.innerText('#noticeResult'),/The lift IDs match/);
     await p.fill('#noticeText','LOADING DOCK INFORMATION\nUse service elevator 17.\nTake elevator 24 to the lobby.\nPassenger access\nUse elevator 42.');
     await p.fill('#noticeDraft','');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#workFinding');
     assert.match(await p.innerText('#workFinding'),/Lift 17.*delivery instructions.*Lift 24/s);
     assert.deepEqual(await p.locator('#noticeResult mark.suggested').allTextContents(),['42']);
     await p.fill('#noticeText','Follow the sign “access to R6-K3” where you can take lift 11 to the second floor.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#workFinding');
     assert.match(await p.innerText('#workFinding'),/Code R6K3.*appears on a sign/s);
     assert.deepEqual(await p.locator('#noticeResult mark.suggested').allTextContents(),['11']);
     await p.fill('#noticeText','Take lift 55 to level 3 (swipe access required). Take lift 08.');
     await p.fill('#noticeDraft','Take lift 55 to level 3. Take lift 08.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#proseFinding');
     assert.match(await p.innerText('#proseFinding'),/missing condition/i);
     await p.fill('#noticeText','Lift B7 is operational and available.');
     await p.fill('#noticeDraft','');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#availabilityFinding');
     assert.equal(await p.locator('#workFinding').count(),0);
     assert.match(await p.innerText('#availabilityFinding'),/Lift B7 is operational/);
     await p.fill('#noticeText','🚇 <img src=x> 출입구 ０６ / 13층');
     await p.fill('#noticeDraft','');
     await p.locator('#noticeRead').click();
     await p.locator('#manualNumberReview summary').click();
     assert.deepEqual(await p.locator('#manualNumberReview li strong').allTextContents(),['０６','13']);
     assert.equal(await p.locator('#noticeResult img').count(),0);
     await p.fill('#noticeText','🚇 Visitors with <img src=x>: Use lift ⑫.');
     await p.fill('#noticeDraft','🚇 Visitors with <img src=x>: Use lift ①.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#proseFinding tbody th');
     assert.match(await p.innerText('#proseFinding'),/<img src=x>/);
     assert.equal(await p.locator('#noticeResult img').count(),0);
     await p.fill('#noticeText','Lift 07 will be available for levels 2–5. Lift 09 is closed only if testing begins.');
     await p.fill('#noticeDraft','');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#statusScope');
     assert.match(await p.innerText('#availabilityFinding'),/levels 2–5/);
     assert.match(await p.innerText('#statusScope'),/only if testing/);
     assert.doesNotMatch(await p.innerText('#noticeResult'),/Reported unavailable/);
     await p.fill('#noticeText','🚇 If the <img src=x> ramp is closed, use lift 19.');
     await p.locator('#noticeRead').click();
     await p.waitForSelector('#conditionFinding');
     assert.match(await p.innerText('#conditionFinding'),/<img src=x>/);
     assert.equal(await p.locator('#noticeResult img').count(),0);
   }
   await p.selectOption('#noticeChoice','19');
   assert.equal(await p.locator('#conditionFinding').count(),0);
   assert.match(await p.innerText('#supportFinding'),/load limit, the time estimate, staff assistance/);
   await p.selectOption('#draftVariant','1');
   assert.doesNotMatch(await p.innerText('#supportFinding'),/staff assistance/);
   await p.selectOption('#draftVariant','2');
   assert.match(await p.innerText('#supportFinding'),/Check the stairlift/);
   await p.selectOption('#draftVariant','3');
   assert.match(await p.innerText('#supportFinding'),/wording changed[\s\S]*load limit/);
   await p.locator('#noticeResult .exitFinding summary').click();
   assert.match(await p.innerText('#noticeResult .exitFinding'),/145kg/);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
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
   assert.match(await p.innerText('#noticeResult .original'),/Use the other lift near platform 1/);
   assert.equal(await p.locator('#noticeResult .location').innerText(),'platform 1');
   assert.match(await p.innerText('#accessFinding'),/Lift location to verify[\s\S]+platform 1/);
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
   await p.locator('#reviewTab').click();
   await p.locator('#cases').selectOption('maverick');await loaded();
   await p.locator('#times button').nth(1).click();await loaded();
   assert.match(await p.innerText('#reviewDue'),/07:02:24.*965 & 966/);
   await p.locator('#whyTime').click();
   await p.waitForSelector('#scheduleResult');
   assert.equal(await p.evaluate(()=>document.activeElement.id),'timeHeading');
   assert.match(await p.innerText('.scheduleStory'),/13 seconds/);
   assert.match(await p.innerText('.scheduleStory'),/07:47:00/);
   assert.match(await p.innerText('.scheduleStory'),/11m 26s/);
   assert.match(await p.innerText('.scheduleStory'),/hourly check at 08:00/);
   const hits=()=>p.locator('#scheduleResult .clockBar b').allTextContents();
   assert.deepEqual(await hits(),['14 / 19','18 / 19','19 / 19']);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#scheduleStudy').screenshot({path:path.join(dir,'schedule-'+p.viewportSize().width+'.png')});
   await p.locator('#responseLag').selectOption('1');
   assert.deepEqual(await hits(),['14 / 19','18 / 19','17 / 19']);
   await p.locator('#intervalSize').selectOption('5');
   await p.locator('#responseLag').selectOption('5');
   assert.deepEqual(await hits(),['17 / 19','18 / 19','16 / 19']);
   await p.locator('#loopsOnly').check();
   assert.deepEqual(await hits(),['14 / 14','13 / 14','13 / 14']);
   assert.match(await p.innerText('#scheduleResult'),/1 fewer than regular checks/);
   await p.locator('#responseLag').selectOption('15');
   assert.deepEqual(await hits(),['14 / 14','13 / 14','11 / 14']);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#reviewTab').click();
   await p.locator('#help').click();
   await p.locator('#tryCopy').click();
   await p.waitForSelector('#proseFinding');
   assert.equal(await p.inputValue('#noticeChoice'),'17');
   assert.equal(await p.evaluate(()=>document.activeElement.id),'draftVariant');
   await p.locator('#noticeCheck>summary').click();
   await p.locator('#reviewTab').click();
   await p.locator('#compareQueue').click();
   await p.waitForSelector('#queueSummary');
   const log=p.locator('#promptReport article');
   assert.equal(await log.count(),2);
   assert.match(await log.first().innerText(),/4\s+fewer full-text/);
   assert.match(await log.last().innerText(),/1,698\s+fewer full-text/);
   await p.locator('#promptProof').screenshot({path:path.join(dir,'prompts-'+p.viewportSize().width+'.png')});
   await p.locator('#skipWithdrawals').uncheck();
   assert.match(await log.first().innerText(),/1,746\s+fewer full-text/);
   assert.match(await log.last().innerText(),/3,492\s+fewer full-text/);
   await log.first().locator('summary').click();
   assert.match(await log.first().innerText(),/1,856 timing checks/);
   await log.first().locator('summary').click();
   await p.locator('#skipWithdrawals').check();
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
   assert.equal(await p.locator('#reviewDue').isVisible(),false);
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
   await p.locator('#depthJump').click();
   await p.waitForSelector('#depthCase li');
   await p.locator('#depthClose').click();
   assert.equal(await p.evaluate(()=>document.activeElement.id),'depthJump');
   await p.locator('#queueGo').click();await loaded();
   assert.equal(await p.inputValue('#cases'),'maverick');
   if(p.url().startsWith('file:')){
     assert.match(await p.innerText('#drafts .secondLook'),/courtyard lift/);
     assert.equal(await p.locator('#drafts .hold').count(),2);
     await p.locator('#drafts .secondLook summary').click();
     assert.match(await p.innerText('#drafts .secondLook'),/No hold was added/);
   }
 }
 async function depth(){
   const surface=p.url().startsWith('file:')?'portable':'local';
   const width=p.viewportSize().width;
   const modal=p.locator('#depthDialog');
   await p.locator('#help').click();
   await p.locator('#tryDepth').click();
   await p.waitForSelector('#depthCase li');
   assert.equal(await p.inputValue('#depthQuestion'),'forgeR01');
   assert.equal(await p.locator('#depthQuestion option').count(),45);
   assert.match(await p.innerText('#depthCase'),/rank 3.*lift D/s);
   assert.match(await p.innerText('#depthResult'),/25 complete · 2 partial/);
   assert.match(await p.textContent('#depthRisk'),/20 questions.*Partial answers 2.*draft 18/);
   assert.equal(await modal.evaluate(el=>el.scrollWidth<=el.clientWidth),true);
   await modal.screenshot({path:path.join(dir,'depth-'+surface+'-'+width+'.png')});
   await p.locator('#depthMore').press('Enter');
   assert.equal(await p.locator('#depthCase li').count(),3);
   assert.match(await p.innerText('#depthCase'),/All required lines/);
   assert.match(await p.innerText('#depthResult'),/27 complete · 0 partial/);
   assert.match(await p.textContent('#depthRisk'),/18 questions.*Partial answers 0/);
   assert.match(await p.innerText('.depthCompare'),/23 fewer lines.*ties.*27 complete/);
   await p.locator('#depthSecond summary').click();
   assert.match(await p.innerText('#depthCost'),/297 \/ 540 lines.*285 lines/s);
   await p.locator('#depthEvery').check();
   assert.match(await p.innerText('#depthCost'),/540 \/ 540 lines/);
   await p.locator('#depthEvery').uncheck();
   await p.selectOption('#depthMethod','combined');
   assert.match(await p.innerText('#depthResult'),/112 \/ 540/);
   await p.selectOption('#depthMethod','matched');
   assert.match(await p.innerText('#depthResult'),/112 \/ 540/);
   assert.match(await p.innerText('.depthCompare'),/23 fewer lines.*ties.*27 complete/);
   await p.selectOption('#depthMethod','third');
   await p.locator('#depthBlank').click();
   assert.match(await p.innerText('#depthCase'),/No answer in this draft/);
   await p.locator('#depthFull summary').click();
   assert.equal(await p.locator('#depthFull li:visible').count(),12);
   await p.selectOption('#depthSet','test');
   assert.equal(await p.locator('#depthQuestion option').count(),40);
   assert.match(await p.innerText('#depthCase'),/rank 6.*21:00/s);
   await p.selectOption('#depthMethod','combined');
   assert.match(await p.innerText('#depthResult'),/97 \/ 480/);
   assert.match(await p.innerText('.depthCompare'),/23 fewer lines.*ties.*23 complete/);
   assert.match(await p.innerText('#depthCost'),/258 \/ 480 lines.*273/s);
   assert.match(await p.innerText('#depthCase'),/rank 6/);
   await p.selectOption('#depthMethod','all');
   assert.match(await p.innerText('#depthResult'),/25 complete · 0 partial/);
   assert.equal(await p.locator('#depthFull').isVisible(),false);
   assert.equal(await p.locator('#depthSecond').isVisible(),false);
   assert.equal(await p.locator('#depthCase li').count(),12);
   await p.locator('#depthNext').click();
   assert.notEqual(await p.inputValue('#depthQuestion'),'glenQ06');
   if(width===320&&surface==='portable'){
     const n=await p.evaluate(()=>{
       let count=0;
       const change=(id,key)=>{
         const el=document.querySelector(id);el.value=key;el.dispatchEvent(new Event('change'));
       };
       for(const [split,report] of Object.entries(recording.research.depth)){
         change('#depthSet',split);
         for(const mode of Object.keys(report.summary)){
           change('#depthMethod',mode);
           for(const r of report.cases){
             change('#depthQuestion',r.id);
             const root=document.querySelector('#depthDialog');
             const actual=root.querySelectorAll('#depthCase li').length;
             const good=root.querySelectorAll('#depthCase .depthHit').length;
             const selected=r.choices[mode];
             if(actual!==selected.length||good!==r.expected.filter(k=>selected.includes(k)).length||
                root.scrollWidth>root.clientWidth)throw Error('Incorrect or overflowing result '+r.id+' '+mode);
             count++;
           }
         }
       }
       return count;
     });
     assert.equal(n,510);
   }
   await p.keyboard.press('Escape');
   assert.equal(await p.evaluate(()=>document.activeElement.id),'help');
 }
 async function busan(){
   const modal=p.locator('#busanDialog'), primary=p.locator('#busanChoice button');
   const width=p.viewportSize().width, portable=p.url().startsWith('file:');
   await p.locator('#help').click();
   await p.locator('#tryBusan').press('Enter');
   await p.waitForSelector('#busanBody');
   assert.equal(await p.locator('#busanStation option').count(),84);
   assert.equal(await p.locator('#busanLeg option').count(),2);
   assert.match(await p.innerText('#busanReview'),/Verify lift 2/);
   assert.equal(await p.locator('.busanHold').count(),0);
   await primary.nth(1).press('Enter');
   assert.equal(await p.locator('.busanHold').count(),2);
   assert.match(await p.innerText('#busanReview'),/Hold both instructions/);
   assert.match(await p.innerText('#busanStats'),/932.*84.*74/);
   assert.equal(await modal.evaluate(el=>el.scrollWidth<=el.clientWidth),true);
   await modal.screenshot({path:path.join(dir,'busan-'+(portable?'portable':'local')+'-'+width+'.png')});
   await p.locator('#busanSource summary').click();
   assert.match(await p.innerText('#busanRows'),/Row 1 · E-0095-01 → E-0095-02/);
   await p.selectOption('#busanLeg','1');
   assert.match(await p.innerText('#busanRows'),/Row 2 · E-0095-01 → E-0095-02/);
   await primary.last().click();
   assert.match(await p.innerText('#busanReview'),/Verify lift 1/);
   await p.locator('#busanFlag').press('Enter');
   assert.match(await p.innerText('#busanReview'),/Check the equipment identity/);
   assert.match(await p.innerText('#busanRows'),/E-0125-01.*Line 1.*Line 4/s);
   await p.locator('#busanFlag').click();
   assert.match(await p.innerText('#busanRows'),/E-0407-02.*Line 4.*Line 5/s);
   await primary.nth(1).click();
   assert.match(await p.innerText('#busanReview'),/Hold both instructions.*multiple lines/s);
   if(width===320&&portable){
     const n=await p.evaluate(()=>{
       let cases=0;
       const change=(selector,i)=>{
         const el=document.querySelector(selector);
         el.selectedIndex=i;
         el.dispatchEvent(new Event('change'));
       };
       const buttons=document.querySelectorAll('#busanChoice button');
       const root=document.querySelector('#busanDialog');
       recording.research.busan.pairs.forEach((pair,i)=>{
         change('#busanStation',i);
         pair.directions.forEach((direction,j)=>{
           change('#busanLeg',j);
           buttons.forEach((btn,idx)=>{
             btn.click();
             const cards=Array.from(root.querySelectorAll('.busanCard'));
             if(btn.getAttribute('aria-pressed')!=='true'||root.scrollWidth>root.clientWidth||
                root.querySelectorAll('.busanHold').length!==(idx===1?2:0)||
                cards.some((card,k)=>!card.innerText.includes('Row '+direction.rows[k])||
                  !card.innerText.includes('Use lift '+pair.units[1-k])||
                  card.classList.contains('busanIdle')!==(idx!==1&&idx!==k*2)))
               throw Error('Busan review disagreement '+i+' '+j+' '+idx);
             cases++;
           });
         });
       });
       return cases;
     });
     assert.equal(n,504);
   }
   await p.keyboard.press('Escape');
   assert.equal(await p.evaluate(()=>document.activeElement.id),'help');
 }
 async function shiftReview(){
   const dlg=p.locator('#shiftDialog'), pick=p.locator('#shiftSelect');
   const tag=(p.url().startsWith('file:')?'portable':'local')+'-'+p.viewportSize().width;
   await p.locator('#help').click();
   await p.locator('#tryShift').click();
   await pick.waitFor({state:'visible'});
   assert.equal(await pick.locator('option').count(),5);
   assert.match(await p.innerText('#shiftWork'),/2 of 4 issues.*4 of 4 issues/s);
   await p.locator('#shiftHold').press('Enter');
   assert.match(await p.innerText('#shiftResponse'),/ID lists match.*Restore.*03/s);
   await dlg.screenshot({path:path.join(dir,'shift-'+tag+'.png')});
   await p.locator('#shiftFix').click();
   assert.equal(await pick.inputValue(),'2');
   await p.locator('#shiftPass').click();
   assert.match(await p.innerText('#shiftResponse'),/Wording matches/);
   for(const [i,proof] of [[1,/lists differ.*lift 18/s],[3,/lists match.*crew/s],[4,/operator.*82/s]]){
     await pick.selectOption(String(i));
     await p.locator('#shiftHold').click();
     assert.match(await p.innerText('#shiftResponse'),proof);
     assert.equal(await dlg.evaluate(el=>el.scrollWidth<=el.clientWidth),true);
   }
   await p.locator('#shiftNext').press('Enter');
   assert.equal(await pick.inputValue(),'0');
   assert.match(await p.innerText('#shiftResponse'),/Restore/);
   await p.locator('#shiftField summary').press('Enter');
   await p.waitForSelector('#shiftPolicy');
   assert.match(await p.innerText('#shiftSample'),/16 publishers.*11 instructions and 5 descriptions/);
   assert.equal(await p.inputValue('#shiftPolicy'),'current');
   for(const [key,n,good,missed,extra] of [
     ['current',6,6,5,0],['combined',14,9,2,5],['keywords',12,7,4,5],['before',0,0,11,0],['all',16,11,0,5]
   ]){
     await p.selectOption('#shiftPolicy',key);
     const out=await p.innerText('#shiftLoad');
     for(const count of [n+' of 16',good+' found',missed+' missed',extra+' unnecessary'])assert.ok(out.includes(count));
     assert.equal(await p.locator('#shiftLoad .shiftBar i').count(),16);
     assert.equal(await p.locator('#shiftLoad .shiftBar i.found').count(),good);
     assert.equal(await dlg.evaluate(el=>el.scrollWidth<=el.clientWidth),true);
     if(key==='combined')assert.match(out,/8 optional checks.*3 more instructions.*Norwegian/s);
   }
   await p.locator('#shiftField summary').press('Enter');
   await p.locator('#shiftNorway summary').press('Enter');
   await p.waitForSelector('#shiftQueue table');
   assert.equal(await p.inputValue('#shiftMix'),'all');
   for(const [mix,total,before,after,holds] of [['all',6,12,11,3],['surface',4,10,9,1]]){
     await p.selectOption('#shiftMix',mix);
     const panel=p.locator('#shiftQueue');
     assert.ok((await panel.innerText()).includes(total+' of '+total+' instructions reached the editor'));
     assert.deepEqual(await panel.locator('tbody td').allTextContents(),['0',String(holds),String(total),'3','6','5','0','0']);
     assert.deepEqual(await panel.locator('tfoot td').allTextContents(),[String(before),String(after)]);
     assert.equal(await dlg.evaluate(el=>el.scrollWidth<=el.clientWidth),true);
   }
   await p.keyboard.press('Escape');
   assert.equal(await p.evaluate(()=>document.activeElement.id),'help');
 }
 async function arrival(){
   await shiftReview();
   await busan();
   await depth();
   const surface=p.url().startsWith('file:')?'portable':'local';
   const modal=p.locator('#arrivalDemo');
   const option=p.locator('#arrivalOptions button');
   const fits=async()=>assert.equal(await modal.evaluate(el=>el.scrollWidth<=el.clientWidth),true);
   await p.locator('#openArrival').click();
   await p.waitForSelector('#arrivalRepair');
   assert.equal(await option.first().getAttribute('aria-pressed'),'true');
   assert.match(await modal.innerText(),/Same lift IDs/);
   assert.deepEqual(await modal.locator('tbody td b').allTextContents(),['Lift 08','Lift 21','Lift 21','Lift 08']);
   await fits();
   await modal.screenshot({path:path.join(dir,'arrival-'+surface+'-'+p.viewportSize().width+'.png')});
   await option.nth(1).click();
   assert.deepEqual(await modal.locator('.routeTag').allTextContents(),['No match','No match']);
   await option.nth(2).click();
   assert.deepEqual(await modal.locator('.routeTag').allTextContents(),['Same','Same']);
   assert.match(await p.innerText('#arrivalResult'),/lines changed order/);
   await p.locator('#arrivalRepair').press('Enter');
   assert.match(await p.innerText('#arrivalResult'),/assignments are restored/);
   assert.match(await p.innerText('#arrivalResult'),/Hold for review/);
   assert.equal(await p.evaluate(()=>document.activeElement.id),'arrivalRepair');
   await p.locator('#arrivalRepair').press('Enter');
   assert.equal(await option.first().getAttribute('aria-pressed'),'true');
   await p.locator('#arrivalEvidence summary').click();
   assert.match(await p.innerText('#arrivalEvidence'),/72 fictional drafts/);
   assert.match(await p.innerText('#arrivalEvidence'),/missed all five access conditions/);
   assert.deepEqual(await p.locator('#arrivalLimit mark').allTextContents(),['via the west gate','using the east entrance']);
   await fits();
   await p.keyboard.press('Escape');
   assert.equal(await modal.isVisible(),false);
   assert.equal(await p.evaluate(()=>document.activeElement.id),'openArrival');
   await p.locator('#help').click();await p.locator('#tryArrival').click();
   await p.waitForSelector('#arrivalRepair');
   assert.equal(await p.locator('#guide').isVisible(),false);
   await p.locator('#arrivalClose').click();
   assert.equal(await p.evaluate(()=>document.activeElement.id),'help');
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
 await shot('desk');await arrival();await verifyImpact();await tour();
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
 await arrival();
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
   await shot('portable-mobile');await arrival();await verifyImpact();await tour();
   for(const width of [320,375,430,768,820,960,1024,1280,1536]){
     await p.setViewportSize({width,height:890});
     assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
     await p.locator('#help').click();
     assert.equal(await p.evaluate(()=>document.querySelector('#guide').scrollWidth<=document.querySelector('#guide').clientWidth),true);
     await p.locator('.dismiss').click();
     if(width===320)await arrival();
     assert.equal(await p.locator('#guide').isVisible(),false);
   }
   await p.setViewportSize({width:390,height:844});
   await tryLab(true);
   await p.setViewportSize({width:1366,height:940});
   await shot('portable');await arrival();await verifyImpact();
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
