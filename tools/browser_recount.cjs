/* Optional UI tests. Requires Playwright and local Chromium. Never sends a reply or saves data to a service. */
"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");
const {inputs,page:build,output}=require("./recount.cjs");
const published=process.argv.includes("--published");
const base=published ? "https://saimanas2106.github.io/detour-loop/verify/" : pathToFileURL(output).href;

(async()=>{
  const data=inputs(), html=build(data);
  assert(fs.readFileSync(output,"utf8")===html,"Build the current page first");
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try {
    for (const width of (published ? [1366,390] : [1366,960,820,390,320])) {
      const p=await browser.newPage({viewport:{width,height:820},offline:!published,forcedColors:width===820?"active":"none"});
      const errors=[],requests=[];
      p.on("pageerror",error=>errors.push(error.message));
      p.on("request",r=>{if(r.url().split("#")[0]!==base) requests.push(r.url().split("?")[0]);});
      p.setDefaultTimeout(7500);
      const at=id=>p.locator("#"+id);
      async function ready() {
        await at("workspace").waitFor();
        assert.match(await at("status").innerText(),/Recounted/);
      }
      const res=await p.goto(base+"#boston",{timeout:30000});
      if (published) {
        assert(res.ok() && (await res.text())===html,"Published copy differs");
        await p.context().setOffline(true);
      }
      await ready();
      const fit=async()=>assert.deepEqual(await p.evaluate(()=>[...document.querySelectorAll(
        "body,article,aside,.card,label,td,th,div,section,summary")].filter(e=>e.clientWidth && e.scrollWidth>e.clientWidth+1)
        .map(e=>[e.id || e.tagName,e.scrollWidth-e.clientWidth])),[]);
      const select=async id=>{
        if (width>860) {
          await at("open-"+id).focus();
          await p.keyboard.press("Enter");
        } else await at("choose").selectOption(id);
        await p.waitForFunction(id=>document.getElementById("open-"+id).hasAttribute("aria-current"),id);
        await fit();
      };
      assert.match(await at("result").innerText(),/3h 11m 31s/);
      assert.equal(await p.locator(".warn").count(),2);
      await fit();
      await select("reminders");
      assert.match(await at("result").innerText(),/21:35:43/);
      let events=0;
      for (const period of data.years) {
        await at("period").selectOption(String(period.year));
        const count=await p.locator("#event option").count();
        events+=count;
        if (width===1366 && !published) {
          const checked=await p.evaluate(()=>{
            const sel=document.getElementById("event");
            return Array.from(sel.options,(o,i)=>{
              sel.selectedIndex=i;
              sel.dispatchEvent(new Event("change"));
              return document.querySelector("#result tr td:nth-child(2)").textContent.endsWith(o.text.slice(-14));
            }).every(Boolean);
          });
          assert(checked,"Reminder and record disagree");
        }
        await at("event").selectOption({index:count-1});await fit();
      }
      assert.equal(events,1258);
      await select("drafts");
      await at("labels").selectOption("clear");
      assert.match(await at("result").innerText(),/9 of 9/);
      for(const st of Object.keys(data.labels)) {await at("station").selectOption(st);await fit();}
      await select("search");
      assert.match(await at("result").innerText(),/47 of 52/);
      assert.equal(await at("query").inputValue(),"glenR04");
      await at("swap").focus(); await p.keyboard.press("Space");
      assert.equal(await at("query").inputValue(),"forgeR01");
      await p.locator("summary").focus();await p.keyboard.press("Enter");
      assert.equal(await p.locator("details[open] tbody tr").count(),12);
      await fit();
      for (let k=1;k<=12;k++) {
        await at("limit").selectOption(String(k));
        if (k===9) assert.equal(await p.locator(".card strong").filter({hasText:"52 of 52"}).count(),2);
      }
      assert.equal(await p.locator("#query option").count(),85);
      await at("query").selectOption(data.questions.find(q=>q.expected.length===0).id);
      assert.match(await at("result").innerText(),/No line answers/);
      await fit();
      await select("languages");
      let passages=0;
      for (const lang of await p.locator("#lang option").evaluateAll(els=>els.map(e=>e.value))) {
        await at("lang").selectOption(lang);
        passages+=await p.locator("#passage option").count();
        if (width===1366 && !published) {
          assert(await p.evaluate(()=>{
            const sel=document.querySelector("#passage");
            return Array.from(sel.options,o=>{
              sel.value=o.value; sel.dispatchEvent(new Event("change"));
              return document.querySelector("#result h3").textContent.includes(o.value);
            }).every(Boolean);
          }));
        }
        await fit();
      }
      assert.equal(passages,268);
      await select("speed");
      assert.match(await at("result").innerText(),/25.2×/);
      const [download]=await Promise.all([p.waitForEvent("download"),at("save").click()]);
      const report=JSON.parse(fs.readFileSync(await download.path(),"utf8"));
      assert.deepEqual(report.filesSHA256LF,data.files);
      assert.equal(report.periods.length,6);
      assert.equal(report.searchByLimit[1].word,43);
      assert.equal(report.languages.length,13);
      await download.delete();
      if (!published) {
        for(const name of ["boston","drafts","reminders","languages","speed","search"]) {
          await p.goto(base+"#"+name);
          await p.reload();
          await ready();
          assert.equal(await at("choose").inputValue(),name);
        }
        if(width===1366) {
          const altered=html.replace("To exit, use Maverick","Tampered");
          assert(altered!==html);
          await p.evaluate(source=>{
            const frame=document.createElement("iframe");
            frame.srcdoc=source;
            document.body.append(frame);
          },altered);
          const copy=p.frameLocator("iframe");
          await copy.locator("#status.error").waitFor();
          assert(!(await copy.locator("#workspace").isVisible()) && !(await copy.locator("#save").isVisible()));
        }
      }
      assert.deepEqual(errors,[]); assert.deepEqual(requests,[]);
      console.log(width,"all six results, reading limits, record selectors, keyboard, layout and local export passed");
      await p.close();
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(String(err.stack).slice(0,600));process.exitCode=1;});
