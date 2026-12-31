// Compare the visible review with the source files, in a new browser session.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");
const file=path.resolve("artifacts/Citation-review.html");
const publicPage=process.argv.includes("--published");
const url=publicPage?"https://saimanas2106.github.io/detour-loop/citations/":pathToFileURL(file).href;
const read=name=>JSON.parse(fs.readFileSync("data/"+name+".json","utf8"));
const hits={...read("wide-test-hits").hits,...read("hold9-hits").hits};
const docs=Object.fromEntries(["wide-test","wide-dev"].flatMap(n=>read(n).docs).map(d=>[d.id,d.text]));
const rows=[...read("wide-test").questions,...read("hold9")];
const record=read("citation-run").report;
const projected=rows.map(q=>{
  const order=hits[q.id], pair=order.slice(0,2);
  const channel=field=>order.filter(h=>h.ranks[field]).sort((a,b)=>a.ranks[field]-b.ranks[field]).slice(0,2);
  // Rebuild local BM25 from the original station order without using the page’s data.
  const tokens=s=>s.toLowerCase().match(/[\p{L}\p{N}_]+/gu)||[];
  const terms=[...new Set(tokens(q.query))];
  const pool=Object.entries(docs).filter(([k])=>k.replace(/\d+$/,"")===q.station)
    .map(([id,line])=>({id,words:tokens(line)}));
  const avg=pool.reduce((a,d)=>a+d.words.length,0)/pool.length;
  for(const d of pool){
    const scale=1.2*(.25+.75*d.words.length/avg);
    d.score=terms.reduce((s,t)=>{
      const df=pool.filter(x=>x.words.includes(t)).length;
      const tf=d.words.filter(w=>w===t).length;
      return s+Math.log(1+(pool.length-df+.5)/(df+.5))*tf*2.2/(tf+scale);
    },0);
  }
  const sorted={text:channel("bm25"),meaning:channel("semantic"),hybrid:pair,
    ties:order.filter((h,i)=>i<2||h.score===pair[1].score),local:pool.sort((a,b)=>b.score-a.score).slice(0,2)};
  const variants={};
  for(const [m,list] of Object.entries(sorted)){
    const missing=q.expected.filter(k=>list.every(h=>h.id!==k));
    variants[m]={lines:list.map(h=>docs[h.id]), missing, supported:q.expected.length>0};
  }
  return {id:q.id,query:q.query,variants};
});
assert.equal(projected.length,85);

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  try{
    for(const width of (publicPage?[1366,390]:[1366,1000,820,390,320])){
      const p=await browser.newPage({offline:!publicPage,forcedColors:width===820?"active":"none",
        isMobile:width<=390,hasTouch:width<=390,viewport:{width,height:width===320?640:820},
        reducedMotion:"reduce",serviceWorkers:"block"});
      const req=[],errors=[];
      p.on("pageerror",err=>errors.push(err.message));
      p.on("request",r=>req.push([r.method(),r.url()]));
      p.setDefaultTimeout(7500);
      const response=await p.goto(url);
      if(publicPage)assert.ok(response.status()===200&&(await response.body()).equals(fs.readFileSync(file)));
      const at=id=>p.locator("#"+id);
      const fit=async()=>assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&
        [...document.querySelectorAll(".line,.sheet,.intro,.row,.audit>div,button")].every(e=>e.scrollWidth<=e.clientWidth+1)));
      const press=async id=>{await at(id).focus();await p.keyboard.press("Enter");await fit()};
      const shown=async key=>{
        const lines=await p.locator("#desk .line").allTextContents();
        assert.equal(lines.length,2);
        for(const [i,id] of record.evidence.pierQ07[key].entries())assert.ok(lines[i].endsWith(docs[id]));
      };
      await shown("text");await fit();
      await p.locator('[data-mode=meaning]').click();await shown("meaning");
      await p.locator('[data-mode=text]').click();await press("next");await shown("hybrid");
      await press("next");assert.match(await at("desk").innerText(),/5 searches reused/i);
      await press("next");assert.equal(await p.locator(".row .warning").count(),2);
      assert.equal(await p.locator(".row .safe").count(),2);
      assert.match(await at("desk").innerText(),/Unanswered/);
      await press("next");assert.match(await at("desk").innerText(),/2 outdated saves blocked/);
      await press("next");assert.equal(await p.locator(".row .warning").count(),2);
      await press("back");await press("restart");await shown("text");
      const wrong=await p.evaluate(rows=>{
        const get=id=>document.getElementById(id);
        const mistakes=[];
        for(const button of document.querySelectorAll("[data-method]")){
          const method=button.dataset.method;
          button.click();
          let complete=0,lines=0;
          for(const row of rows){
            get("question").value=row.id;
            get("question").dispatchEvent(new Event("change"));
            const v=row.variants[method],cards=[...get("returned").querySelectorAll(".line")];
            complete+=Number(v.supported&&!v.missing.length);lines+=v.lines.length;
            const expected=!v.supported?"No answer":v.missing.length?v.missing.join(", "):"Every required";
            if(get("query").textContent!==row.query||!get("outcome").textContent.includes(expected)||
              cards.length!==v.lines.length||cards.some((e,i)=>!e.textContent.endsWith(v.lines[i]))||
              get("source").querySelectorAll(".line").length!==12||document.documentElement.scrollWidth>innerWidth)
              mistakes.push(row.id+" "+method);
          }
          if(button.querySelector("strong").textContent!==complete+" / 52"||
             button.querySelector("small").textContent!==lines+" lines shown")mistakes.push(method);
        }
        return mistakes;
      },projected);
      assert.deepEqual(wrong,[]);
      await p.locator("[data-method=ties]").click();
      for(const id of ["forgeR01","glenQ06","pierQ05","pierQ07"]){
        await p.locator("[data-show="+id+"]").click();
        assert.equal(await at("question").inputValue(),id);
        await p.locator("#all summary").click();await fit();
      }
      await p.evaluate(()=>location.hash="compare");
      await p.reload();await shown("text");
      assert.equal(await at("question").inputValue(),"forgeR01");
      assert.equal(await p.locator("form,input,textarea").count(),0);
      assert.deepEqual(errors,[]);
      assert.deepEqual(req,[["GET",url],["GET",url]]);
      await p.close();
      console.log(width,"Pinecone results, restart, withdrawal, restore, 425 case and method combinations passed");
    }
  }finally{await browser.close()}
})().catch(err=>{console.error(String(err.stack).slice(0,650));process.exitCode=1});
