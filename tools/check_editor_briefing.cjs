// Rehearse both examples against the actual, standalone judge copy.
'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const file=path.resolve('artifacts/Editor-briefing.html');
const live=process.argv.includes('--published');
const preview=process.argv.includes('--preview');
const url=live?'https://saimanas2106.github.io/detour-loop/briefing/':require('node:url').pathToFileURL(file).href;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 const errors=[];
 try{
  for(const width of [1366,1000,820,390,320]){
   const page=await browser.newPage({viewport:{width,height:900},forcedColors:width===820?'active':'none'});
   page.on('pageerror',err=>errors.push(err.message));
   page.on('request',req=>{if(req.url()!==url||req.method()!=='GET'||req.resourceType()!=='document')errors.push('Unexpected request')});
   const response=await page.goto(url);
   if(live)assert.ok((await response.body()).equals(fs.readFileSync(file)));
   await page.context().setOffline(true);
   const fit=async()=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth&&
    [...document.querySelectorAll('section,details,button,.box,table')].every(x=>x.scrollWidth<=x.clientWidth+1)));
   const press=async id=>page.locator('#'+id).press('Enter');
   const snap=async suffix=>{if(preview&&[1366,390].includes(width))await page.screenshot({path:'artifacts/brief-'+width+'-'+suffix+'.png',fullPage:true})};
   await fit();
   assert.ok(await page.locator('#answer').isHidden());
   assert.ok(await page.locator('#reveal').isHidden());
   await press('keep');
   assert.match(await page.innerText('#conflictTitle'),/disagree/);
   assert.equal(await page.innerText('#suggested'),'901');
   assert.equal(await page.innerText('#unavailable'),'901');
   await fit();
   await snap('risk');
   for(const id of ['audit','safety'])await page.locator('#'+id+' summary').press('Enter');
   assert.equal(await page.locator('#versions tr').count(),8);
   assert.equal(await page.locator('#versions td.mark').count(),2);
   assert.match(await page.innerText('#misses'),/Lynn/);
   await fit();
   await press('reset');
   assert.ok(await page.locator('#reveal').isHidden());
   await press('hold');
   assert.match(await page.innerText('#conflictTitle'),/Hold confirmed/);
   await press('toValue');
   assert.equal(await page.locator('#second').getAttribute('aria-pressed'),'true');
   for(const [vote,station,correct] of [['A','glen',true],['B','forge',true],['B','glen',false],['A','forge',false]]){
    assert.equal(await page.textContent('#where'),station+' station');
    assert.doesNotMatch(await page.innerText('#pairs'),/Pinecone|BM25/i);
    await fit();
    await press('choose'+vote);
    assert.ok(await page.locator('#answerTitle').evaluate(el=>el===document.activeElement));
    assert.equal((await page.innerText('#answerTitle')).startsWith('Correct.'),correct);
    assert.match(await page.innerText('.pass small'),station==='glen'?/Pinecone/i:/BM25/);
    assert.match(await page.innerText('#totals'),/47 \/ 52/);
    assert.match(await page.innerText('#totals'),/43 \/ 52/);
    assert.match(await page.innerText('#absent'),/33 questions/);
    await fit();
    if(correct&&station==='glen')await snap('value');
    await press('nextCase');
   }
   await press('first');
   assert.equal(await page.locator('#first').getAttribute('aria-pressed'),'true');
   await page.close();
  }
  assert.deepEqual(errors,[]);
  console.log(live?'Public':'Offline','rehearsal passed at five widths, with both risk decisions and all four search decisions.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
