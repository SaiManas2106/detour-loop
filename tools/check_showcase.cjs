// Run against the exact self-contained file a reviewer would receive.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const film=process.argv.includes('--with-film');

// Exercise the actual tab order, including replacing a card while its control has focus.
async function keys(p){
  await p.locator('#walkTitle').waitFor();
  const press=key=>p.keyboard.press(key);
  const focused=selector=>p.evaluate(s=>document.activeElement.matches(s),selector);
  const tabTo=async selector=>{
    for(let n=0;n<16;n++){
      if(await focused(selector))return;
      await press('Tab');
    }
    assert.fail('Not reachable using Tab: '+selector);
  };
  const advance=async()=>{
    await tabTo('#walkNext');
    await press('Enter');
    assert.ok(await focused('#walkTitle'));
  };
  const card=p.locator('#walkCard');
  const image=card.getByRole('img');
  const status=p.locator('#walkAnnouncement');
  assert.match(await image.getAttribute('aria-label'),/965.*966.*points back to lift 965/);
  await tabTo('[data-pick="0"]');
  await press('Space');
  assert.ok(await focused('[data-pick="0"][aria-pressed="true"]'));
  assert.match(await status.textContent(),/status of lift 966 is unconfirmed/);
  await press('Tab');
  await press('Enter');
  assert.match(await status.textContent(),/points back to lift 965/);
  await advance();
  assert.match(await image.getAttribute('aria-label'),/status of lift 2 is unconfirmed/);
  await tabTo('[data-pick="1"]');
  await press('Space');
  assert.match(await status.textContent(),/points back to lift 1/);
  await advance();
  await tabTo('#walkInput');
  assert.equal(await card.getByRole('textbox',{name:/Lift 402/}).count(),1);
  await press('Tab');
  await press('Enter');
  assert.match(await card.getByRole('status').innerText(),/One conflict remains/);
  await advance();
  await tabTo('[data-pick="1"]');
  await press('Enter');
  assert.match(await status.textContent(),/courtyard lift/);
  await tabTo('#walkCard summary');
  await press('Space');
  assert.match(await card.innerText(),/11 times/);
  await tabTo('#walkNext');
  await press('Enter');
  assert.equal(await p.locator('#brief').isVisible(),false);
  assert.ok(await focused('#reviewTab'));
}

