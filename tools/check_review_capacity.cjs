// Check the public evidence without submitting data or loading a provider.
'use strict';
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
const live=process.argv.includes('--published');
const file=path.resolve('artifacts/Review-window.html');
const target=live?'https://saimanas2106.github.io/detour-loop/window/':pathToFileURL(file).href;
const expected=JSON.parse(fs.readFileSync('data/review-capacity.json','utf8'));
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 const errors=[];
 try{
  const p=await browser.newPage({offline:!live});
  p.setDefaultTimeout(7500);
  p.on('pageerror',e=>errors.push(e.message));
  p.on('request',req=>{if(req.url()!==target||req.method()!=='GET'||req.resourceType()!=='document')errors.push('Unexpected request')});
  for(const width of [1270,960,760,390,320]){
   await p.setViewportSize({width,height:960});
   const response=await p.goto(target);
   if(live)assert.ok((await response.body()).equals(fs.readFileSync(file)));
   const fit=async()=>assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
   await fit();
   assert.equal(await p.innerText('#n'),'16');
   assert.match(await p.innerText('#story'),/6m 26s/);
   assert.ok(await p.locator('.tags i').evaluateAll(nodes=>nodes.length===4&&nodes.every(n=>n.getBoundingClientRect().height>0)));
   if(width===1270&&!live)await p.screenshot({path:'artifacts/review-window.png',fullPage:true});
   await p.locator('#try').press('Enter');
   assert.equal(await p.innerText('#n'),'12');
   assert.match(await p.innerText('#story'),/No check/);
   await p.locator('summary').press('Enter');
   await fit();
   await p.locator('#both').press('Space');
   assert.equal(await p.innerText('#n'),'11');
   assert.equal(await p.locator('#rows tr').count(),14);
   await p.locator('#duration').selectOption('0');
   await p.locator('#choose-starts').press('Enter');
   assert.equal(await p.innerText('#n'),'14');
   await fit();
   await p.locator('#duration').selectOption('900');
   assert.match(await p.innerText('#story'),/withdrawn/);
   if(width===1270||width===320){
    const checked=await p.evaluate(expected=>{
     let n=0;
     const get=id=>document.getElementById(id);
     for(const [group,durations] of Object.entries(expected)){
      get('both').checked=group==='reciprocal';
      for(const [duration,methods] of Object.entries(durations)){
       get('duration').value=duration;
       for(const [key,r] of Object.entries(methods)){
        const button=get('choose-'+key);
        button.click();
        if(button.getAttribute('aria-pressed')!=='true'||Number(get('n').textContent)!==r.finished
           ||get('rows').children.length!==r.outcomes.length
           ||document.documentElement.scrollWidth>innerWidth)throw Error('Incorrect view '+[group,duration,key]);
        for(const cl of ['finished','changed','queued','unseen']){
         if(button.querySelectorAll('.'+cl).length!==r[cl])throw Error('Incorrect count '+cl);
        }
        n++;
       }
      }
     }
     return n;
    },expected);
    assert.equal(checked,90);
   }
  }
  await p.emulateMedia({forcedColors:'active'});
  await p.reload();
  await p.keyboard.press('Tab');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'duration');
  await p.keyboard.press('Tab');
  await p.keyboard.press('Space');
  await p.keyboard.press('Tab');
  await p.keyboard.press('Tab');
  await p.keyboard.press('Enter');
  assert.equal(await p.locator('[aria-pressed=true]').getAttribute('id'),'choose-publication');
  assert.equal(await p.innerText('#n'),'12');
  assert.deepEqual(errors,[]);
  console.log(live?'Published':'Offline','replay verified at five widths, including all 90 settings on desktop and phone, plus keyboard controls.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
