// Rehearse the public judge path. The default uses local copies and needs no private sheet.
// --draft checks the local entry preview and speaker controls. --published allows two fixed Pages URLs.
// --draft --timed also plays one full minute alongside the desktop walkthrough.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");

const draft=process.argv.includes("--draft"), published=process.argv.includes("--published");
const timed=process.argv.includes("--timed");
assert.ok(!timed||draft,"Use --draft with --timed to select the local speaker view");
const site="https://saimanas2106.github.io/detour-loop/";
const repo="https://github.com/SaiManas2106/detour-loop";
const start=site+"demo/#minute";
const artifact=name=>path.resolve("artifacts",name+".html");
const local=name=>pathToFileURL(artifact(name)).href;
const read=file=>fs.readFileSync(file,"utf8").replaceAll("\r\n","\n");
const guide=read("docs/entry-evidence.md"), readme=read("README.md");
const entry=guide.match(/\[Try the one-minute review\]\(([^)]+)\)/)[1];
const description=guide.split("\n\n")[1];
const actions=["Compare with Detour Loop","Mark reviewed at 05:05","Advance one second","See the 10:15 update"];
const steps=[...actions,"Verify counts"];
function checkSteps(text){
  let offset=0;
  for(const label of steps){
    const index=text.indexOf(label,offset);
    assert.ok(index>=0,"Missing or misplaced action in the instructions: "+label);
    offset=index+label.length;
  }
}
const files=new Map([[site+"demo/",artifact("Detour-Loop-showcase")],
                     [site+"verify/",artifact("Verify-detour")]]);
assert.equal(entry,start);
assert.ok(readme.includes("]("+entry+")")&&readme.includes("](docs/entry-evidence.md)"));
assert.ok(guide.includes("]("+repo+")"));
assert.equal(description.match(/[.!?](?=\s|$)/g).length,2);
checkSteps(guide);

async function keyboardLink(p,selector,url){
  const link=p.locator(selector);
  assert.ok((await link.getAttribute("rel")).split(" ").includes("noreferrer"),"Use a private navigation");
  await link.focus();
  const [tab]=await Promise.all([p.context().waitForEvent("page"),p.keyboard.press("Enter")]);
  await tab.waitForURL(url,{waitUntil:"domcontentloaded"});
  assert.equal(await tab.evaluate(()=>document.referrer),"");
  return tab;
}

async function practice(packet){
  const at=id=>packet.locator("#"+id);
  await at("speaker").press("Enter");
  await packet.locator("#practice:target").waitFor();
  assert.equal(await packet.locator("[data-field]:visible").count(),0);
  assert.ok(await at("previous").isDisabled());
  await at("rehearse").press("Enter");
  assert.equal(await at("rehearse").textContent(),"Pause");
  await at("next").press("Enter");
  assert.equal(await at("rehearse").textContent(),"Resume");
  await at("previous").press("Enter");
  for(const [i,label] of steps.entries()){
    assert.equal(await at("cue").locator("span").textContent(),'Then select “'+label+'”');
    assert.ok(await packet.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
      document.querySelector("#practice").scrollWidth<=innerWidth));
    await at("next").press("Enter");
  }
  assert.ok(await at("next").isDisabled());
  assert.match(await at("followUp").innerText(),/Restore the wording.*Reset both lines.*Withdraw fare line.*38 of 40.*47 of 52/s);
  assert.equal(await at("clock").textContent(),"0:00");
  await at("rehearse").press("Enter");
  assert.equal(await at("rehearse").textContent(),"Pause");
  await at("rehearse").press("Enter");
  await at("reset").press("Enter");
  assert.equal(await at("clock").textContent(),"1:00");
  assert.ok(await at("followUp").isHidden());
  await at("exitPractice").press("Enter");
  await packet.locator("[data-field]:visible").first().waitFor();
}

