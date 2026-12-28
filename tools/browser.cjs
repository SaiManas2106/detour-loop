const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const os=require('node:os'),fs=require('node:fs'),path=require('node:path');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'detour-qa-'));
console.log('QA screenshots',dir);
const server=spawn(process.env.PYTHON||'python',['-B','app.py','--port','0','--state',path.join(dir,'desk.sqlite')],{windowsHide:true,env:{...process.env,DETOUR_PINECONE:''}});
server.stderr.pipe(process.stderr);
const base=new Promise((resolve,reject)=>{
  server.once('error',reject);server.once('exit',()=>reject(Error('Server stopped')));
  server.stdout.once('data',v=>resolve(String(v).trim().split(' ').pop()));
});
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try {
 const p=await browser.newPage({viewport:{width:1366,height:940}});
 p.setDefaultTimeout(9000);
 const errors=[];
 p.on('pageerror',e=>errors.push(String(e)));
 await p.goto((await base)+'/');
 const loaded=()=>p.waitForSelector('#workspace[aria-busy=false]');
 await loaded();
 async function shot(key){await p.screenshot({path:path.join(dir,key+'.png'),fullPage:true})}
 await shot('desk');
 await p.locator('#evidence summary').first().click();
 await p.locator('#check').click();await loaded();
 assert.match(await p.locator('#check').innerText(),/Undo/);
 await p.reload();await loaded();
 assert.match(await p.locator('#check').innerText(),/Undo/);
 await p.locator('#next').click();await loaded();
 assert.match(await p.locator('#check').innerText(),/Mark/);
 assert.doesNotMatch(await p.locator('#workspace').innerText(),/Wood Island/);
 await p.locator('#next').click();await loaded();
 assert.match(await p.locator('#action').innerText(),/Wood Island/);
 await p.locator('#edit').click();await loaded();
 await p.locator('#draftInput').fill('Use Lift 966. <script>alert(1)</script>');
 await p.locator('#scratch button').click();await loaded();
 assert.equal(await p.locator('#drafts script').count(),0);
 await p.locator('#edit').click();await loaded();
 const [download]=await Promise.all([p.waitForEvent('download'),p.locator('#save').click()]);
 const exported=JSON.parse(require('node:fs').readFileSync(await download.path(),'utf8'));
 assert.equal(exported.status,'updated');
 await p.locator('#reportTab').click();await p.waitForSelector('#report table');await shot('results');
 await p.locator('#reviewTab').click();
 await p.setViewportSize({width:390,height:844});
 for(const v of ['assembly','chinatown','quincy-adams','wonderland','maverick']){
   await p.selectOption('#cases',v);await loaded();
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
   if(v==='wonderland'||v==='chinatown')await shot(v);
   for(let i=0;i<4;i++){await p.locator('#times button').nth(i).click();await loaded();assert.equal(await p.locator('#times button').nth(i).getAttribute('aria-pressed'),'true')}
 }
 assert.deepEqual(errors,[]); console.log('Passed desktop, mobile, decisions, time gating, review export and all five replays.');
 }finally{await browser.close()}
})().finally(()=>server.kill()).catch(err=>{console.error(err);process.exitCode=1;})
