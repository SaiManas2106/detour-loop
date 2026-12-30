// Real browser checks for the standalone and private review desk.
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
async function size(page) {
  const [w, viewport]=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
  assert(w<=viewport,'Overflow '+w+' at '+viewport);
}
async function exercise(browser,origin) {
  const page=await browser.newPage();
  const loc=s=>page.locator(s);
  page.setDefaultTimeout(7500);
  const errors=[],requests=[];
  page.on('pageerror',err=>errors.push(err.message));
  page.on('console',m=>{if(m.type()==='error')errors.push([m.location().url,m.text()])});
  page.on('response',r=>{if(r.status()>=400)errors.push([r.url(),r.status()])});
  page.on('request',req=>{
    // Chromium can load the local tab icon after the first page paint.
    if(origin && req.url()===origin+'/mark.svg' && req.method()==='GET' && !req.postData()) return;
    requests.push(req.url());
  });
  if(origin){
    await page.goto(origin+'/');
    assert.equal(await loc('a[href="/board"]').count(),1);
    await loc('#labTab').click();
    await loc('a[href="/board"]').click();
    await page.waitForURL(origin+'/board');
    requests.length=0;
  } else {
    await page.goto(pathToFileURL(path.resolve('artifacts/Lift-report-review.html')).href);
    assert(requests.length===1 && requests[0].startsWith('file:'));
    requests.length=0;
  }
  assert.equal(await loc('#name').textContent(),'Congreso · Lift 1',JSON.stringify(errors));
  assert.deepEqual(await loc('#reports b').allTextContents(),['Stopped','Reported working']);
  for(const w of (origin?[970]:[1366,1000,768,390,320])){
    await page.setViewportSize({width:w,height:930});
    await loc('#dataset').selectOption('ba');
    await size(page);
    if(process.argv.includes('--preview')&&[1366,390].includes(w)){
      await page.screenshot({path:'artifacts/board-'+w+'.png',fullPage:true});
    }
    await loc('#explain').click();
    assert.equal(await loc('#position option').count(),13);
    if(process.argv.includes('--preview')&&w===1366) {
      await loc('#reorder').screenshot({path:'artifacts/lift-row.png',animations:'disabled'});
    }
    assert.deepEqual(await loc('#tracedRows b').allTextContents(),['Lift 3 · Stopped','Lift 1 · Reported working']);
    await size(page);
    await loc('#exact').click();
    assert.deepEqual(await loc('#tracedRows b').allTextContents(),['Lift 3 · Stopped','Lift 3 · Stopped']);
    assert.match(await loc('#outcome').textContent(),/19 to row 20/);
    if(process.argv.includes('--preview')&&w===1366) {
      await loc('#reorder').screenshot({path:'artifacts/lift-number.png',animations:'disabled'});
    }
    await loc('#position').selectOption('0');
    assert.match(await loc('#outcome').textContent(),/Same lift, different reports/);
    await loc('#explain').click();
    await loc('#swap').click();
    assert.match(await loc('#name').textContent(),/Correo Central · Lift 4/);
    assert.match(await loc('#identity').textContent(),/code A4/);
    assert.equal(await loc('#list button').count(),4);
    await size(page);
    await loc('#find').fill('xxxxxxxx');
    assert(!await loc('#save').isVisible());
    await loc('#find').fill('Congreso');
    // Both Congreso and Congreso Tucumán have a lift 1. Never merge lines A and D.
    const matches=await loc('#list button').allTextContents();
    assert.equal(matches.length,4);
    assert.equal(matches.filter(s=>s.includes('Línea A')).length,2);
    assert.equal(matches.filter(s=>s.includes('Línea D')).length,2);
    await loc('#list button').filter({hasText:'Congreso Tucumán · Lift 1'}).click();
    const other=await exported(page);
    assert.deepEqual(other.review.ref.slice(0,4),['Emova','4','414','1']);
    assert.equal(other.review.kind,'listed');
    await loc('#filters [value=stopped]').click();
    assert.deepEqual(await loc('#reports b').allTextContents(),['Stopped','Stopped']);
    await loc('#next').click();
    assert.equal(await loc('#portion').textContent(),'6–10 of 16');
    await loc('#prev').click();
    await loc('#list button').nth(1).press('Enter');
    const note=await exported(page);
    assert.equal(note.review.hold,true);
    assert.equal(note.example,true);
    assert.equal(note.review.kind,'stopped');
    assert.equal(note.review.left.hits[0][3],note.review.ref[3]);
    await size(page);
    await loc('#dataset').selectOption('prague');
    assert(!await loc('#reorder').isVisible());
    assert.match(await loc('#name').textContent(),/398$/);
    await loc('#filters [value=unresolved]').click();
    assert.match(await loc('#name').textContent(),/417$/);
    assert.equal(await loc('#reports b').count(),4);
    await loc('#filters [value=stopped]').click();
    assert.match(await loc('#name').textContent(),/012$/);
    await size(page);
    await loc('#dataset').selectOption('mine');
    assert.equal(await loc('#workspace').isVisible(),false);
    await loc('#sample').click();
    assert(await loc('#sample').isDisabled());
    await loc('#custom .solid').click();
    assert.match(await loc('#name').textContent(),/07$/);
    assert.equal(await loc('#list button').count(),1);
    await loc('#filters [value=listed]').click();
    assert.match(await loc('#name').textContent(),/Lift 7$/);
    await loc('#sourceB').fill('Demo | Blue | Harbour | 07 | N | unknown');
    assert(!await loc('#save').isVisible());
    assert.equal(await loc('#reports').textContent(),'');
    await loc('#custom .solid').click();
    assert.match(await loc('#reason').textContent(),/Unknown status/);
    await loc('#list button').last().click();
    assert.match(await loc('#reason').textContent(),/Missing row/);
    const markup='<img src=x onerror=alert(1)>';
    await loc('#drafts').fill('Demo | Blue | Harbour | 07 | '+markup);
    assert(!await loc('#save').isVisible());
    await loc('#custom .solid').click();
    assert.equal(await loc('#draft img').count(),0);
    const mine=await exported(page);
    assert.equal(mine.review.ref[4],markup);
    assert.equal(mine.example,false);
    assert.equal(mine.review.left.stopped,true);
    assert.equal(mine.review.kind,'unresolved');
    assert.equal(mine.digests,null);
    await size(page);
    await loc('#sourceA').fill('reject this');
    await loc('#custom .solid').click();
    assert.match(await loc('#invalid').textContent(),/Report A, row 1/);
    assert(!await loc('#save').isVisible());
    await loc('#clear').click();
    assert(await loc('#sample').isEnabled());
    for(const id of ['drafts','sourceA','sourceB'])assert.equal(await loc('#'+id).inputValue(),'');
  }
  assert.deepEqual(requests,[]);
  assert.deepEqual(errors,[]);
  await page.close();
  console.log(origin?'Private loopback desk passed':'Five widths, keyboard, conflict, private edits and offline export passed');
}
async function live(browser) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'desk-lifts-'));
  const server=spawn(process.env.PYTHON||'python',['-B','app.py','--port','0','--state',path.join(dir,'state.sqlite')],
    {windowsHide:true,env:{...process.env,DETOUR_PINECONE:''},stdio:['ignore','pipe','inherit']});
  try {
    const [chunk]=await Promise.race([once(server.stdout,'data'),once(server,'exit').then(()=>{throw Error('Desk stopped')})]);
    await exercise(browser,String(chunk).trim().split(' ').pop());
  } finally {server.kill();}
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try {await exercise(browser);await live(browser);}
  finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
