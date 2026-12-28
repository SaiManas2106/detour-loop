// Scripted QA only. No human data or retained exports.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const packetFile=whole=>path.resolve(whole?'artifacts/Blind-whole.html':'artifacts/Blind-review.html');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 try{
  for(const whole of [false,true])await verify(browser,whole);
  console.log('Both offline packets passed scripted input, resume, export and layout checks. No human data.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

async function verify(browser,whole){
  const url=pathToFileURL(packetFile(whole)).href;
  const other=JSON.parse(fs.readFileSync(packetFile(!whole),'utf8').split('type="application/json">')[1].split('</script>')[0]);
  const page=await browser.newPage({viewport:{width:360,height:800},acceptDownloads:true});
  page.setDefaultTimeout(5000);
  const errors=[];
  page.on('pageerror',err=>errors.push(String(err)));
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Network request')});
  await page.context().setOffline(true);
  await page.goto(url);
  const rows=JSON.parse(await page.textContent('#packet')).cases;
  assert.equal(rows.length,whole?57:215);
  assert.equal(await page.locator('progress').getAttribute('max'),String(rows.length));
  assert(rows.every(c=>(c.source===null)===whole));
  assert(rows.every(c=>Object.keys(c).sort().join(',')==='date,id,source,text'));
  async function save(){
   const [file]=await Promise.all([page.waitForEvent('download'),page.click('#save')]);
   const obj=JSON.parse(fs.readFileSync(await file.path(),'utf8'));
   await file.delete();
   return obj;
  }
  const resume=obj=>page.setInputFiles('#file',{name:'sample.json',mimeType:'application/json',
     buffer:Buffer.from(JSON.stringify(obj))});
  await page.click('#begin');
  assert.equal((await page.textContent('#source')).includes('Source lift'),!whole);
  await page.fill('#answer',whole?'123, 123':rows[0].source);
  await page.click('#submit');
  assert.match(await page.innerText('#warning'),/distinct/);
  await page.fill('#answer','001, 052');
  await page.click('#save');
  assert.match(await page.innerText('#warning'),/edited/);
  await page.click('#submit');
  await page.click('#unsure');
  await page.click('#none');
  const part=await save();
  assert.deepEqual(Object.keys(part).sort(),['answers','batch','schema']);
  assert.deepEqual(part.answers,[[rows[0].id,['001','052']],[rows[1].id,null],[rows[2].id,[]]]);
  await page.reload();
  for(const sample of [{...part,batch:other.batch,answers:[]},{...part,answers:part.answers.concat(part.answers)},
   {...part,answers:[[rows[0].id,['<img src=x>']]]},{...part,answers:[[rows[0].id,[rows[0].source]]]}]){
   await resume(sample);
   await page.waitForFunction(()=>!document.querySelector('#begin').disabled);
   assert.match(await page.innerText('#warning'),/Cannot resume/);
   assert.equal(await page.locator('img').count(),0);
  }
  await resume(part);
  await page.waitForSelector('#review');
  assert.equal(await page.textContent('#position'),'Notice 4 of '+rows.length);
  await page.click('#check');
  assert.match(await page.innerText('#state'),/Unsure/);
  await page.click('#none');
  const problems=await page.evaluate(rows=>{
   const bad=[];
   for(let i=3;i<rows.length;i++){
    if(document.querySelector('#body').textContent!==rows[i].text||
       document.documentElement.scrollWidth>window.innerWidth)bad.push(i);
    document.querySelector('#none').click();
   }
   return bad;
  },rows);
  assert.deepEqual(problems,[]);
  assert(await page.isVisible('#finish'));
  const full=await save();
  assert.equal(full.answers.length,rows.length);
  assert.deepEqual(full.answers[1][1],[]);
  await page.setViewportSize({width:1366,height:900});
  await page.reload();
  await resume(full);
  await page.waitForSelector('#finish');
  await page.selectOption('#jump','0');
  assert.equal(await page.inputValue('#answer'),'001, 052');
  assert.deepEqual(errors,[]);
  await page.context().close();
}
