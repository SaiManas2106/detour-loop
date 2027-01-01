// Test the judge's decision, what it changed, and how to get back to it.
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
const source=path.resolve('artifacts/Detour-Loop-showcase.html');
const published=process.argv.includes('--published');
const base=published?'https://saimanas2106.github.io/detour-loop/demo/':pathToFileURL(source).href;
const sizes=published?[[1366,768],[390,844],[320,568]]:
  [[1366,768],[1440,900],[1024,768],[900,750],[820,768],[741,700],[740,760],[390,844],[375,667],[320,568],[667,375]];

async function check(browser,width,height){
  const p=await browser.newPage({viewport:{width,height},reducedMotion:'reduce',serviceWorkers:'block'});
  const faults=[];
  p.setDefaultTimeout(6000);
  p.on('pageerror',e=>faults.push(e.message));
  p.on('request',req=>{
    if(/^https?:/.test(req.url())&&(!published||req.url().split('#')[0]!==base||!req.isNavigationRequest()))
      faults.push('Unexpected request');
  });
  const response=await p.goto(base+'#minute');
  if(published)assert.ok(response.ok()&&fs.readFileSync(source).equals(await response.body()));
  const el=s=>p.locator(s);
  const press=async s=>{await el(s).focus();await p.keyboard.press('Enter')};
  const move=()=>press('#minuteNext');
  const box=async s=>{
    const r=await el(s).boundingBox();
    assert.ok(r,s+' hidden');
    return r;
  };
  const nav='#minuteSteps';
  const baseY=(await box('#minuteNext')).y;
  const visibleInBody=async s=>{
    const region=await box('#minuteBody'), item=await box(s);
    assert.ok(item.y>=region.y-1&&item.y+item.height<=region.y+region.height+1,
      width+' '+s+' outside the initial reading area');
  };
  async function frame(n){
    assert.equal(await el('#minuteReview').getAttribute('data-frame'),String(n));
    const chapter=[0,1,2,2,3][n];
    assert.equal(await el(nav+' [aria-current=step]').getAttribute('data-chapter'),String(chapter));
    assert.equal(await el(nav+' button:enabled').count(),chapter);
    assert.equal(await el('#minuteTitle:focus').count(),1);
    const bottom=await box('#minuteNext');
    assert.ok(bottom.y+bottom.height<=height+1);
    if(width>740)assert.ok(Math.abs(bottom.y-baseY)<1,'Primary action moved at '+width);
    assert.deepEqual(await p.evaluate(()=>{
      const errors=[];
      const dialog=document.querySelector('#minuteReview');
      for(const node of dialog.querySelectorAll('button,table,.mrRight,.mrLeft,#minuteBody')){
        if(node.clientWidth&&node.scrollWidth>node.clientWidth+1)errors.push(node.id||node.tagName);
      }
      for(const group of dialog.querySelectorAll('.mrHead,.mrBottom')){
        const elements=[...group.querySelectorAll('button,small,strong')].map(e=>e.getBoundingClientRect())
          .filter(b=>b.width&&b.height);
        elements.forEach((a,i)=>elements.slice(i+1).forEach(b=>{
          if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&
             Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1)errors.push(group.className);
        }));
      }
      return errors;
    }),[],width+' layout at frame '+n);
  }
  await frame(0);
  await press('#minuteBody summary');
  assert.match(await el('#minuteBody details').innerText(),/695483/);
  await press('#minuteBody summary');
  if(width===1366||width===390||width===320){
    for(let mask=0;mask<8;mask++){
      const expected=[];
      for(const [i,id] of ['m03','m01','m02'].entries()){
        const choice='[data-minute-line="'+id+'"]', pause=!!(mask&(1<<i));
        if((await el(choice).getAttribute('aria-pressed')==='true')!==pause)await press(choice);
        expected.push([pause?'Pause':'Keep',i<2?'Pause':'Keep']);
      }
      await move();
      const cells=await el('.mrVerdicts tbody tr').evaluateAll(rows=>rows.map(r=>[...r.cells].slice(1).map(c=>c.textContent)));
      assert.deepEqual(cells,expected);
      await press('#minuteBack');
    }
  }
  for(let i=1;i<=4;i++){await move();await frame(i)}
  assert.deepEqual(await el('.mrTotals b').allTextContents(),['885','358']);
  if(height>=568&&width<=740)await visibleInBody('.mrLinks a:first-child');
  if(await el('.mrLeft details').count())await press('.mrLeft summary');
  assert.deepEqual(await el('.mrTimeline time').allInnerTexts(),['07:02:24','10:13:55','10:14:09']);
  if(width>860){
    await press('[data-chapter="1"]');
    await frame(1);
    await press('[data-chapter="0"]');
    await frame(0);
    if(width===1366)assert.equal(await el('[data-minute-line][aria-pressed=true]').count(),3);
  }
  await p.keyboard.press('Escape');
  assert.equal(await el('#openMinute:focus').count(),1);
  if(width===1366){
    const cards=await box('#walkMetrics');
    assert.ok(cards.y+cards.height<=height,'Outcome cards clipped on laptop');
  }
  assert.deepEqual(faults,[]);
  await p.close();
  console.log(width+'x'+height+' passed');
}

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{for(const size of sizes)await check(browser,...size)}
  finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
