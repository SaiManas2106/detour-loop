// Visible labels and scripted answers only. No volunteers or response files.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const url=require('node:url').pathToFileURL(path.resolve('artifacts/Carryover.html')).href;
// HTML tokenization maps CRLF in the archived MBTA copy to LF.
const visible=s=>s.replace(/\r\n?/g,'\n');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try {
    const page=await browser.newPage({acceptDownloads:false});
    page.setDefaultTimeout(5000);
    const errors=[];
    page.on('pageerror',err=>errors.push(String(err)));
    page.on('request',req=>{if(/^https?:/.test(req.url())) errors.push('Network request')});
    await page.context().setOffline(true);
    await page.goto(url);
    const data=JSON.parse(await page.locator('#study').textContent());
    const fits=async()=>assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    const shot=async name=>page.screenshot({path:'artifacts/reuse-'+name+'.png',fullPage:true});
    const click=id=>page.locator('#'+id).click();
    for(const width of [1366,390]){
      await page.setViewportSize({width,height:880});
      await fits();
      if(width===1366)await shot('start');
      await click('demo');
      await fits();
      await shot(String(width));
      for(const [i,sample] of data.examples.entries()){
        await page.selectOption('#station',String(i));
        for(const mode of ['full','body','warning']){
          await page.selectOption('#mode',mode);
          const variant=mode==='body'?sample:sample[mode];
          for(const choice of ['matching','earlier']){
            await page.selectOption('#choice',choice);
            const view=await page.evaluate(()=>({
              status:document.getElementById('decision').className,
              text:document.querySelector('.draft .copy').textContent,
              cells:[...document.querySelectorAll('tbody tr:last-child td')].map(td=>td.textContent)
            }));
            assert.equal(view.status,'decision '+variant[choice].status);
            const draft=choice==='matching'?sample.new:sample.old;
            assert.equal(view.text,visible((variant.start||'').trim()+draft.text));
            assert.deepEqual(view.cells.slice(2),['18/18','0/18',mode==='full'?'0/18':'18/18']);
            if(choice==='earlier')assert.match(await page.locator('#decision').innerText(),new RegExp(sample.lift));
            await fits();
          }
        }
      }
      await click('home');
    }
    await click('trial');
    assert(await page.isDisabled('#begin'));
    await page.check('#consent');
    await click('begin');
    await click('stop');
    assert.equal(await page.locator('#headline').count(),0);
    for(const [k,form] of Object.keys(data.forms).entries()){
      await page.setViewportSize({width:[360,1366,390,800][k],height:850});
      await click('trial');
      await fits();
      await page.selectOption('#form',form);
      await page.check('#consent');
      await click('begin');
      for(const [i,plan] of data.forms[form].entries()){
        const sample=data.examples[plan.index];
        assert(await page.isDisabled('#next'));
        assert.equal(await page.locator('#headline').textContent(),sample.header);
        assert.equal(await page.locator('#proposed').textContent(),visible((plan.earlier?sample.old:sample.new).text));
        assert.equal(await page.locator('mark').count(),0);
        assert.equal(await page.locator('.hint').count(),Number(plan.assisted));
        await fits();
        if(!k&&!i){
          await shot('exercise');
          await page.evaluate(()=>{
            Object.defineProperty(document,'hidden',{value:true,configurable:true});
            document.dispatchEvent(new Event('visibilitychange'));
            delete document.hidden;
          });
        }
        const answer=k===0?'yes':k===1?'no':k===2?'unsure':plan.earlier?'yes':'no';
        await page.click('[data-answer='+answer+']');
        if(!i){
          await page.click('[data-answer=unsure]');
          await page.click('[data-answer='+answer+']');
        }
        assert.equal(await page.locator('[aria-pressed=true]').count(),1);
        await click('next');
      }
      const scores=await page.locator('#scores article').allTextContents();
      assert.equal(scores.length,2);
      for(const s of scores){
        assert(s.includes(['3 / 6 correct','3 / 6 correct','0 / 6 correct','6 / 6 correct'][k]));
        assert(s.includes(['0 missed · 3 false flags · 0 unsure','3 missed · 0 false flags · 0 unsure',
                           '0 missed · 0 false flags · 6 unsure','0 missed · 0 false flags · 0 unsure'][k]));
      }
      assert.equal(scores.filter(s=>s.includes('5 timed')).length,Number(k===0));
      assert.equal(await page.locator('#resultsList>div').count(),12);
      await page.locator('summary').click();
      await fits();
      await click('clear');
      assert.equal(await page.locator('#scores').count(),0);
    }
    assert.deepEqual(errors,[]);
    const stats=await page.evaluate(()=>score([{seconds:4},{seconds:null},{seconds:1},{seconds:7},{seconds:3}]));
    assert.equal(stats.median,3.5);
    console.log('Offline Chrome | 216 draft views, 4 scripted forms, stop, clear, hidden tab, median | 0 volunteers');
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
