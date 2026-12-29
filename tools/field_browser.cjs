// Local rehearsal only. No human response files are created or scored.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const folder=path.resolve('artifacts');
const source=['multilingual','linked','actions','advice','cues','nordic'].map(k=>path.join(folder,k+'-field-20261229.json'));
const url=pathToFileURL(path.join(folder,'Field-review.html')).href;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 const errors=[];
 let n=0;
 try{
  for(const width of [390,1280]){
   const page=await browser.newPage({viewport:{width,height:825},offline:true,acceptDownloads:true});
   page.setDefaultTimeout(5000);
   page.on('pageerror',()=>errors.push('Script error'));
   page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Network request')});
   await page.goto(url);
   const languages=await page.locator('#lang option').evaluateAll(options=>options.map(o=>o.value));
   assert.equal(languages.length,12);
   for(const lang of (width===390?languages:['en'])){
    const slot=width===390?'A':'B';
    await page.reload();
    await page.selectOption('#lang',lang);
    await page.selectOption('#slot',slot);
    await page.check('#agree');
    if(lang==='en'){
     const changed=JSON.parse(fs.readFileSync(source[2],'utf8'));
     changed.forEach(r=>r.text+='!');
     await page.setInputFiles('#files',{name:path.basename(source[2]),mimeType:'application/json',buffer:Buffer.from(JSON.stringify(changed))});
     await page.click('#start');
     await page.getByText('No matching source version.',{exact:false}).waitFor();
     assert.equal(await page.locator('#review').isVisible(),false);
    }
    await page.setInputFiles('#files',source);
    await page.click('#start');
    await page.waitForSelector('#progress');
    const count=Number((await page.innerText('#progress')).split(' ').pop());
    assert.ok(count>0);
    if(width===390)n+=count;
    await page.click('#next');
    assert.match(await page.innerText('#message'),/Complete all/);
    await page.fill('#passenger','none');
    await page.fill('#closed','?');
    await page.selectOption('#condition','?');
    await page.selectOption('#decision','clarify');
    await page.locator('#next').press('Enter');
    for(let i=1;i<count;i++){
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
     await page.click('#skip');
    }
    assert.equal(await page.innerText('#count'),'1 recorded, '+(count-1)+' skipped.');
    assert.equal(await page.textContent('#text'),'');
    const [download]=await Promise.all([page.waitForEvent('download'),page.click('#save')]);
    assert.equal(download.suggestedFilename(),'detour-field-'+slot+'.json');
    const out=JSON.parse(fs.readFileSync(await download.path(),'utf8'));
    assert.equal(out.slot,slot);
    assert.deepEqual(Object.values(out.answers),[{passenger:'none',closed:'?',condition:'?',decision:'clarify'}]);
    assert.equal(JSON.stringify(out).includes('"text"'),false);
    await download.delete();
   }
   await page.close();
  }
  assert.equal(n,95);
  assert.deepEqual(errors,[]);
  console.log('Offline forms passed. 95 source versions, 12 languages, two widths, tamper rejection and private export.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err.message.slice(0,250));process.exitCode=1});