// Run alongside the actual demo. Wait on each displayed transition, never on a guessed sleep.
async function startMinute(packet){
  await packet.locator("#speaker").press("Enter");
  await packet.locator("#rehearse").press("Enter");
  const started=Date.now();
  return async i=>{
    const cue=packet.locator("#cue");
    assert.equal(await cue.locator("span").textContent(),'Then select “'+steps[i]+'”');
    const heading=await cue.locator("b").innerText();
    await packet.waitForFunction(old=>document.querySelector("#cue b").innerText!==old,heading,{timeout:21000});
    if(i===steps.length-1){
      assert.equal(await cue.locator("b").innerText(),"Minute complete");
      assert.equal(await packet.locator("#clock").textContent(),"0:00");
      console.log("Timed browser rehearsal in seconds",Math.round((Date.now()-started)/1000));
    }
  };
}

async function fromPacket(context,play){
  const packet=await context.newPage();
  await packet.goto(local("Submission-ready"));
  assert.equal(await packet.locator("form,input,textarea").count(),0);
  assert.equal(await packet.locator("#postSlot button").count(),0);
  assert.equal(await packet.locator("section[data-field]").count(),7);
  await practice(packet);
  const preview=await keyboardLink(packet,"#preview",local("Entry-preview"));
  const at=name=>packet.locator('section[data-field="'+name+'"] p').textContent();
  for(const [name,selector] of [["Agent","h1"],["Connector","#connector"],["Description","#description"],
                               ["Code","#repo"],["Demo","#demo"],["Judge note","#judgeNote"]]){
    const el=preview.locator(selector);
    const value=await (["Code","Demo"].includes(name)?el.getAttribute("href"):el.textContent());
    assert.ok(value===await at(name),"Preview and copy field differ for "+name);
  }
  assert.ok((await at("Announcement")).includes(start));
  assert.ok(!(await preview.locator("body").innerText()).includes(await at("Announcement")));
  assert.ok((await at("Description"))===description);
  const note=await at("Judge note");
  assert.match(note,/historical.*fictional draft.*Advance one second.*three hours before the first edit.*Verify counts/s);
  assert.match(note,/12,348 alerts.*keeping every deadline.*kept all 885 due checks.*avoided 358 obsolete reminders/s);
  assert.ok((await at("Demo"))===start&&(await at("Code"))===repo);
  assert.equal(await preview.locator("script,form,input,textarea,button").count(),0);
  assert.ok(await preview.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  // Local preview, draft and judge note never become part of a URL.
  const cold=await keyboardLink(preview,"#demo",start);
  const backup=await keyboardLink(preview,"#local",local("Detour-Loop-showcase")+"#minute");
  await backup.locator("#minuteReview[open]").waitFor();
  await backup.close();
  await preview.close();
  if(!play)await packet.close();
  return {p:cold,clock:play?packet:null};
}

async function exercise(p,clock){
  const at=id=>p.locator("#"+id);
  await p.locator("#minuteReview[open]").waitFor();
  assert.equal(await p.locator("[data-minute-line][aria-pressed=true]").count(),1);
  assert.ok(await p.locator("[data-minute-line=m03][aria-pressed=true]").isVisible());
  const finishCue=clock?await startMinute(clock):null;
  const checks=[/Lewis Courtyard.*695484.*966.*Pinecone/s,/07:02:23.*Reviewed at 05:05/s,
                /07:02:24.*Fresh review needed/s,/Wood Island.*3 h 11 min 31 s.*12,348.*885.*358/s];
  for(const [i,name] of actions.entries()){
    assert.doesNotMatch(await at("minuteBody").textContent(),/Wood Island|10:13:55/);
    const action=p.getByRole("button",{name,exact:true});
    if(finishCue)await finishCue(i);
    await action.focus();
    await p.keyboard.press("Enter");
    assert.match(await at("minuteBody").innerText(),checks[i]);
    assert.ok(await at("minuteNext").evaluate(e=>e.getBoundingClientRect().bottom<=innerHeight+1));
  }
  for(const id of ["reminders","search"]){
    const selector='#minuteBody a[href$="#'+id+'"]';
    const label=id==="reminders"?"Verify counts":"Compare search";
    assert.ok((await p.locator(selector).textContent()).includes(label));
    if(finishCue&&id==="reminders")await finishCue(actions.length);
    const tab=await keyboardLink(p,selector,site+"verify/#"+id);
    await tab.locator("#workspace").waitFor();
    assert.match(await tab.locator("#status").innerText(),/Recounted/);
    assert.equal(await tab.locator("#choose").inputValue(),id);
    if(id==="reminders"){
      assert.match(await tab.locator("#result").innerText(),/12,348.*885.*358/s);
      assert.match(await tab.locator("#result").innerText(),/21:35:43/);
      await tab.locator("#period").selectOption("2026");
      assert.match(await tab.locator("#result").innerText(),/12,348.*885.*358/s);
    }else{
      const scores=()=>tab.locator("#result .card strong").allTextContents();
      assert.deepEqual(await scores(),["47 of 52","43 of 52"]);
      await tab.locator("#swap").click();
      assert.equal(await tab.locator("#query").inputValue(),"forgeR01");
      await tab.locator("#limit").selectOption("9");
      assert.deepEqual(await scores(),["52 of 52","52 of 52"]);
    }
    await tab.close();
    assert.equal(await at("minuteReview").getAttribute("data-frame"),"4");
  }
  await at("minuteNext").click();
  assert.ok(p.url().endsWith("#boston"));
  for(const [i,mode] of ["Searched Pinecone","Searched Pinecone","Skipped search","Reused ranking"].entries()){
    await p.locator('[data-pick="'+i+'"]').click();
    assert.ok((await at("walkCard").innerText()).includes(mode));
  }
  // Also exercise a stripped fragment. No prior choices should carry across a new visit.
  await p.goto(site+"demo/");
  await p.reload();
  await at("openMinute").click();
  await p.locator("[data-minute-line=m01]").click();
  await at("minuteNext").click();
  assert.match(await at("minuteChoiceSummary").innerText(),/caught both/);
  await p.reload();
  await p.locator("#minuteReview[open]").waitFor();
  assert.equal(await p.locator("[data-minute-line][aria-pressed=true]").count(),1);
}

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    for(const width of (published?[1366,390]:[1366,1000,820,390,320])){
      const context=await browser.newContext({offline:!published,locale:"en-US",
        timezoneId:width===390?"Asia/Tokyo":"Europe/Stockholm",isMobile:width<500,hasTouch:width<500,
        forcedColors:width===820?"active":"none",reducedMotion:"reduce",serviceWorkers:"block",
        viewport:{width,height:width===320?640:790}});
      context.setDefaultTimeout(15000);
      let blocked=0,failed=0;
      const seen=new Set();
      context.on("page",p=>p.on("pageerror",()=>{failed++}));
      await context.route(/^https?:/,async route=>{
        const req=route.request(), url=req.url().split("#")[0], file=files.get(url);
        if(!file||req.method()!=="GET"||!req.isNavigationRequest()||req.headers().referer){
          blocked++;return route.abort();
        }
        seen.add(url);
        if(!published)return route.fulfill({path:file,contentType:"text/html; charset=utf-8"});
        const response=await route.fetch({maxRedirects:0});
        if(response.status()!==200||!(await response.body()).equals(fs.readFileSync(file))){
          failed++;return route.abort();
        }
        return route.fulfill({response});
      });
      const {p,clock}=draft?await fromPacket(context,timed&&width===1366):{p:await context.newPage()};
      if(!draft)await p.goto(entry);
      await exercise(p,clock);
      assert.deepEqual(seen,new Set(files.keys()));
      assert.equal(blocked+failed,0);
      await context.close();
      console.log(width,"entry, one second, both evidence links, Sprite checkpoints and fallback passed");
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(err.message.slice(0,420));process.exitCode=1});
