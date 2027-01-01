// Run from the project root after tools/showcase.py. No uploads or live service calls.
// --movie checks the optional local MP4. --published reads the approved Pages release.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const live=process.argv.includes('--published');
const play=process.argv.includes('--movie')||live;
const source=path.resolve('artifacts/Detour-Loop-showcase.html');
const film='Detour-Loop-Refined.mp4';
const base=live?'https://saimanas2106.github.io/detour-loop/demo/':pathToFileURL(source).href;
const media=new URL(film,base).href;
const digest=(bytes)=>createHash('sha256').update(bytes).digest('hex');
const filmDigest='33200667499de0fcdbbad7c71edfe972ace67537ed35ae876596245d5aa4e171';
const sizes=live?[[1366,768],[390,844]]:[[1440,900],[1366,768],[1024,768],[901,665],[900,768],[820,768],[740,760],[390,844],[375,667],[320,568],[667,375]];
async function run(browser,[width,height]){
  const p=await browser.newPage({offline:!live,viewport:{width,height},isMobile:width<550,hasTouch:width<550,
    serviceWorkers:'block',reducedMotion:'reduce',forcedColors:width===820?'active':'none'});
  p.setDefaultTimeout(live?25000:8000);
  const el=s=>p.locator(s);
  const errors=[];
  let loads=0, permitted=false;
  p.on('pageerror',err=>errors.push(err.message));
  p.on('request',req=>{
    const url=req.url().split('#')[0];
    if(url===media&&permitted&&req.resourceType()==='media')loads++;
    else if(!url.startsWith('data:')&&(url!==base||!req.isNavigationRequest()))errors.push(url);
  });
  const result=await p.goto(base,{timeout:35000});
  if(live)assert.ok(result.ok()&&fs.readFileSync(source).equals(await result.body()));
  const press=async s=>{await el(s).focus();await p.keyboard.press('Enter')};
  const esc=()=>p.keyboard.press('Escape');
  const fit=async()=>{
    assert.deepEqual(await p.evaluate(()=>{
      const broken=[];
      if(document.documentElement.scrollWidth>innerWidth+1)broken.push('viewport');
      for(const node of document.querySelectorAll('#arrival a,#arrival button,#arrival h1,#arrival .dlLines,#arrival .dlResults article,#dlTheater')){
        const box=node.getBoundingClientRect();
        if(!box.width||!box.height)continue;
        if(node.scrollWidth>node.clientWidth+2||box.left< -2||box.right>innerWidth+2)broken.push(node.id||node.tagName);
      }
      return broken;
    }),[],width+'px');
  };
  await el('#dlTry').waitFor();
  await fit();
  assert.ok(await el('#dlWatch img').evaluate(i=>i.complete&&i.naturalWidth===1280));
  assert.equal(await el('#dlFilm').getAttribute('src'),null);
  assert.equal(await el('#dlChapters button').count(),7);
  assert.equal(await el('#dlChapters .dlVisualNote').count(),7);
  await press('#dlText');
  await el('#dlChapters[open]').waitFor();
  await fit();
  assert.equal(await el('#dlFilm').getAttribute('src'),null);
  assert.equal(loads,0);
  await esc();
  assert.equal(await p.evaluate(()=>document.activeElement.id),'dlText');
  if(play){
    permitted=true;
    await press('#dlWatch');
    await p.waitForFunction(()=>document.querySelector('#dlFilm').currentTime>0.06);
    const info=await el('#dlFilm').evaluate(e=>[e.videoWidth,e.videoHeight,e.duration]);
    assert.deepEqual(info,[1920,1080,90]);
    await fit();
    await press('#dlChapters summary');
    await press('[data-second="51"]');
    await p.waitForFunction(()=>{const v=document.querySelector('#dlFilm');return !v.seeking&&v.currentTime>=51&&v.currentTime<56});
    await esc();
    assert.equal(await el('#dlFilm').evaluate(v=>v.paused),true);
    assert.equal(await p.evaluate(()=>document.activeElement.id),'dlWatch');
    await p.goto(base+'#watch');
    await el('#dlTheater[open]').waitFor();
    assert.equal(await el('#dlFilm').evaluate(v=>v.paused),true);
    await el('#dlFilm').evaluate(e=>{e.currentTime=89.7;return e.play()});
    await el('#dlEnd').getByText(/Your turn/).waitFor();
    await press('#dlTheater .dlPrimary');
  }else await press('#dlTry');
  await el('#minuteReview[open]').waitFor();
  assert.equal(await el('#dlTheater').isVisible(),false);
  assert.ok(p.url().endsWith('#minute'));
  await esc();
  const home=async()=>{await press('.dlBack');await el('#dlTry').waitFor()};
  await home();
  await press('#arrival [href="#brook"]');
  assert.equal(await el('#bsQuery').inputValue(),'N48');
  assert.match(await el('#bsMatch').innerText(),/All required/);
  assert.match(await el('.bsLines').innerText(),/E12/);
  await el('#bsMethod').selectOption('local');
  assert.match(await el('.bsLines').innerText(),/E16/);
  assert.match(await el('.bsMissed').innerText(),/E12/);
  await esc();await home();
  await press('#arrival [href="#copies"]');
  await press('#mrWithdraw');
  assert.equal(await el('.mrReopen').count(),2);
  await press('#mrWithdraw');
  assert.equal(await el('.mrReopen').count(),2);
  await esc();await home();
  await press('#arrival [href="#timing"]');
  await el('#clockStudy[open]').waitFor();
  assert.match(await el('#clockStudy').innerText(),/358/);
  await esc();await home();
  if(!live&&width===390){
    await p.route(media,route=>route.abort());
    await p.reload();
    permitted=true;
    await press('#dlWatch');
    await el('#dlFail').waitFor();
    assert.ok(await el('#dlChapters[open]').isVisible());
    await press('#dlTheater .dlPrimary');
    await el('#minuteReview[open]').waitFor();
  }
  assert.deepEqual(errors,[]);
  console.log(width+'×'+height+' landing, transcript, focus, evidence and '+(play?'film playback':'zero media preload')+' passed');
  await p.close();
}
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    if(live){
      const response=await b.newContext().then(c=>c.request.get(media,{timeout:90000}));
      assert.equal(response.status(),200);
      assert.match(response.headers()['content-type'],/^video\/mp4/);
      assert.equal(digest(await response.body()),filmDigest);
    }else if(play)assert.equal(digest(fs.readFileSync(path.resolve('artifacts',film))),filmDigest);
    for(const size of sizes)await run(b,size);
  }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
