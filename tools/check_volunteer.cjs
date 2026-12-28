// Scripted QA only. No private messages, clipboard changes or participant records.
const {chromium}=require('playwright'),assert=require('node:assert/strict');
const path=require('node:path');
const url=require('node:url').pathToFileURL(path.resolve('artifacts/volunteer/index.html')).href;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try {
  for(const width of [320,390,1366]){
   const page=await browser.newPage({viewport:{width,height:880}});
   page.setDefaultTimeout(5000);
   const failures=[];
   page.on('pageerror',err=>failures.push(String(err)));
   page.on('request',req=>{if(req.url()!==url)failures.push('Unexpected request')});
   await page.context().setOffline(true);
   await page.goto(url);
   const packet=JSON.parse(await page.textContent('#examples'));
   assert.equal(packet.length,6);
   assert(packet.every(r=>Object.keys(r).sort().join(',')==='choices,text'));
   assert(await page.isDisabled('#begin'));
   await page.check('#adult'); await page.click('#begin');
   const choices=[['995'],['None'],['Unsure'],['782'],['745','744'],['None']];
   for(const [idx,items] of choices.entries()){
    assert.equal(await page.textContent('#notice'),packet[idx].text);
    assert(await page.isDisabled('#next'));
    const click=name=>page.getByRole('button',{name,exact:true}).click();
    await click('Unsure');await click('None');
    for(const name of items)await click(name);
    assert.equal(await page.locator('#options [aria-pressed=true]').count(),items.length);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    await page.click('#next');
   }
   assert.equal(await page.textContent('#code'),'DL1-20?230-2');
   await page.click('#review');assert.equal(await page.textContent('#notice'),packet[0].text);
   assert.equal(await page.locator('[aria-pressed=true]').textContent(),'995');
   await page.reload();assert(await page.isDisabled('#begin'));
   assert.deepEqual(failures,[]);await page.close();
  }
  console.log('Six notices, multiple choices, exclusions, code checksum and restart verified at 320, 390 and 1366 px.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