async function tour(p,width){
  const at=s=>p.locator(s);
  const click=s=>at(s).click();
  const fit=async()=>{
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
    assert.deepEqual(await p.evaluate(()=>Array.from(document.querySelectorAll('#brief button,#walkCard,#walkStage textarea'))
      .filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+1).map(el=>el.id||el.textContent)),[]);
  };
  await at('#walkTitle').waitFor();
  await p.waitForSelector('#workspace[aria-busy=false]',{state:'attached'});
  assert.equal(await at('#fullDesk').isVisible(),false);
  assert.equal(await at('#film').count(),Number(film));
  assert.match(await at('#walkCard').innerText(),/Hold conflicting directions/);
  await fit();
  await at('[data-pick="0"]').focus();
  await p.keyboard.press('Enter');
  assert.match(await at('#walkCard').innerText(),/Verify the fallback/);
  await at('#walkCard summary').first().click();
  assert.doesNotMatch(await at('#walkCard').innerText(),/695484/);
  assert.doesNotMatch(await at('#walkCard').textContent(),/shuttle|10:15|08:00/);
  await click('[data-pick="1"]');
  for(const el of await at('#walkCard summary').all())await el.click();
  const boston=await at('#walkCard').innerText();
  assert.match(boston,/08:00[\s\S]+10:15[\s\S]+shuttle/);
  for(const copy of ['695483','695484','Lewis Courtyard','Take elevator 965'])assert.ok(boston.includes(copy),copy);
  await fit();
  await click('#walkNext');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'walkTitle');
  assert.match(await at('#walkCard').innerText(),/Check lift 2/);
  await click('[data-pick="1"]');
  assert.match(await at('#walkCard').innerText(),/Hold both directions/);
  await click('#walkCard summary');
  await fit();
  await click('#walkExplore');
  await at('#busanBody').waitFor();
  assert.equal(await at('#busanStation option').count(),84);
  await at('#busanChoice button').nth(1).click();
  assert.match(await at('#busanReview').innerText(),/Hold both/);
  await p.keyboard.press('Escape');
  await click('#backBrief');
  assert.match(await at('#walkCard').innerText(),/Hold both directions/);
  await click('#walkNext');
  assert.match(await at('#walkCheck').innerText(),/401 → 402 → 401/);
  await click('#flipWording');
  assert.match(await at('#walkCheck').innerText(),/One conflict remains/);
  await at('#walkInput').fill('Use lift 401.');
  assert.match(await at('#walkCheck').innerText(),/401 → 402 → 401/);
  await at('#walkInput').fill('<img src=x onerror=alert(1)>');
  await click('[data-stage="1"]');
  await click('[data-stage="2"]');
  assert.equal(await at('#walkCard img').count(),0);
  await click('#flipWording');
  await fit();
  await click('#walkNext');
  assert.equal(await at('.walkBody > .walkLines > li').count(),2);
  await click('[data-pick="1"]');
  assert.equal(await at('.walkBody > .walkLines > li').count(),3);
  assert.equal(await at('.walkLines .walkLead').count(),1);
  assert.match(await at('#walkCard').innerText(),/courtyard lift/);
  for(const el of await at('#walkCard summary').all())await el.click();
  const proof=await at('#walkCard').innerText();
  for(const word of ['Pinecone only','Word search only','both covered 23','112','135','11 times','12 of 22'])assert.ok(proof.includes(word),word);
  assert.equal(await at('#walkCard details details').count(),4);
  await fit();
  await click('#walkExplore');
  await at('#depthDialog[open]').waitFor();
  assert.equal(await at('#depthQuestion option').count(),45);
  await p.keyboard.press('Escape');
  await click('#backBrief');
  await click('#openDesk');
  await p.waitForSelector('#workspace[aria-busy=false]');
  assert.equal(await at('#check').isVisible(),false);
  await click('#help');
  await click('#tryShift');
  await at('#shiftContent').waitFor();
  assert.equal(await at('#shiftSelect option').count(),5);
  await click('#shiftHold');
  await at('#shiftNorway summary').click();
  await at('#shiftMix').waitFor();
  await p.keyboard.press('Escape');
  await click('#help');
  await click('#tryArrival');
  await at('#arrivalDemo[open]').waitFor();
  await p.keyboard.press('Escape');
  await click('#impactTab');
  await at('#queueSummary').waitFor();
  await click('#labTab');
  await click('#breakCycle');
  assert.match(await at('#changes').innerText(),/Removed/);
  await click('#reviewTab');
  await at('#drafts .secondLook').first().waitFor();
  await fit();
  if(film){
    await click('#help');
    await p.waitForFunction(()=>document.querySelector('#film').duration>0);
    assert.deepEqual(await at('#film').evaluate(f=>[f.duration,f.videoWidth,f.videoHeight]),[76,1920,1080]);
    await click('#transcript summary');
    assert.equal(await at('#transcript h3').count(),15);
    assert.equal(await at('#guide').evaluate(el=>el.scrollWidth<=el.clientWidth),true);
    await at('#film').evaluate(f=>{f.currentTime=70;return f.play()});
    await p.waitForFunction(()=>document.querySelector('#film').currentTime>70.1);
    await p.keyboard.press('Escape');
    await p.waitForFunction(()=>document.querySelector('#film').paused);
  }
  await click('#backBrief');
  await click('[data-stage="0"]');
  await fit();
}

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  const filename=film?'Detour-Loop-with-film.html':'Detour-Loop-showcase.html';
  const errors=[],network=[];
  try{
    for(const width of [1366,1000,820,390,320]){
      const p=await browser.newPage({offline:true,reducedMotion:'reduce',viewport:{width,height:844}});
      p.on('pageerror',e=>errors.push(String(e)));
      p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,120))});
      p.on('request',req=>{if(/^https?:/.test(req.url()))network.push(req.url().slice(0,50))});
      p.setDefaultTimeout(11000);
      await p.goto(pathToFileURL(path.resolve('artifacts',filename)).href);
      if(width===390){
        await p.emulateMedia({forcedColors:'active'});
        await keys(p);
        await p.emulateMedia({forcedColors:'none'});
        await p.reload();
        console.log('Keyboard-only review, accessible directions and live feedback in forced colors.');
      }
      await tour(p,width);
      await p.close();
      console.log('Guided review verified at',width);
    }
    assert.deepEqual(errors,[]);
    assert.deepEqual(network,[]);
    console.log('Boston, Busan, editable notice, recorded search, five exercises and full desk. No HTTP requests.');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
