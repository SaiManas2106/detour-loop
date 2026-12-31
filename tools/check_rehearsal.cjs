// Exercise all objections, including the second round and timer boundaries. No accounts or network.
const assert=require("node:assert/strict");
const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const path=require("node:path");

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  const file=pathToFileURL(path.resolve("artifacts/Judge-rehearsal.html")).href;
  try{
    for(const width of [1366,1000,820,390,320]){
      const p=await browser.newPage({offline:true,viewport:{width,height:width===320?640:800},
        isMobile:width<500,hasTouch:width<500,forcedColors:width===820?"active":"none"});
      const failures=[], at=id=>p.locator("#"+id);
      p.on("pageerror",e=>failures.push(e.message));
      p.on("request",r=>{if(r.url()!==file)failures.push(r.url())});
      p.setDefaultTimeout(5000);
      await p.clock.install({time:new Date("2026-12-30T12:00:00Z")});
      await p.clock.pauseAt(new Date("2026-12-30T12:00:02Z"));
      await p.goto(file);
      const press=async id=>{await at(id).focus();await p.keyboard.press("Enter")};
      const read=id=>at(id).innerText();
      const fit=async()=>assert.deepEqual(await p.evaluate(()=>Array.from(
        document.querySelectorAll("html,main,article,.face,.actions,button,.proof,h1,#answer"))
        .filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+1).map(el=>el.id||el.nodeName)),[]);
      assert.equal(await p.locator("form,input,textarea").count(),0);
      assert.equal(await p.locator("option").count(),14);
      await at("pick").selectOption("2");
      assert.match(await read("question"),/regular expression/);
      await press("timer");await p.clock.fastForward(3000);await press("timer");
      assert.equal(await read("clock"),"0:17");
      await p.clock.fastForward(60000);
      assert.equal(await read("clock"),"0:17");
      await press("timer");await p.clock.fastForward(17000);
      assert.equal(await read("clock"),"0:00");
      assert.equal(await at("answerPanel").isVisible(),false);
      await press("timer");
      await press("advance");await press("back");
      assert.equal(await read("clock"),"0:20");
      await press("reset");
      const topics=new Set();
      for(let i=0;i<14;i++){
        assert.equal(await at("pick").inputValue(),String(i));
        assert.equal(await at("answerPanel").isVisible(),false);
        topics.add(await read("question"));
        await fit();
        await press("advance");await fit();
        assert.equal(await at("question").evaluate(el=>document.activeElement===el),true);
        assert.ok((await read("answer")).length>40);
        assert.equal(await at("proof").isVisible(),false);
        await press("advance");
        assert.equal(await read("clock"),"0:15");
        topics.add(await read("question"));
        await fit();
        if(i===2){
          await press("timer");await p.clock.fastForward(15000);
          assert.equal(await read("clock"),"0:00");
          assert.equal(await at("answerPanel").isVisible(),false);
        }
        await press("advance");await fit();
        assert.ok(await at("proof").isVisible());
        assert.match(await at("link").getAttribute("href"),/^https:\/\/(github.com\/SaiManas2106|saimanas2106.github.io)\/detour-loop\//);
        assert.equal(await at("link").getAttribute("rel"),"noopener noreferrer");
        if(process.env.REHEARSAL_SHOTS==="1"&&i===2)
          await p.screenshot({path:"artifacts/drill74-"+width+".png",fullPage:true});
        await press(i===2||i===8?"retry":"advance");
      }
      assert.equal(topics.size,28);
      assert.equal(await read("status"),"12 ready · 2 flagged · 0 to practice");
      await press("revisit");
      for(const i of [2,8]){
        assert.equal(await at("pick").inputValue(),String(i));
        for(let j=0;j<4;j++)await press("advance");
      }
      assert.equal(await read("status"),"14 ready · 0 flagged · 0 to practice");
      await p.reload();
      assert.equal(await read("status"),"0 ready · 0 flagged · 14 to practice");
      assert.deepEqual(failures,[]);
      console.log(width,"all 28 prompts, timer, keyboard, layout, retry and reload passed offline");
      await p.close();
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1;});
