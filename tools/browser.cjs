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
 async function tryLab(mobile=false){
   await p.locator('#labTab').click();
   await p.waitForSelector('#labForms .labRow');
   await p.selectOption('#labCases','demo0');
   await p.locator('#resetLab').click();
   assert.equal(await p.locator('#labCases option').count()>=77,true);
   assert.match(await p.locator('#verdict').innerText(),/401 → 402 → 403 → 401/);
   assert.match(await p.locator('#verdict').innerText(),/lift 404/);
   if(!mobile)await shot('loop');
   const field=p.locator('#labForms textarea');
   await field.nth(2).fill('Do not use elevator 401. <img src=x>');
   assert.equal(await p.locator('#lab img').count(),0);
   assert.match(await p.locator('#changes').innerText(),/Removed · 403 → 401/);
   assert.doesNotMatch(await p.locator('#verdict').innerText(),/Circular/);
   await p.locator('#labForms select').first().selectOption('open');
   await shot(mobile?'lab-mobile':'lab');
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('#addLab').click();
   assert.match(await p.locator('#verdict').innerText(),/Check the lift IDs/);
   await p.locator('.liftInput').last().fill('401');
   assert.match(await p.locator('#verdict').innerText(),/Check the lift IDs/);
   await p.locator('.liftInput').last().fill('404');
   assert.match(await p.locator('#changes').innerText(),/Added · 402 → 404/);
   await p.locator('.removeNotice').last().click();
   if(mobile){
     const results=await p.evaluate(()=>{
       const picker=document.querySelector('#labCases');
       const times=[];
       const errors=[];
       const rows=JSON.parse(document.querySelector('#recording').textContent).research;
       for(const entry of [...rows.new_sample,...rows.confirmation]){
         const start=performance.now();
         picker.value=entry.id;
         picker.dispatchEvent(new Event('change'));
         const count=document.querySelectorAll('#quotes mark').length;
         if(entry.expected.length!==count||document.documentElement.scrollWidth>window.innerWidth)errors.push(entry.id);
         times.push(performance.now()-start);
       }
       return {count:times.length,p95:times.sort((a,b)=>a-b)[Math.ceil(.95*times.length)-1],errors};
     });
     console.log('Offline Chrome case changes, ms',results);
     assert.equal(results.count,74);
     assert.deepEqual(results.errors,[]);
   }
   await p.selectOption('#labCases','Y23-24');
   assert.match(await p.locator('#quotes').innerText(),/heading/i);
   assert.equal(await p.locator('#quotes mark').count(),2);
   await p.locator('#reportTab').click();
   await p.waitForSelector('#searchCases');
   assert.equal(await p.locator('#searchCases option').count(),40);
   await p.selectOption('#searchCases','0');
   assert.match(await p.locator('#searchProof').innerText(),/No supported answer/);
   if(mobile)assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),p.viewportSize().width);
   await p.locator('[data-example="Y25-09"]').click();
   assert.equal(await p.locator('#labCases').inputValue(),'Y25-09');
   assert.match(await p.locator('#verdict').innerText(),/0 bounded · 0 to verify/);
   await p.locator('#reviewTab').click();
 }
 await shot('desk');
 await tryLab();
 await p.locator('#copyToLab').click();
 assert.match(await p.locator('#verdict').innerText(),/965 → 966 → 965/);
 await p.locator('#reviewTab').click();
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
 assert.match(await p.locator('#report').innerText(),/Plus Pinecone · hybrid/);
 assert.equal(await p.locator('#recent details').count(),2);
 await p.locator('#recent summary').first().click();
 assert.equal(await p.locator('#recent details[open] mark').count(),3);
 await p.locator('#reviewTab').click();
 await p.setViewportSize({width:390,height:844});
 for(const v of ['assembly','chinatown','quincy-adams','wonderland','maverick']){
   await p.selectOption('#cases',v);await loaded();
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
   if(v==='wonderland'||v==='chinatown')await shot(v);
   for(let i=0;i<4;i++){await p.locator('#times button').nth(i).click();await loaded();assert.equal(await p.locator('#times button').nth(i).getAttribute('aria-pressed'),'true')}
 }
 const portable=path.resolve('artifacts','Detour-Loop.html');
 if(fs.existsSync(portable)){
   const network=[];
   p.on('request',req=>{if(/^https?:/.test(req.url()))network.push(req.url())});
   await p.context().setOffline(true);
   await p.goto(require('node:url').pathToFileURL(portable).href);await loaded();
   assert.equal(await p.locator('#edit').isVisible(),false);
   assert.equal(await p.locator('#check').isVisible(),false);
   assert.equal(await p.locator('#mode').innerText(),'Replay · Pinecone');
   await shot('portable-mobile');
   await tryLab(true);
   await p.setViewportSize({width:1366,height:940});
   await shot('portable');
   await p.locator('#prev').click();await loaded();
   assert.match(await p.locator('#drafts .candidate').innerText(),/courtyard lift/);
   await p.locator('#drafts .candidate summary').click();
   assert.match(await p.locator('#drafts .candidate').innerText(),/Search rank 2/);
   for(const v of ['assembly','chinatown','quincy-adams','wonderland','maverick']){
     await p.selectOption('#cases',v);await loaded();
     for(let i=0;i<4;i++){
       await p.locator('#times button').nth(i).click();await loaded();
       assert.match(await p.locator('#ack').innerText(),/Read-only replay/);
       assert.equal(await p.locator('#times button').nth(i).getAttribute('aria-pressed'),'true');
     }
   }
   const [file]=await Promise.all([p.waitForEvent('download'),p.locator('#save').click()]);
   assert.equal(JSON.parse(fs.readFileSync(await file.path(),'utf8')).recorded,true);
   await p.locator('#reportTab').click();await p.waitForSelector('#report table');
   assert.match(await p.locator('#report').innerText(),/Plus Pinecone · hybrid/);
   assert.deepEqual(network,[]);console.log('Portable replay passed with no HTTP requests.');
 }
 assert.deepEqual(errors,[]); console.log('Passed desktop, mobile, decisions, time gating, review export and all five replays.');
 }finally{await browser.close()}
})().finally(()=>server.kill()).catch(err=>{console.error(err);process.exitCode=1;})
