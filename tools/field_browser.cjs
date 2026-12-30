// Local rehearsal only. No human response files are created or scored.
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const folder=path.resolve('artifacts');
const fresh=process.argv.includes('--operators');
const source=fresh?['frozen-sources-20261230.json','relations-field-20261230.json','lamp-wording.json','cabins-20261230.json','street-20261230.json','scope-20261230.json','valencia-20261230.json']
 .map(name=>path.join(folder,name)):['multilingual','linked','actions','advice','cues','nordic','priority','travel'].map(k=>path.join(folder,k+'-field-20261229.json'));
if(!fresh)source.push(path.join(folder,'works-field-20261230.json'),path.join(folder,'dated-field-20261230.json'),
 path.join(folder,'banks-field-20261230.json'),path.join(folder,'sections-field-20261230.json'),
 path.join(folder,'ranges-field-20261230.json'),path.join(folder,'assignments-field-20261230.json'),
 path.join(folder,'phases-field-20261230.json'),path.join(folder,'rotation-field-20261230.json'));
const url=pathToFileURL(path.join(folder,fresh?'Operator-review.html':'Field-review.html')).href;
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
 const errors=[];
 let n=0;
 try{
  for(const width of [390,1280]){
   const page=await browser.newPage({viewport:{width,height:825},offline:true,acceptDownloads:true});
   page.setDefaultTimeout(5000);
   page.on('pageerror',()=>errors.push('Script error'));
   page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Network request')});
   await page.goto(url);
   const languages=await page.locator('#lang option').evaluateAll(options=>options.map(o=>o.value));
   assert.equal(languages.length,fresh?14:13);
   for(const lang of (width===390?languages:['en'])){
    const slot=width===390?'A':'B';
    await page.reload();
    await page.selectOption('#lang',lang);
    await page.selectOption('#slot',slot);
    await page.check('#agree');
    if(lang==='en'){
     const changed=JSON.parse(fs.readFileSync(source[2],'utf8'));
     changed.forEach(r=>r.text+='!');
     await page.setInputFiles('#files',{name:path.basename(source[2]),mimeType:'application/json',buffer:Buffer.from(JSON.stringify(changed))});
     await page.click('#start');
     await page.getByText('No matching source version.',{exact:false}).waitFor();
     assert.equal(await page.locator('#review').isVisible(),false);
    }
    await page.setInputFiles('#files',source);
    await page.click('#start');
    await page.waitForSelector('#progress');
    const count=Number((await page.innerText('#progress')).split(' ').pop());
    assert.ok(count>0);
    if(fresh&&lang==='pt')assert.equal(count,2);
    if(fresh&&lang==='es')assert.equal(count,16);
    if(fresh&&lang==='uk')assert.equal(count,1);
    if(fresh&&lang==='it')assert.equal(count,4);
    if(width===390)n+=count;
    await page.click('#next');
    assert.match(await page.innerText('#message'),/Complete all/);
    await page.fill('#passenger','none');
    const closed=lang==='ja'?Array.from({length:16},(_,i)=>String(i+1)).join(','):'?';
    await page.fill('#closed',closed);
    await page.selectOption('#condition','?');
    await page.selectOption('#decision','clarify');
    const hasSide=await page.locator('#side').isVisible();
    if(hasSide)await page.selectOption('#side','?');
    await page.locator('#next').press('Enter');
    for(let i=1;i<count;i++){
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
     await page.click('#skip');
    }
    assert.equal(await page.innerText('#count'),'1 recorded, '+(count-1)+' skipped.');
    assert.equal(await page.textContent('#text'),'');
    const [download]=await Promise.all([page.waitForEvent('download'),page.click('#save')]);
    assert.equal(download.suggestedFilename(),'detour-field-'+slot+'.json');
    const out=JSON.parse(fs.readFileSync(await download.path(),'utf8'));
    assert.equal(out.slot,slot);
    assert.deepEqual(Object.values(out.answers),[{passenger:'none',closed,condition:'?',decision:'clarify',...(hasSide?{side:'?'}:{})}]);
    assert.equal(JSON.stringify(out).includes('"text"'),false);
    await download.delete();
   }
   if(fresh){
    await page.reload();
    await page.selectOption('#lang','en');
    await page.selectOption('#slot',width===390?'A':'B');
    await page.check('#agree');
    await page.setInputFiles('#files',source.find(f=>path.basename(f).startsWith('street-')));
    await page.click('#start');
    for(let i=0;i<3;i++){
     await page.locator('#side').waitFor();
     assert.equal(await page.inputValue('#side'),'');
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
     await page.fill('#passenger','none');
     await page.fill('#closed','none');
     await page.selectOption('#condition','?');
     await page.selectOption('#decision','clarify');
     await page.click('#next');
     assert.match(await page.innerText('#message'),/Complete all/);
     await page.selectOption('#side','?');
     await page.locator('#next').press('Enter');
    }
    const [download]=await Promise.all([page.waitForEvent('download'),page.click('#save')]);
    const out=JSON.parse(fs.readFileSync(await download.path(),'utf8'));
    assert.equal(Object.keys(out.answers).length,3);
    for(const v of Object.values(out.answers))
     assert.deepEqual(v,{passenger:'none',closed:'none',condition:'?',decision:'clarify',side:'?'});
    await download.delete();
   }
   await page.close();
  }
  if(fresh){
   assert.equal(n,205);
   assert.deepEqual(errors,[]);
   console.log('Offline operator form passed across 205 source versions and 14 languages.');
   return;
  }
  assert.equal(n,268);
  const nor=await browser.newPage({offline:true,viewport:{width:360,height:800}});
  nor.setDefaultTimeout(5000);
  const orders=[];
  for(const slot of ['A','B']){
   await nor.goto(pathToFileURL(path.join(folder,'Field-NO.html')).href);
   assert.equal(await nor.locator('#lang option').count(),1);
   assert.equal(await nor.inputValue('#lang'),'no');
   await nor.selectOption('#slot',slot);
   await nor.check('#agree');
   await nor.setInputFiles('#files',source.find(f=>path.basename(f).startsWith('priority-')));
   await nor.click('#start');
   await nor.waitForSelector('#progress');
   const passages=[];
   for(let i=1;i<=12;i++){
    assert.equal(await nor.innerText('#progress'),'Passage '+i+' of 12');
    passages.push(await nor.textContent('#text'));
    await nor.click('#skip');
   }
   assert.ok(await nor.locator('#save').isDisabled());
   assert.equal(new Set(passages).size,12);
   orders.push(passages);
  }
  assert.ok(orders[0].every((v,i)=>v===orders[1][11-i]),'Check reversed presentation order');
  await nor.close();
  assert.deepEqual(errors,[]);
  console.log('Offline forms passed. 268 source versions, 13 languages, three widths, tamper rejection, reversed Norwegian sessions and private export.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err.message.slice(0,250));process.exitCode=1});
