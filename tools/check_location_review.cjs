'use strict';
// Entirely local. No submissions, pilot inbox, volunteer records or external requests.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const url=pathToFileURL(path.resolve('artifacts/Location-review.html')).href;
async function test(browser,arm,width){
  const page=await browser.newPage({offline:true,viewport:{width,height:800},
    forcedColors:width===320?'active':'none',reducedMotion:'reduce'});
  const faults=[];
  page.on('pageerror',()=>faults.push('page error'));
  page.on('request',req=>{if(req.url()!==url)faults.push('unexpected request')});
  await page.addInitScript(v=>{Math.random=()=>v},arm==='A'?.25:.75);
  await page.goto(url);
  const el=s=>page.locator(s);
  const fits=async()=>assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
  const press=k=>page.keyboard.press(k);
  await fits();
  assert.ok(await el('#begin').isDisabled());
  await press('Tab');await press('Space');await press('Tab');await press('Enter');
  assert.ok(await el('#task').isVisible());
  assert.ok(await el('#next').isDisabled());
  assert.ok(await el('#heading:focus').count());
  await press('Tab');await press('Space');await press('Tab');await press('Enter');
  assert.equal(await el('#progress').innerText(),'2 of 6');
  await el('#prev').click();
  assert.equal(await el(':checked[name=choice]').getAttribute('value'),'S');
  const simulated=width===320?'UUUUUU':'MCSUCS';
  let aided=0;
  for(let i=0;i<6;i++){
    assert.equal(await el('#progress').innerText(),(i+1)+' of 6');
    assert.equal(await el('#code').textContent(),'');
    const shown=Boolean(await el('mark').count());
    assert.equal(shown,i%2===Number(arm==='B'));
    if(shown){
      aided++;
      for(const token of await el('mark').allTextContents())assert.ok((await el('#plain').innerText()).includes(token));
    }
    await el('input[value="'+simulated[i]+'"]').check();
    await fits();await el('#next').click();
  }
  assert.equal(aided,3);
  assert.ok(await el('#thanks:focus').count());
  const checksum=Array.from(simulated).reduce((n,c,i)=>n+(i+1)*({C:1,M:2,S:3,U:4})[c],arm==='A'?0:1)%10;
  assert.ok((await el('#code').textContent())===['LP1',arm,simulated,checksum].join('-'));
  await fits();
  await el('#erase').click();
  assert.equal(await el(':checked').count(),0);
  assert.equal(await el('#code').textContent(),'');
  assert.ok(await el('#begin').isDisabled());
  await el('#adult').check();await el('#begin').click();
  await el('[value=C]').check();await page.reload();
  assert.equal(await el(':checked').count(),0);
  assert.equal(await el('#code').textContent(),'');
  assert.ok(await el('#start').isVisible());
  assert.deepEqual(faults,[]);
  await page.close();
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    for(const arm of ['A','B'])for(const width of [320,1200])await test(browser,arm,width);
    console.log('Both highlight orders passed at 320 and 1200 px, keyboard, reset, checksum and offline checks.');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
