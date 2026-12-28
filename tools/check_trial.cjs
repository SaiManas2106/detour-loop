// UI sanity check with known answers. No human performance is measured or saved.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const url=require('node:url').pathToFileURL(path.resolve('artifacts/Editor-check.html')).href;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try {
  const page=await browser.newPage({acceptDownloads:true});
  page.setDefaultTimeout(5000);
  await page.context().setOffline(true);
  const errors=[];
  page.on('pageerror',err=>errors.push(String(err)));
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Network request')});
  for (const form of ['A','B']){
   const width=form==='A'?390:1366;
   await page.setViewportSize({width,height:900});
   await page.goto(url);
   await page.locator('[data-version='+form+']').click();
   assert.equal(await page.locator('script').count(),1);
   const stimuli=JSON.parse((await page.locator('script').textContent()).split('const cases=')[1].split(', panel=document')[0]);
   for (let i=0;i<16;i++){
    const row=stimuli[i];
    const aided=row.assistA===(form==='A');
    assert.equal(await page.locator('#answer').inputValue(),aided?row.proposed.join(', '):'');
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    if(i===0){
     await page.locator('#answer').fill(row.source);
     await page.locator('#submit').click();
     assert.match(await page.locator('#warning').innerText(),/another lift/);
    }
    if(i===1&&form==='B')await page.locator('#unsure').click();
    else if(!row.expected.length)await page.locator('#empty').click();
    else{
     await page.locator('#answer').fill([...row.expected].reverse().join(', ').toLowerCase());
     await page.locator('#submit').click();
    }
    if(i<15)await page.locator('#next').click();
   }
   assert.equal(await page.locator('details').count(),16);
   const [file]=await Promise.all([page.waitForEvent('download'),page.locator('#download').click()]);
   const checked=JSON.parse(fs.readFileSync(await file.path(),'utf-8'));
   assert.equal(checked.form,form);
   assert.deepEqual(checked.totals.map(t=>t.n),[8,8]);
   assert.equal(checked.totals.reduce((a,t)=>a+t.exact,0),form==='A'?16:15);
   assert.equal(checked.totals.reduce((a,t)=>a+t.unsure,0),form==='A'?0:1);
   assert.equal(checked.records.every(r=>r.elapsedMs>=0),true);
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
   await file.delete();
  }
  assert.deepEqual(errors,[]);
  console.log('Both offline forms, 32 scripted answers and exports verified. No human data.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
