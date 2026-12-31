"use strict";
(async () => {
  const el=id=>document.getElementById(id);
  const esc=v=>String(v).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;").replace(/'/g,"&#39;");
  const fmt=n=>n.toLocaleString("en-US");
  const seconds=ms=>(ms/1000).toFixed(2);
  const date=t=>new Date(t*1000).toISOString().slice(0,19).replace("T"," ");
  const local=t=>date(t-5*3600).slice(11); // February 6 in Boston, EST
  const gap=d=>`${Math.floor(d/3600)}h ${Math.floor((d%3600)/60)}m ${d%60}s`;
  const title=v=>v.replace(/(^|-)(.)/g,(_,s,c)=>(s?" ":"")+c.toUpperCase());
  const option=(value,text,selected=false)=>`<option value="${esc(value)}"${selected?" selected":""}>${esc(text)}</option>`;
  const select=(label,id,items)=>`<label>${label}<select id="${id}">${items}</select></label>`;
  const note=text=>`<p class="note">${text}</p>`;
  const take=text=>`<p class="take">${text}</p>`;
  const card=(label,figure,body,style="")=>`<div class="card ${style}"><span>${label}</span><strong>${figure}</strong><p>${body}</p></div>`;
  const pair=(a,b)=>`<div class="duo">${a}${b}</div>`;
  const table=(labels,rows,widths=[])=>`<table><colgroup>${widths.map(n=>`<col style="width:${n}%">`).join("")}</colgroup>
    <thead><tr>${labels.map(t=>`<th scope="col">${t}</th>`).join("")}</tr></thead>
    <tbody>${rows.map(row=>`<tr>${row.map(v=>`<td>${v}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  const raw=el("records").textContent;
  const digest=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(raw));
  const hash=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join("");
  if (hash!==el("records").dataset.hash) throw new Error("Changed embedded records");
  const data=JSON.parse(raw);
  const {trip,clock,review,strict,questions,languages,summary:s}=Recount.run(data);
  const repo="https://github.com/SaiManas2106/detour-loop/blob/"+data.revision+"/";
  const link=(path,label)=>`<a href="${repo}${esc(path)}" target="_blank" rel="noopener">${esc(label)}</a>`;
  function sources(...files) {
    el("sources").innerHTML=`<b>Trace the inputs · ${data.revision.slice(0,7)}</b><div class="links">${
      files.map(([key,label])=>link(key.startsWith("docs/")?key:"data/"+key+".json",label)).join("")}</div>`;
  }
  function head(tag,headline,text,controls="") {
    el("head").innerHTML=`<div class="tag">${tag}</div><h2 id="title">${headline}</h2><p>${text}</p>`;
    el("controls").innerHTML=controls;
  }
  const show=html=>{el("result").innerHTML=html;};

  function boston() {
    head("Boston · 6 February 2026","Would you send riders around this loop?",
      "Read the exit instructions that were available at 05:05. Each notice names the other out-of-service elevator.");
    const [a,b]=trip.steps[1].exits;
    const direction=r=>card("Alert "+esc(r.id),`${esc(r.lift)} → ${esc(r.to)}`,"“"+esc(r.sentence)+"”","warn");
    const [live,cached,idle]=s.boston.connectors;
    const decisions={limited:"Verify the fallback",loop:"Hold both lines",unknown:"Recheck both lines",updated:"Verify the shuttle"};
    show(pair(direction(a),direction(b))+
      take(`<b>${gap(s.boston.gapSeconds)} without a new edit.</b> Both estimates ended at ${local(trip.deadline)}. The first update came at ${local(trip.edit)}. At 08:00, neither lift could be assumed available.`)+
      "<h3>Historical replay · Boston time</h3>"+
      table(["Time","Notices","Search","Response"],trip.steps.map(r=>[
        local(r.at).slice(0,5),r.known.length+" on file",
        {connected:"Ran",cached:"Reused",idle:"Skipped"}[r.connector],decisions[r.status]
      ]),[17,23,21,39])+
      note(`Each row uses only versions published by that moment. The two exit references are checked against the saved Sprite trace. The underlying notices establish the conflict. Search locates draft lines.`)+
      `<p>Across five stations the Sprite recorded <b>${s.boston.observations} observations</b> with ${live} searches, ${cached} reused rankings and ${idle} skips. The trace contains ${s.boston.ranks} ranked candidates including reuse.</p>`+
      '<p><a href="#drafts">Inspect the two held lines →</a></p>');
    sources(["advisories","Alert versions"],["sprite-trace","Sprite trace"],["docs/review-clock.md","Timing method"]);
  }

  function reminders() {
    const total=s.reminders;
    head("Workload · Boston archive","Which reminders still mattered?",
      `${fmt(total.alerts)} alert histories contained ${fmt(total.updates)} publications. Replacing a deadline when the notice changed removed ${total.obsolete} unnecessary prompts in this replay.`,
      select("Period","period",clock.periods.map(p=>option(p.year,p.year===2026?"2026 to Dec 27":p.year,p.year===2025)).join(""))+
      select("Inspect a reminder · UTC","event",""));
    const choose=()=>{
      const i=el("period").selectedIndex;
      el("event").innerHTML=clock.periods[i].examples.map((x,j)=>option(j,
        `${x.id} · ${date(x.due).slice(5)}`,x.id==="620448")).join("");
    };
    function update() {
      const i=el("period").selectedIndex;
      const p=clock.periods[i], x=p.examples[el("event").selectedIndex];
      const label={obsolete:"Superseded",merged:"Merged with an update",start:"Keep the start check",end:"Keep the end check"};
      const reason=x.outcome==="obsolete" ? "A later version replaced this deadline before it arrived." :
        x.outcome==="merged" ? "A publication arrived at that exact second. Review it once." :
        "The deadline arrived while that version was still current.";
      const file=data.years[i];
      const row=(name,r)=>[name,fmt(r.alerts),fmt(r.start+r.end),fmt(r.obsolete),fmt(r.merged)];
      show(take(`<b>Lift ${esc(x.lift)} · ${label[x.outcome]}.</b> ${reason}`)+
        table(["Announced","Scheduled "+x.kind,"Next publication"],[[date(x.t),date(x.due),x.next?date(x.next):"None in period"]])+
        "<h3>Count each alert and second once</h3>"+
        table(["Period","Alerts","Kept","Obsolete","Merged"],[row(p.year,p.totals),row("All",total)],[17,19,17,24,23])+
        `<p><b>${fmt(total.dates)} dates − ${total.merged} merged − ${total.obsolete} obsolete = ${total.start+total.end} checks</b> triggered by time alone. These were ${total.start} starts and ${total.end} ends. After ${total.quiet} checks, that alert had no further change for over an hour.</p>`+
        note(`2021 through 27 December 2026 UTC. ${data.years.reduce((n,y)=>n+y.excluded,0)} ambiguous alert histories excluded. Future dates beyond each period are excluded. This counts review prompts. Staff time and rider outcomes were not measured.`));
      sources([file.file,p.year+" alert histories"],["docs/review-clock.md","All periods and rules"]);
    }
    choose(); update();
    el("period").onchange=()=>{choose();update();};
    el("event").onchange=update;
  }

  function drafts() {
    const stations=[...new Set(review.cases.map(c=>c.station))];
    head("Workload · Five fictional drafts","What should the editor read first?",
      "Inspect the second checkpoint at each station. Change which lines you count as relevant. The shortlist stays fixed.",
      select("Which lines count?","labels",option("all","Include ambiguous lines")+option("clear","Only clear matches"))+
      select("Inspect a draft","station",stations.map(st=>option(st,title(st),st==="maverick")).join("")));
    function update() {
      const chosen=el("labels").value==="all" ? review : strict;
      const a=chosen.summary, station=el("station").value;
      show(pair(card("All five drafts",`${a.lines} → ${a.shown} lines`,
          `${a.lines-a.shown} fewer to open on the first pass.`),
        card("Relevant lines found",`${a.found} of ${a.relevant}`,
          `${a.extra} extra prompts under this definition.`,"good"))+
        table(["Line","Draft text","Action","Relevant?"],chosen.cases.filter(c=>c.station===station).map(c=>[
          esc(c.id),esc(c.text),c.action,c.relevant?"Yes":"No"
        ]),[14,38,23,25])+
        take(`<b>Simple rule comparison.</b> Start with known lift and location matches, then add unnumbered lift mentions. The rule differed on ${a.ruleDifferences} of ${a.lines} lines. This example measures the size of the first pass.`)+
        note("Holds come from the alert logic. Search can suggest more lines to inspect. A skipped line still needs editorial judgment. No time savings were measured."));
      sources(["bulletins","All sentences"],["retrieval","Project labels and aliases"],["sprite-trace","Decisions"],
        ["impact","Extra leads and ambiguous lines"]);
    }
    update(); el("station").onchange=el("labels").onchange=update;
  }

  function search() {
    const cases=questions.slice().sort((a,b)=>a.id.localeCompare(b.id,"en"));
    head("Retrieval · Fictional drafts","Which search finds every fact?",
      "Both methods search the same 12 lines at each station. Set a reading limit. Every required line must fit.",
      select("Lines to read","limit",Array.from({length:12},(_,i)=>option(i+1,i+1,i===1)).join(""))+
      select("Question","query",cases.map(q=>option(q.id,q.id+(q.expected.length?"":" · no answer"),q.id==="glenR04")).join(""))+
      '<button id="swap">Try Forge</button>');
    const text=Object.fromEntries(data.docs.map(d=>[d.id,d.text]));
    function update() {
      const k=Number(el("limit").value), q=cases[el("query").selectedIndex];
      const a=Recount.compare(questions,k);
      el("swap").textContent=q.id==="forgeR01"?"Try Glen":"Try Forge";
      const score=(label,n,only)=>card(label,`${n} of ${a.answerable}`,`${only} covered only by this method.`,
        only>Math.min(a.pineOnly,a.wordOnly)?"good":"");
      const rank=(list,id)=>{
        const n=list.indexOf(id)+1;
        return `${n} · ${n<=k?"in":"out"}`;
      };
      const row=(id)=>[esc(id)+"<br>"+esc(text[id]),rank(q.pine,id),rank(q.word,id)];
      show(pair(score("Pinecone · hybrid",a.pine,a.pineOnly),score("Local · BM25",a.word,a.wordOnly))+
        note(`Both covered ${a.both}. Neither covered ${a.neither}. Of ${questions.length} questions, ${a.absent} had no answer and are excluded from both scores.`)+
        `<p class="question">${esc(q.query)}</p><p>${esc(q.reason)}</p>`+
        (q.expected.length ? table(["Required line","Pinecone rank","BM25 rank"],q.expected.map(row),[48,26,26]) :
          take("No line answers this question. Returning a high-ranked line would still require verification."))+
        `<details><summary>All 12 lines in rank order</summary>${table(["Rank","Pinecone","BM25"],q.pine.map((id,i)=>[
          i+1,esc(id)+" · "+esc(text[id]),esc(q.word[i])+" · "+esc(text[q.word[i]])
        ]),[16,42,42])}</details>`+
        note("Pinecone combines word and meaning searches. The recount checks recorded scores against the saved ranks. It recalculates the BM25 baseline from the draft words. These are authored tasks, separate from lift ID recognition."));
      const test=q.id.includes("Q");
      sources(["wide-dev","First four stations"],["wide-test","Other five stations and questions"],
        ["hold9","Additional questions"],[test?"wide-test-hits":"hold9-hits","Ranks for this question"],
        ["docs/editor-briefing.md","Comparison design"]);
    }
    update(); el("query").onchange=el("limit").onchange=update;
    el("swap").onclick=()=>{el("query").value=el("query").value==="forgeR01"?"glenR04":"forgeR01";update();};
  }

  function coverage() {
    const names=new Intl.DisplayNames(["en"],{type:"language"});
    const groups=languages.groups;
    const a=s.languages;
    head("Recognition · Revisited passages","Which readings matched all three fields?",
      `Across ${a.total} passages in ${a.languages} languages, ${a.first} first readings and ${a.replay} later readings matched the project labels for alternatives, affected IDs and the condition flag together.`,
      select("Language","lang",groups.map(r=>option(r.lang,names.of(r.lang)+" · "+r.total,r.lang==="ja")).join(""))+
      select("Inspect a passage","passage",""));
    function choose() {
      const lang=el("lang").value;
      el("passage").innerHTML=data.panel.filter(p=>p.lang===lang).map(p=>option(p.key,
        p.key+" · "+(JSON.stringify(p.reading)===JSON.stringify(p.reference)?"match":"difference"),p.key==="priority/hewitt")).join("");
    }
    function update() {
      const r=groups[el("lang").selectedIndex], p=data.panel.find(p=>p.key===el("passage").value);
      const group=p.key.split("/")[0], name=esc(names.of(r.lang));
      const format=(row,i)=>i===2?(row[i]?"Yes":"No"):esc(row[i].join(", ")||"None");
      show(pair(card(name+" · First readings",`${r.first} of ${r.total}`,"Recorded at the time of each round."),
        card(name+" · Replay",`${r.replay} of ${r.total}`,"Same passages, later reader."))+
        `<h3>${esc(p.agency)} · ${esc(p.key)}</h3>`+
        table(["Field","Label","First","Replay"],["Alternative IDs","Affected IDs","Condition"].map((label,i)=>[
          label,format(p.reference,i),format(p.first,i),format(p.reading,i)
        ]),[32,22,22,24])+
        take("<b>These passages were revisited.</b> The labels were prepared with AI assistance. Agreement here cannot establish 95% precision on unfamiliar operators. The separate numbered-lift study still needs qualifying positive examples.")+
        note("Each passage has the same weight. Sample sizes differ sharply by language. The data include travel and access instructions beyond transit outages."));
      sources(["docs/"+group+"-sources.md#L"+p.line,"Publisher entry"],["assistance-"+group,"Labels"],
        ["assistance-"+group+"-results","First readings"],["reach","Replay fields"],["docs/numbered-validation.md","Unseen operators"]);
    }
    choose();update();
    el("lang").onchange=()=>{choose();update();};el("passage").onchange=update;
  }

  function speed() {
    const a=s.speed, w=data.workload;
    head("Performance · One laptop","How much work can the engine reuse?",
      `In ${fmt(a.checks)} hourly checks, the engine could reuse ${fmt(w.counts.reused)} of ${fmt(w.counts.reads)} readings. Compare all ${a.runs} recorded runs per method.`);
    show(pair(card("Read everything",seconds(a.fullMs)+" s","Median engine time."),
        card("Reuse unchanged readings",seconds(a.cachedMs)+" s",`${(a.fullMs/a.cachedMs).toFixed(1)}× faster on this workload.`,"good"))+
      table(["Run","Full · ms","Reuse · ms"],w.full_ms.map((v,i)=>[i+1,fmt(v),fmt(w.cached_ms[i])]))+
      take("Sort each column separately. Average the two middle readings and divide by 1,000 for seconds.")+
      note("These are saved engine timings on a particular laptop. The recount does not time this device or measure editor effort."));
    sources(["workload","Raw measurements"],["docs/verification.md","Verification notes"]);
  }

  const menu={
    boston:["Conflicting directions","965 ⇄ 966",boston],
    reminders:["Obsolete reminders",fmt(s.reminders.obsolete)+" avoided",reminders],
    drafts:["First review",s.drafts.lines+" → "+s.drafts.shown+" lines",drafts],
    search:["Two-line search",s.search.pine+" vs "+s.search.word,search],
    languages:["Language coverage",s.languages.languages+" languages",coverage],
    speed:["Engine time",seconds(s.speed.fullMs)+" → "+seconds(s.speed.cachedMs)+" s",speed]
  };
  el("menu").innerHTML=Object.entries(menu).map(([id,[label,metric]])=>
    `<a id="open-${id}" href="#${id}">${label}<strong>${metric}</strong></a>`).join("");
  el("choose").innerHTML=Object.entries(menu).map(([id,[label,metric]])=>option(id,label+" · "+metric)).join("");
  el("choose").onchange=()=>{location.hash=el("choose").value;};
  el("skip").onclick=e=>{e.preventDefault();el("claim").focus();};
  function render() {
    const name=location.hash.slice(1);
    const id=Object.hasOwn(menu,name)?name:"boston";
    for (const a of el("menu").children) a.removeAttribute("aria-current");
    el("open-"+id).setAttribute("aria-current","page");
    el("choose").value=id;
    menu[id][2]();
    document.title=menu[id][0]+" · Verify the numbers · Detour Loop";
  }
  el("save").onclick=()=>{
    const report={revision:data.revision,summary:s,periods:clock.periods.map(({year,totals})=>({year,totals})),
      searchByLimit:Array.from({length:12},(_,i)=>({limit:i+1,...Recount.compare(questions,i+1)})),
      languages:languages.groups,filesSHA256LF:data.files,embeddedSHA256:hash,
      scope:"Recorded outputs and project labels. No estimate of staff savings or precision at unseen operators."};
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)+"\n"],{type:"application/json"}));
    a.download="detour-loop-recount.json";a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  render();
  window.addEventListener("hashchange",()=>{
    render();
    if (document.activeElement!==el("choose")) el("claim").focus({preventScroll:true});
    if (el("claim").getBoundingClientRect().top<0) window.scrollTo(0,0);
  });
  el("status").textContent="✓ Recounted on this device";
  el("workspace").hidden=el("audit").hidden=false;
})().catch(()=>{
  document.getElementById("status").className="error";
  document.getElementById("status").textContent="Unable to verify this copy. Download a fresh copy or use the Node command below.";
  document.getElementById("workspace").hidden=true;
  document.getElementById("audit").hidden=false;
  document.getElementById("save").hidden=true;
});
