// Check the local and signed-out exercises. The latter must never offer a form.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const published=process.argv.includes('--published');
const base=published?'https://saimanas2106.github.io/detour-loop/changes/':
  pathToFileURL(path.resolve('artifacts/Revision-review.html')).href;
const corners=[1366,1000,768,390,320];
const check=async page=>{
  const result=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
  assert(result[0]<=result[1],'Overflow '+result);
};
async function examples(browser){
  const page=await browser.newPage(), requests=[],errors=[];
  page.on('request',req=>requests.push(req.url()));
  page.on('pageerror',err=>errors.push(err.message));
  page.setDefaultTimeout(4000);
  await page.goto(base);
  assert.equal(await page.locator('form,textarea').count(),0);
  for(const width of corners){
    await page.setViewportSize({width,height:920});
    for(let i=0;i<4;i++){
      await page.locator('#choices button').nth(i).click();
      assert.equal(await page.locator('.latest').count(),0);
      assert.equal(await page.locator('#decisions button').count(),0);
      await check(page);
      const reveal=page.getByRole('button',{name:/Reveal update/});
      await reveal.focus();
      await page.keyboard.press('Enter');
      await page.locator('.notice').waitFor();
      assert.match(await page.locator('.notice').innerText(),[/831/,/983/,/reference changed/,/908/][i]);
      for(let j=0;j<2;j++){
        await page.locator('#decisions button').nth(j).click();
        const response=await page.locator('#reply').innerText();
        assert(response.includes(['831','983','roles','904'][i]));
        assert.equal(response.includes('Check again.'),j!==[0,1,0,1][i]);
      }
      await check(page);
      if(!published && !i && [390,1366].includes(width)){
        await page.evaluate(()=>window.scrollTo(0,0));
        await page.screenshot({path:'artifacts/change-'+width+'.png',fullPage:true});
      }
      await page.locator('#prev').click();
      assert.equal(await page.locator('#reply').innerText(),'');
    }
  }
  await page.emulateMedia({forcedColors:'active'});
  await page.reload();
  for(let n=0;n<5;n++)await page.keyboard.press('Tab');
  assert.match(await page.locator(':focus').innerText(),/Reveal/);
  await page.keyboard.press('Enter');
  await page.locator('.notice').waitFor();
  await page.locator('summary').click();
  assert.match(await page.locator('#facts').innerText(),/36 \/ 39/);
  await check(page);
  assert.deepEqual(errors,[]);
  assert(requests.every(u=>u===base));
  await page.close();
  console.log('Recorded cases, reveal, choices and keyboard passed at five widths. No external requests.');
}
async function live(browser) {
  const script="from app import ThreadingHTTPServer, Handler; s=ThreadingHTTPServer(('127.0.0.1',0),Handler); print(s.server_port,flush=True); s.serve_forever()";
  const server=spawn(process.env.PYTHON || 'python',['-B','-c',script],{windowsHide:true,stdio:['ignore','pipe','inherit']});
  try {
    const [chunk]=await Promise.race([once(server.stdout,'data'),once(server,'exit').then(()=>{throw Error('Local server exited')})]);
    const origin='http://127.0.0.1:'+Number(chunk.toString().trim());
    const page=await browser.newPage(), errors=[];
    page.setDefaultTimeout(18000);
    page.on('pageerror',err=>errors.push(err.message));
    await page.goto(origin+'/changes');
    await page.locator('#toggle').click();
    for(const field of ['operator','station','alert'])await page.locator('[name='+field+']').fill('Test '+field);
    const date=page.locator('input[type=datetime-local]');
    await date.nth(0).fill('2026-03-01T10:00');
    await date.nth(1).fill('2026-03-01T10:00');
    const areas=page.locator('textarea');
    await areas.nth(0).fill('Lift 43 is closed. Use lift 57.');
    await areas.nth(1).fill('Lift 43 is closed. Use lift 43.');
    await page.locator('#submit').click();
    assert.match(await page.locator('#error').innerText(),/chronological/);
    await date.nth(1).fill('2026-03-01T10:01');
    await page.locator('#submit').click();
    await page.locator('.notice').waitFor();
    assert.match(await page.locator('.notice').innerText(),/both roles.*43/);
    assert.match(await page.locator('.notice').innerText(),/Recheck 57/);
    await page.locator('#add').click();
    assert.equal(await page.locator('#work').isVisible(),false);
    await date.nth(2).fill('2026-03-01T10:02');
    const literal='Check the station first. <em>Check again</em>';
    await areas.nth(2).fill(literal);
    await page.locator('#submit').click();
    await page.locator('.notice').waitFor();
    assert.match(await page.locator('.notice').innerText(),/Recheck 57/);
    await page.locator('#source summary').first().click();
    assert.equal(await page.locator('.sourceText').nth(1).innerText(),literal);
    assert(await page.locator('#source mark').count()>0);
    await page.locator('#source summary').nth(1).click();
    assert.equal(await page.locator('.sourceText').nth(2).innerText(),literal);
    assert.equal(await page.locator('#source em').count(),0);
    for(const width of corners){await page.setViewportSize({width,height:840});await check(page);}
    await page.locator('#remove').click();
    await page.locator('fieldset input[type=text]').last().fill('new reference');
    await page.locator('#submit').click();
    await page.locator('.notice').waitFor();
    assert.match(await page.locator('.notice').innerText(),/reference changed/);
    assert.doesNotMatch(await page.locator('.notice').innerText(),/Recheck 57/);
    await page.locator('#toggle').click();
    assert.equal(await areas.first().inputValue(),'');
    assert.equal(await page.locator('#source .sourceText').count(),0);
    assert.doesNotMatch(await page.locator('body').innerText(),/Test station|Check the station first|Test alert/);
    assert.deepEqual(errors,[]);
    await page.close();
    console.log('Local reader matched. Invalid time, third update, changed identity, clear and original text verified.');
  }finally{server.kill();}
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{await examples(browser);if(!published)await live(browser);}
  finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
