// Check the browser's rendering of the frozen replay, including the empty answers and the misses.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const {chromium}=require('playwright');
const live=process.argv.includes('--published');
const file=path.resolve('artifacts/Detour-Loop-showcase.html');
const url=live?'https://saimanas2106.github.io/detour-loop/demo/':pathToFileURL(file).href;
const read=fs.readFileSync(file);
const audit=JSON.parse(read.toString().split('id="shiftAudit">')[1].split('</script>')[0]);
const labels=JSON.parse(fs.readFileSync('data/shift-key.json'));
const receipts=JSON.parse(fs.readFileSync('data/shift-run.json'));
const ids=['m01','m02','m03','m04','m05','m06'];

async function check(p,width){
  const at=s=>p.locator(s), press=k=>p.keyboard.press(k);
  const title=at('#minuteTitle'), next=at('#minuteNext'), back=at('#minuteBack');
  const advance=async()=>{
    await next.focus();
    await press('Enter');
    assert.equal(await at('#minuteTitle:focus').count(),1);
  };
  async function fit(){
    const errors=await p.evaluate(()=>{
      const nodes=document.querySelectorAll('#minuteReview, #minuteBody, #minuteReview :is(.mrLeft,.mrRight,button,select,li,blockquote)');
      return [...nodes].filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+1).map(n=>n.id||n.className||n.tagName);
    });
    assert.deepEqual(errors,[],'Horizontal clipping at width '+width+': '+errors);
    assert.ok(await next.evaluate(n=>n.getBoundingClientRect().bottom<=innerHeight+1));
  }
  const response=await p.goto(url+'#shift');
  if(live){
    assert.equal(response.status(),200);
    assert.ok(read.equals(await response.body()),'The published page differs from the checked file');
  }
  await title.waitFor();
  assert.ok(p.url().endsWith('#shift'));
  assert.equal(await at('#minuteBody blockquote').textContent(),audit.questions.N49.question);
  if(width!==820)assert.equal(await at('#minuteBody blockquote').evaluate(el=>getComputedStyle(el).backgroundColor),'rgba(0, 0, 0, 0)');
  assert.deepEqual(await at('[data-source]').evaluateAll(nodes=>nodes.map(el=>el.dataset.source)),['m06']);
  await fit();
  await advance();
  assert.deepEqual(await at('[data-source]').evaluateAll(nodes=>nodes.map(el=>el.dataset.source)),['m06','m01']);
  assert.match(await at('#minuteBody').textContent(),/Entrance · Hold.*Lewis Courtyard.*695484.*966.*Local BM25/);
  await fit();
  await advance();
  assert.equal(await at('#bsLine').inputValue(),'m01');
  assert.match(await at('#minuteBody').textContent(),/60 results with no new searches/);
  for(const id of ids){
    await at('#bsLine').selectOption(id);
    assert.equal(await at('#bsSource').textContent(),audit.texts[id]);
    const trial=receipts.resume.trials[id];
    for(const phase of ['reopened','after_restore']){
      if(phase==='after_restore')await at('#bsRestore').click();
      const names=await at('.bsAffected').evaluateAll(nodes=>nodes.map(el=>el.dataset.copy).sort());
      assert.deepEqual(names,trial[phase]);
      assert.equal(await at('[data-copy]').count(),4);
      assert.equal(await at('#bsHeading').textContent(),(phase==='reopened'?'After withdrawal':'After restoration')+
        ' · '+names.length+' of 4 pending');
      assert.ok((await at('#minuteBody .mrHint').textContent()).startsWith(trial.stale+' outdated'));
      await fit();
    }
  }
  await advance();
  assert.equal(await at('#bsQuery').inputValue(),'N36');
  assert.match(await at('.bsBars').textContent(),/23 \/ 40.*38 \/ 40/);
  await at('#bsMethod').selectOption('local');
  assert.match(await at('#bsMatch').textContent(),/2 missing/);
  for(const [id,prefix] of [['N01','Incomplete'],['N04','Incomplete'],['N59','Unsupported'],['N36','All required']]){
    await at('[data-example="'+id+'"]').click();
    assert.equal(await at('#bsMethod').inputValue(),'meaning');
    assert.equal(await at('#bsQuery').inputValue(),id);
    assert.ok((await at('#bsMatch').textContent()).startsWith(prefix));
    await fit();
  }
  // With the external answers, recount coverage from the displayed lines rather than the summary.
  const counted=await p.evaluate(({reference,expected})=>{
    const pick=s=>document.querySelector(s), query=pick('#bsQuery'), method=pick('#bsMethod');
    const change=(node,value)=>{node.value=value;node.dispatchEvent(new Event('change',{bubbles:true}))};
    let checked=0;
    const scores=[];
    for(const m of [...method.options].map(opt=>opt.value)){
      change(method,m);
      let complete=0, lines=0, irrelevant=0, found=0;
      for(const opt of query.options){
        const id=opt.value, row=reference.questions[id], required=expected[id];
        change(query,id);
        const shown=[...document.querySelectorAll('#bsResult [data-source]')].map(n=>n.dataset.source);
        if(JSON.stringify(shown)!==JSON.stringify(row.order[m])||pick('#bsQuestion').textContent!==row.question)
          throw Error('Rank or question changed '+id+' '+m);
        for(const code of shown){
          const el=pick('#bsResult [data-source="'+code+'"]');
          if(!el.textContent.endsWith(reference.texts[code])||el.classList.contains('bsHit')!==required.includes(code))
            throw Error('Incorrect line or label '+id+' '+m);
        }
        const missing=required.filter(k=>!shown.includes(k));
        if(!required.length)irrelevant+=shown.length;
        else if(!missing.length)complete++;
        const prefix=!required.length?'Unsupported':missing.length?'Incomplete':'All required';
        if(!pick('#bsMatch').textContent.startsWith(prefix)||missing.some(k=>!pick('.bsMissed').textContent.includes(reference.texts[k])))
          throw Error('Missing context '+id+' '+m);
        lines+=shown.length;
        found+=required.length-missing.length;
        checked++;
      }
      scores.push([m,complete,found,lines,irrelevant]);
    }
    return {checked,scores};
  },{reference:audit,expected:labels});
  assert.equal(counted.checked,300);
  assert.deepEqual(counted.scores,[
    ['local',23,42,120,40],['text',27,47,119,40],['meaning',38,58,120,40],
    ['hybrid',33,53,120,40],['ties',33,53,124,43]]);
  await back.click();
  assert.equal(await at('#bsLine').inputValue(),'m06');
  await advance();
  await advance();
  assert.ok(p.url().endsWith('#minute'));
  await at('[data-minute-line="m01"]').click();
  await advance();
  const summary=await at('#minuteChoiceSummary').textContent();
  await at('[data-trace]').focus();
  await press('Enter');
  await fit();
  await back.click();
  assert.equal(await at('[data-trace]:focus').count(),1);
  assert.equal(await at('#minuteChoiceSummary').textContent(),summary);
  await press('Escape');
  await at('#openShift').click();
  assert.ok(p.url().endsWith('#shift'));
  await press('Escape');
  assert.ok(p.url().endsWith('#boston'));
  assert.equal(await at('#openShift:focus').count(),1);
  console.log(width,'checked 300 rankings, six withdrawals and restorations, keyboard and return path');
}
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    for(const width of live?[1366,390]:[1366,1000,820,390,320]){
      const p=await browser.newPage({viewport:{width,height:width===320?568:width===390?844:768},
        forcedColors:width===820?'active':'none',serviceWorkers:'block'});
      const errors=[], requests=[];
      p.on('pageerror',err=>errors.push(err.message));
      await p.route(/^https?:/,route=>{
        const request=route.request();
        requests.push(request.url());
        if(live&&requests.length===1&&request.url()===url&&request.method()==='GET')return route.continue();
        return route.abort();
      });
      p.setDefaultTimeout(9000);
      await check(p,width);
      assert.deepEqual(errors,[]);
      assert.deepEqual(requests,live?[url]:[]);
      await p.close();
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
