// Offline by default. Published mode opens only the read-only, recorded demo.
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const live=process.argv.includes('--published');
const base=live?'https://saimanas2106.github.io/detour-loop/demo/':
  pathToFileURL(path.resolve('artifacts/Detour-Loop-showcase.html')).href;
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    for(const [width,height] of [[1366,800],[1000,768],[820,880],[390,844],[320,640]]){
      const p=await browser.newPage({viewport:{width,height},offline:!live});
      const errors=[];
      p.on('pageerror',e=>errors.push(e.message));
      p.on('request',r=>{if(r.url().split('#')[0]!==base&&!r.url().startsWith('data:'))errors.push(r.url())});
      const at=s=>p.locator(s);
      async function key(id){
        await at(id).focus();
        await p.keyboard.press('Enter');
      }
      async function check(n){
        assert.equal(await at('#minuteReview').getAttribute('data-frame'),'split');
        assert.equal(await at('#minuteProgress').innerText(),'Pinecone + Sprite · '+n+' / 4');
        assert.equal(await at('#minuteTitle:focus').count(),1);
        assert.equal(await at('.spQuote').count(),2);
        if(n<3){
          assert.equal(await at('.spRow:first-child i.spOn').count(),8);
          assert.equal(await at('.spRow:last-child i.spOn').count(),14);
          assert.ok((await at('#minuteBody .mrHint').innerText()).includes('All five'));
        }else{
          const scope=at('#spScope');
          const outcomes=[[105,228,120],[38,78,40],[32,72,40],[35,78,40]];
          await scope.focus();
          for(const j of [0,1,2,3,0]){
            await p.keyboard.press(j?'ArrowDown':'Home');
            const [events,whole,affected]=outcomes[j];
            assert.equal(await scope.evaluate(s=>s.selectedIndex),j);
            const summary=await at('#queueCounts').innerText();
            assert.ok(summary.includes(events+' scripted withdrawals'));
            assert.ok(summary.includes((whole-affected)+' fewer facts'));
            assert.ok(summary.includes(n===4?affected+' stale saves':Math.round(100*(whole-affected)/whole)+'% fewer checks'));
            assert.deepEqual(await at('#queueCounts .spBar b').allTextContents(),[String(whole),String(affected)]);
            assert.ok(summary.includes('Staff time was not measured'));
          }
          await key('#minuteBody .mrRight summary');
          assert.ok(await at('#minuteBody .mrRight details p').isVisible());
          await key('#minuteBody .mrRight summary');
        }
        assert.ok((await at('.spQuote:last-child').innerText()).includes(n===1?'orchard08':'orchard09'));
        assert.equal(await at('.spGone').count(),n===3?1:0);
        assert.ok(await at('#minuteReview').evaluate(el=>[el,el.querySelector('#minuteBody'),
          el.querySelector('.mrBottom'),...el.querySelectorAll('.spQuote,.spRow,.spBar,.spChoose,#spScope')].every(e=>e.scrollWidth<=e.clientWidth+1)));
        assert.ok(await at('#minuteNext').evaluate(b=>b.getBoundingClientRect().bottom<=innerHeight+1));
      }
      await p.goto(base+'#split',{waitUntil:'domcontentloaded'});
      await check(1);
      await p.reload({waitUntil:'domcontentloaded'});
      await check(1);
      await key('#minuteBody .mrLeft summary');
      assert.match(await at('#minuteBody .mrLeft details p').innerText(),/vouchers/);
      await key('#minuteBody .mrRight summary');
      assert.match(await at('#minuteBody .mrRight details p').innerText(),/60 saved/);
      assert.equal(await at('#minuteBody .mrRight summary').evaluate(e=>getComputedStyle(e).color),'rgb(7, 87, 76)');
      for(const n of [2,3,4]){await key('#minuteNext');await check(n)}
      for(const n of [3,2,1]){await key('#minuteBack');await check(n)}
      await key('#minuteBack');
      assert.ok(p.url().endsWith('#minute'));
      assert.equal(await at('#mrSplit:focus').count(),1);
      await key('#mrSplit');await check(1);
      for(let n=0;n<4;n++)await key('#minuteNext');
      assert.equal(await at('#mrSplit:focus').count(),1);
      await key('#mrCopies');
      assert.ok(await at('#mrWithdraw').isVisible());
      await key('#minuteBack');
      await key('#mrSplit');await check(1);
      await p.keyboard.press('Escape');
      assert.ok(p.url().endsWith('#boston'));
      assert.deepEqual(errors,[]);
      console.log(width,'split, workload policies at four settings, restore, handoff, copies, keyboard and reload passed');
      await p.close();
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
