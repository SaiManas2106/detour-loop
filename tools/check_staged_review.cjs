// End-to-end test of the actual portable exercise and a temporary loopback desk.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');

async function exported(page) {
  const [file]=await Promise.all([page.waitForEvent('download'),page.locator('#save').click()]);
  return JSON.parse(fs.readFileSync(await file.path(),'utf8'));
}
async function checkWidth(page) {
  const [actual,expected]=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
  assert(actual<=expected,'Horizontal overflow '+actual+' > '+expected);
}
async function standalone(browser) {
  const url=pathToFileURL(path.resolve('artifacts/Evidence-desk.html')).href;
  const page=await browser.newPage();
  page.setDefaultTimeout(7500);
  const requests=[],errors=[];
  page.on('request',req=>requests.push(req.url()));
  page.on('pageerror',err=>errors.push(err.message));
  page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())});
  await page.goto(url);
  const loc=s=>page.locator(s);
  assert.equal(await loc('#case option').count(),85,JSON.stringify(errors));
  assert.equal(await loc('#case').inputValue(),'forgeR01');
  await loc('#next').click();
  assert.equal(await loc('#case').inputValue(),'forgeR03');
  for (const width of [1366,1000,768,390,320]) {
    await page.setViewportSize({width,height:900});
    await loc('#case').selectOption('forgeR01');
    await loc('#order').selectOption('pine');
    await checkWidth(page);
    if (width===1366 || width===390) {
      await page.evaluate(()=>window.scrollTo(0,0));
      await page.screenshot({path:'artifacts/staged-'+width+'.png',fullPage:true});
    }
    assert.equal(await loc('#cite').isDisabled(),true);
    assert.equal(await loc('#missing').isDisabled(),true);
    await loc('#lines input').first().check();
    await loc('#cite').click();
    assert.match(await loc('#verdict').innerText(),/Still needed/);
    await loc('#more').click();
    assert.equal(await loc('#receipt').isVisible(),false);
    assert.equal(await loc('#lines input:checked').count(),1);
    await loc('#lines input').nth(2).check();
    await loc('#cite').click();
    assert.match(await loc('#verdict').innerText(),/All required/);
    await checkWidth(page);
    await loc('#case').selectOption('forgeR03');
    assert.equal(await loc('#receipt').isVisible(),false);
    await loc('#all').click();
    await loc('#missing').click();
    assert.match(await loc('#verdict').innerText(),/Correct/);
    await loc('#impact summary').click();
    await checkWidth(page);
    await loc('#impact summary').click();
  }
  // Use the source-order keys only in this test driver, after the initial list has rendered.
  const counts=await page.evaluate(()=>{
    const $=id=>document.getElementById(id);
    const data=JSON.parse($('sample').textContent);
    const report={};
    function choose(id,value) {
      $(id).value=value;
      $(id).dispatchEvent(new Event('change'));
    }
    for (const [split,tasks] of Object.entries(data.sets)) {
      for (const method of ['pine','word','source']) {
        let total=0,steps=0;
        for (const task of tasks) {
          choose('case',task.id);
          choose('order',method);
          const inputs=()=>$('lines').querySelectorAll('input');
          const shown=()=>[...inputs()].map(x=>task.order.source[Number(x.nextSibling.textContent.split(' ')[1])-1]);
          if (inputs().length!==2 || !$('receipt').hidden || [...inputs()].some(x=>x.checked)) throw Error('Stale question');
          while (inputs().length<12 && (!task.expected.length || task.expected.some(id=>!shown().includes(id)))) {
            if (!$('missing').disabled) throw Error('Premature missing decision');
            ($('more').hidden?$('all'):$('more')).click();
            steps++;
          }
          const order=shown();
          if (order.join()!=task.order[method].slice(0,order.length).join()) throw Error('List mismatch');
          for(const id of task.expected) inputs()[order.indexOf(id)].click();
          $(task.expected.length?'cite':'missing').click();
          if ($('receipt').hidden || $('verdict').className!=='good') throw Error('Wrong decision '+task.id);
          total+=inputs().length;
        }
        const score=data.summary[split][method].pairs;
        if (total!==score.lines || steps!==score.expansions) throw Error('Workflow differs from measurement');
        report[split+method]=[total,steps];
      }
    }
    return report;
  });
  console.log('85 questions, three orders, lines and expansions matched',counts);
  await page.emulateMedia({forcedColors:'active'});
  await loc('#mode').focus();
  await page.keyboard.press('Enter');
  await loc('#station').fill('Test station');
  await loc('#ask').fill('Lift C');
  await loc('#copy').fill('Other line\n\nUse lift C <em>draft</em>\nUnrelated fact');
  await loc('#form .solid').click();
  assert.match(await loc('#lines label').first().innerText(),/Line 3/);
  assert.equal(await loc('#lines em').count(),0);
  await loc('#lines input').first().check();
  await loc('#cite').click();
  const result=await exported(page);
  assert.deepEqual(result.quotes,[{line:3,text:'Use lift C <em>draft</em>'}]);
  assert(!JSON.stringify(result).includes('Unrelated fact'));
  await checkWidth(page);
  await loc('#ask').fill('Platform');
  await loc('#form .solid').click();
  assert.match(await loc('#method').innerText(),/No shared words/);
  assert.equal(await loc('#lines input').count(),3);
  assert.equal(await loc('#receipt').isVisible(),false);
  for(const field of ['#copy','#ask','#station']){
    await loc(field).fill('Edited');
    assert.equal(await loc('#work').isVisible(),false);
    assert.equal(await loc('#references').textContent(),'');
    await loc('#form .solid').click();
    await loc('#defer').click();
    assert.equal(await loc('#receipt').isVisible(),true);
  }
  await loc('#mode').click();
  assert.equal(await loc('#copy').inputValue(),'');
  assert.equal(await loc('#references').textContent(),'');
  assert.deepEqual(errors,[]);
  assert(requests.every(u=>u===url));
  await page.close();
  console.log('Portable exercise passed at five widths, including custom edits and isolated export.');
}

