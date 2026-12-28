// Check the local public-facing preview without making external requests.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    const p=await browser.newPage({reducedMotion:'reduce'});
    const errors=[],network=[];
    p.on('pageerror',e=>errors.push(String(e)));
    p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,120))});
    p.setDefaultTimeout(7500);
    await p.route(/^https?:/,r=>{network.push(r.request().url().slice(0,50));return r.abort()});
    await p.goto(pathToFileURL(path.resolve('artifacts/Detour-Loop-showcase.html')).href);
    await p.waitForSelector('#workspace[aria-busy=false]');
    for(const width of [1366,1000,820,390,320]){
      await p.setViewportSize({width,height:900});
      assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
      assert.equal(await p.locator('#check').isVisible(),false);
      await p.locator('#help').focus();
      await p.keyboard.press('Enter');
      await p.waitForSelector('#film');
      await p.waitForFunction(()=>document.querySelector('#film').duration>0);
      assert.deepEqual(await p.locator('#film').evaluate(f=>[f.duration,f.videoWidth,f.videoHeight]),[76,1920,1080]);
      const transcript=p.locator('#transcript');
      await transcript.locator('summary').click();
      assert.equal(await transcript.locator('h3').count(),15);
      assert.match(await transcript.innerText(),/8,664/);
      assert.equal(await p.locator('#guide').evaluate(el=>el.scrollWidth<=el.clientWidth),true);
      await transcript.locator('summary').click();
      await p.locator('#film').evaluate(f=>{f.currentTime=70;return f.play()});
      await p.waitForFunction(()=>document.querySelector('#film').currentTime>70.1);
      await p.keyboard.press('Escape');
      await p.waitForFunction(()=>document.querySelector('#film').paused);
      await p.locator('#impactTab').click();
      await p.waitForSelector('#queueSummary');
      assert.match(await p.innerText('.iCards'),/119\.86 s → 4\.76 s/);
      assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
      await p.locator('#reviewTab').click();
      await p.waitForSelector('#drafts .secondLook');
    }
    await p.locator('#labTab').click();
    await p.locator('#breakCycle').click();
    assert.match(await p.innerText('#changes'),/Removed/);
    assert.deepEqual(errors,[]);
    assert.deepEqual(network,[]);
    console.log('Verified 76s video, 15 chapters, local scoring, read-only replay and zero HTTP requests at five widths.');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
