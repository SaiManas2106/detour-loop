// Rehearse all eight choices in the one-minute Boston review and the optional citation handoff.
const assert=require("node:assert/strict");
const path=require("node:path"), {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");
const live=process.argv.includes("--published");
const href=live?"https://saimanas2106.github.io/detour-loop/demo/#minute":
  pathToFileURL(path.resolve("artifacts/Detour-Loop-showcase.html")).href+"#minute";
const shots=process.argv.includes("--screens");
async function run(b,width,height){
  const p=await b.newPage({viewport:{width,height},reducedMotion:"reduce"});
  const errors=[];
  p.on("pageerror",e=>errors.push(e.message));
  const at=s=>p.locator(s);
  p.setDefaultTimeout(5800);
  await p.goto(href);
  await at("#minuteTitle").waitFor();
  const audit=JSON.parse(await at("#shiftAudit").textContent());
  async function press(s){
    await at(s).focus();
    await p.keyboard.press("Enter");
  }
  async function fit(){
    assert.deepEqual(await p.evaluate(()=>Array.from(document.querySelectorAll(
      "#minuteBody,#minuteReview,#minuteReview :is(button,li,.mrLeft,.mrRight)"))
      .filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+1).map(el=>el.id||el.className)),[]);
    assert.ok(await at("#minuteNext").evaluate(e=>e.getBoundingClientRect().bottom<=innerHeight+1));
  }
  for(let mask=0;mask<8;mask++){
    const choices=p.locator("[data-minute-line]");
    for(let i=0;i<3;i++){
      const choice=choices.nth(i);
      if((await choice.getAttribute("aria-pressed")==="true")!==Boolean(mask&(1<<i)))await choice.click();
    }
    await fit();
    for(let i=0;i<4;i++)await press("#minuteNext");
    await fit();
    await press("#mrCopies");
    await fit();
    assert.equal(await at("#minuteTitle:focus").count(),1);
    assert.deepEqual(await at(".mrChannels li.mrLinked").evaluateAll(els=>els.map(e=>e.dataset.channel)),["poster","phone"]);
    assert.deepEqual(await at(".mrBench .bsBars b").allTextContents(),["23 / 40","38 / 40"]);
    assert.deepEqual(await at(".mrQuote p").allTextContents(),audit.questions.N49.expected.map(id=>audit.texts[id]));
    assert.deepEqual([...audit.questions.N49.order.meaning].sort(),["m01","m06"]);
    assert.equal(await at(".mrRemoved").count(),0);
    if(mask===0&&shots)await at("#minuteReview").screenshot({path:"artifacts/cards96-"+width+".png"});
    for(const state of ["withdraw","restore"]){
      await press("#mrWithdraw");
      await fit();
      assert.equal(await at("#mrWithdraw:focus").count(),1);
      assert.equal(await at("#mrFare").count(),0);
      assert.equal(await at(".mrRemoved[data-card=m01]").count(),Number(state==="withdraw"));
      assert.equal(await at(".mrRemoved[data-card=m06]").count(),0);
      const pending=await at(".mrReopen").evaluateAll(els=>els.map(e=>e.dataset.channel).sort());
      assert.deepEqual(pending,audit.trials.m01[state==="withdraw"?"reopened":"after_restore"]);
      assert.equal(await at(".mrChannels li").count(),4);
      if(shots&&mask===0&&state==="withdraw"){
        await at("#minuteReview").screenshot({path:"artifacts/trace96-"+width+".png"});
      }
    }
    if(mask===0){
      await press("#minuteNext");
      assert.equal(await at("#minuteBody blockquote").textContent(),audit.questions.N49.question);
      await press("#minuteBack");
      assert.equal(await at(".mrReopen").count(),2);
      await press("#mrWithdraw");
      assert.equal(await at(".mrReopen").count(),0);
    }else{
      await press("#mrWithdraw");
    }
    for(const state of ["withdraw","restore"]){
      await press("#mrFare");
      await fit();
      assert.equal(await at("#mrFare:focus").count(),1);
      assert.equal(await at("#mrWithdraw").count(),0);
      assert.equal(await at(".mrRemoved[data-card=m06]").count(),Number(state==="withdraw"));
      assert.equal(await at(".mrRemoved[data-card=m01]").count(),0);
      assert.equal(await at(".mrReopen").count(),0);
      assert.equal(await at(".mrLinked").count(),0);
      assert.match(await at("#minuteTitle").textContent(),/No copies reopen/);
      assert.deepEqual(audit.trials.m06[state==="withdraw"?"reopened":"after_restore"],[]);
      if(mask===0&&state==="withdraw"){
        await press("#minuteNext");
        await press("#minuteBack");
        assert.equal(await at(".mrRemoved[data-card=m06]").count(),1);
        if(shots)await at("#minuteReview").screenshot({path:"artifacts/fare96-"+width+".png"});
      }
    }
    await press("#mrFare");
    assert.equal(await at(".mrRemoved").count(),0);
    assert.equal(await at("#mrWithdraw").count(),1);
    assert.equal(await at("#mrFare:focus").count(),1);
    assert.deepEqual(await at(".mrLinked").evaluateAll(els=>els.map(e=>e.dataset.channel)),["poster","phone"]);
    await press("#minuteBack");
    assert.equal(await at("#mrCopies:focus").count(),1);
    await press("#minuteRestart");
    assert.equal(await at("[data-minute-line][aria-pressed=true]").count(),1);
  }
  await p.keyboard.press("Escape");
  assert.equal(await at("#minuteReview[open]").count(),0);
  assert.deepEqual(errors,[]);
  await p.close();
  console.log(width,"all eight decisions, both withdrawals, restorations, search and return passed");
}
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{for(const dims of [[1366,768],[1000,768],[820,1180],[390,844],[320,640]])await run(b,...dims)}
  finally{await b.close()}
})().catch(err=>{console.error(err); process.exitCode=1});