async function live(browser) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'desk-evidence-'));
  const server=spawn(process.env.PYTHON||'python',['-B','app.py','--port','0','--state',path.join(dir,'state.sqlite')],
    {windowsHide:true,env:{...process.env,DETOUR_PINECONE:''},stdio:['ignore','pipe','inherit']});
  try{
    const [chunk]=await Promise.race([once(server.stdout,'data'),once(server,'exit').then(()=>{throw Error('Desk stopped')})]);
    const origin=String(chunk).trim().split(' ').pop(), page=await browser.newPage(), errors=[];
    page.on('pageerror',err=>errors.push(err.message));
    const idle=()=>page.locator('#workspace[aria-busy=false]').waitFor({timeout:30000});
    await page.goto(origin+'/');
    await idle();
    await page.locator('a[href="/evidence"]').waitFor();
    await page.locator('#check').click();await idle();
    await page.locator('#edit').click();await idle();
    const entry=page.locator('#draftInput');
    await entry.fill('First draft, lift 965.');
    assert(await page.locator('#save').isDisabled());
    let release,seen;
    const blocked=new Promise(done=>{release=done;});
    const sent=new Promise(done=>{seen=done;});
    await page.route('**/api/review',async route=>{
      seen();await blocked;await route.continue();
    },{times:1});
    await page.locator('#scratch button').click();
    await sent;
    await entry.fill('Updated draft, lift 966.');
    release();await idle();
    assert(await page.locator('#save').isDisabled());
    assert.equal(await page.locator('#drafts').textContent(),'');
    await page.locator('#scratch button').click();await idle();
    const saved=await exported(page);
    assert.equal(saved.checked,false);
    assert.equal(saved.version,null);
    assert.match(saved.custom[0].text,/Updated draft/);
    await entry.fill('Another change');
    assert(await page.locator('#save').isDisabled());
    await page.locator('#edit').click();await idle();
    assert.equal(await page.locator('#check').innerText(),'Undo review');
    const stored=await exported(page);
    const mixed=await page.request.post(origin+'/api/review',{headers:{'X-Desk':'1'},
      data:{station:'maverick',step:1,decision:{version:stored.version,checked:false},custom:' '}});
    assert.equal(mixed.status(),400);
    await page.reload();await idle();
    assert.equal(await page.locator('#check').innerText(),'Undo review');
    await page.goto(origin+'/evidence',{timeout:60000});
    assert.equal(await page.locator('#case option').count(),85);
    await page.locator('#all').click();
    assert.equal(await page.locator('#lines input').count(),12);
    assert.deepEqual(errors,[]);
    await page.close();
    console.log('Loopback exercise, previous watchlist decision and edit during active request passed.');
  }finally{server.kill();}
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try {await standalone(browser);await live(browser);}
  finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
