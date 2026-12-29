// Automated smoke test only. Simulated responses are never saved in the project.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const url=require('node:url').pathToFileURL(path.resolve('artifacts/Evidence-check.html')).href;
const python=process.env.PYTHON || (process.platform==='win32'?'python':'python3');
const call=(code,input)=>JSON.parse(execFileSync(python,['-B','-c','import json,sys; from tools.evidence_trial import *; '+code],{input,encoding:'utf8'}));
const correct=call('print(json.dumps([key for _,key in plan()]))');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 const records=[],errors=[];
 try{
  const page=await browser.newPage({acceptDownloads:true});
  page.setDefaultTimeout(7500);
  page.on('pageerror',err=>errors.push(String(err)));
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Network request')});
  await page.context().setOffline(true);
  for(const [form,width] of [['B',1366],['A',390],['A',320]]){
   await page.setViewportSize({width,height:900});
   await page.goto(url);
   const fit=async()=>assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   await fit();
   const payload=JSON.parse(await page.locator('#exercise').textContent());
   for(const t of payload.tasks)assert.deepEqual(Object.keys(t).sort(),['lines','pair','question','station']);
   if(width!==320)await page.screenshot({path:'artifacts/evidence-start-'+width+'.png',fullPage:true});
   await page.locator('[data-form='+form+']').press('Enter');
   for(let i=0;i<6;i++){
    const pair=(i+Number(form==='A'))%2===1, answer=correct[i];
    assert.equal(await page.locator('input[name=line]').count(),pair?2:12);
    assert.equal(await page.locator('#more').isVisible(),pair);
    await fit();
    if(i===0){
     if(width!==320)await page.screenshot({path:'artifacts/evidence-first-'+width+'.png',fullPage:true});
     await page.locator('#save').click();
     assert.equal(await page.isVisible('#warning'),true);
     await page.locator('input[value=unsure]').check();
     await page.locator('input[name=line]').first().check();
     assert.equal(await page.isChecked('input[value=unsure]'),false);
     await page.locator('input[value=absent]').check();
     assert.equal(await page.locator('input[name=line]:checked').count(),0);
     await page.evaluate(()=>{
       Object.defineProperty(document,'hidden',{value:true,configurable:true});
       document.dispatchEvent(new Event('visibilitychange'));
       if(startTime!==null)throw Error('Hidden time counted');
       delete document.hidden;document.dispatchEvent(new Event('visibilitychange'));
       if(startTime===null)throw Error('Timing did not resume');
     });
    }
    const expand=pair&&(!answer.length||answer.some(k=>!payload.tasks[i].pair.includes(k)));
    if(expand){
     const n=answer.find(k=>payload.tasks[i].pair.includes(k));
     if(n!==undefined)await page.locator('input[name=line][value="'+n+'"]').check();
     await page.locator('#more').click();
     assert.equal(await page.locator('input[name=line]').count(),12);
     if(n!==undefined)assert.equal(await page.isChecked('input[name=line][value="'+n+'"]'),true);
     await fit();
    }
    if(!answer.length)await page.locator('input[value=absent]').check();
    for(const n of answer)await page.locator('input[name=line][value="'+n+'"]').check();
    await page.locator('#save').click();
    if(i<5)await page.locator('#next').press('Enter');
   }
   const [file]=await Promise.all([page.waitForEvent('download'),page.locator('#download').click()]);
   const record=JSON.parse(fs.readFileSync(await file.path(),'utf8'));await file.delete();
   assert.equal(record.form,form);
   assert.equal(record.answers.length,6);
   assert.ok(record.answers.every(a=>a.ms>=0));
   if(width!==320)records.push(record);
   await page.locator('#clear').click();
   assert.equal(await page.locator('#download').count(),0);
   assert.match(await page.innerText('h1'),/cleared/);
   await fit();
  }
  const scores=call('print(json.dumps(report(json.load(sys.stdin),plan())))',JSON.stringify(records));
  assert.equal(scores.balanced,true);
  for(const arm of ['full','pair'])assert.equal(scores.totals[arm].verified_exact,6);
  assert.deepEqual(errors,[]);
  console.log('Both forms passed offline at 1366, 390 and 320 px. Simulated exports scored, then discarded.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
