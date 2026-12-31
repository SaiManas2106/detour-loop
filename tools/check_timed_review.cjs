// Automated smoke test only. Simulated responses are never saved in the project.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const live=process.argv.includes('--published');
const file=path.resolve('artifacts/Timed-review.html');
const url=live?'https://saimanas2106.github.io/detour-loop/review/':require('node:url').pathToFileURL(file).href;
const python=process.env.PYTHON || (process.platform==='win32'?'python':'python3');
const call=(code,input)=>JSON.parse(execFileSync(python,['-B','-c','import json,sys; from tools.timed_review import *; '+code],{input,encoding:'utf8'}));
const correct=call('print(json.dumps([key for _,key in locked()]))');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 const records=[],errors=[];
 try{
  const page=await browser.newPage({acceptDownloads:false});
  page.setDefaultTimeout(7500);
  page.on('pageerror',err=>errors.push(String(err)));
  page.on('request',req=>{if(req.url()!==url||req.method()!=='GET'||req.resourceType()!=='document')errors.push('Unexpected request')});
  await page.context().setOffline(!live);
  for(const [form,width] of [['B',1366],['A',390],['A',320]]){
   await page.setViewportSize({width,height:900});
   const response=await page.goto(url);
   if(live)assert.ok((await response.body()).equals(fs.readFileSync(file)));
   await page.evaluate(f=>{
    Math.random=()=>f==='A'?0.1:0.9;
    window.clock=500;
    performance.now=()=>window.clock;
   },form);
   const fit=async()=>assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   await fit();
   const payload=JSON.parse(await page.locator('#exercise').textContent());
   for(const t of payload.tasks)assert.deepEqual(Object.keys(t).sort(),['lines','pair','question','station']);

   assert.ok(await page.locator('#begin').isDisabled());
   assert.match(await page.locator('h1').innerText(),/Do suggestions help/);
   assert.match(await page.locator('.intro').innerText(),/short message for passengers/);
   assert.match(await page.locator('#card').innerText(),/no transit knowledge/);
   assert.equal(await page.locator('input[name=line]').count(),0);
   await page.locator('#consent').press('Space');
   await page.locator('#begin').press('Enter');
   for(let i=0;i<6;i++){
    const pair=(i+Number(form==='A'))%2===1, answer=correct[i];
    assert.equal(await page.locator('input[name=line]').count(),pair?2:12);
    assert.equal(await page.locator('#more').isVisible(),pair);
    await fit();
    if(i===0){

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
       window.clock+=45000;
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
    await page.evaluate(()=>{window.clock+=2000});
    await page.locator('#save').click();
    await page.evaluate(()=>{window.clock+=15000});
    if(i<5)await page.locator('#next').press('Enter');
   }
   await fit();
   const record=call('print(json.dumps(decode(sys.stdin.read(),locked())))',await page.locator('#response').inputValue());
   assert.equal(record.form,form);
   assert.equal(record.introduction,'TR2');
   assert.equal(record.answers.length,6);
   assert.ok(record.answers.every(a=>a.ms===2000));
   if(width!==320)records.push(record);
   await page.locator('#discard').click();
   assert.equal(await page.locator('#response').count(),0);
   assert.match(await page.innerText('h1'),/cleared/);
   await fit();
  }
  const scores=call('print(json.dumps(report(json.load(sys.stdin),locked(),verified=True)))',JSON.stringify(records));
  assert.equal(scores.balanced,true);
  assert.equal(scores.introduction,'TR2');
  for(const arm of ['full','pair'])assert.equal(scores.totals[arm].verified_exact,6);
  assert.deepEqual(errors,[]);
  assert.equal(scores.paired.ms_per_question_full_minus_assisted,0);
  console.log(live?'Published':'Offline','study passed at 1366, 390 and 320 px. Simulated responses scored and discarded.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
