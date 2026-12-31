"use strict";
(()=>{
  const $=id=>document.getElementById(id);
  const {cases,documents,report,totals}=JSON.parse($("data").textContent);
  const text=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
  const names={text:"Full text",meaning:"Meaning",hybrid:"Hybrid",ties:"Hybrid + ties",local:"Local BM25"};
  const entries=Object.entries(cases);
  const ranks=(row,method)=>{
    const h=row.hits;
    if(method==="local")return row.local;
    if(method==="ties")return h.filter(x=>x.score>=h[1].score).map(x=>x.id);
    if(method==="hybrid")return h.slice(0,2).map(x=>x.id);
    const field=method==="meaning"?"semantic":"bm25";
    return h.filter(x=>x.ranks[field]!=null).sort((a,b)=>a.ranks[field]-b.ranks[field]).slice(0,2).map(x=>x.id);
  };
  const supported=row=>row.expected.length>0;
  const full=(row,ids)=>supported(row)&&row.expected.every(i=>ids.includes(i));
  const stats={};
  for(const key of Object.keys(names)){
    const value={complete:0,lines:0,absent:0,refs:0};
    for(const [,row] of entries){
      const ids=ranks(row,key);
      value.complete+=Number(full(row,ids));
      value.lines+=ids.length;
      value.absent+=supported(row)?0:ids.length;
      value.refs+=row.expected.filter(i=>ids.includes(i)).length;
    }
    if(value.complete!==totals[key])throw Error("Check recorded ranking totals");
    stats[key]=value;
  }
  const lines=(row,ids,detail=false)=>ids.map(i=>{
    const useful=row.expected.includes(i),hit=row.hits.find(h=>h.id===i);
    const label=(useful?"Required line":"Other line")+" · "+text(i);
    const ranks=detail?" · Text "+(hit.ranks.bm25??"–")+" · Meaning "+hit.ranks.semantic:"";
    return '<div class="line'+(useful?' good':'')+'"><small>'+label+ranks+'</small>'+text(documents[i])+'</div>';
  }).join("");
  const transition=[
    ["Pinecone · Pier station","Can you find the last boat?",cases.pierQ07.question],
    ["Fly Sprite · Saved citations","The next shift opens the desk.","The editor cited the train and ferry times in two answers. A new process opens the same SQLite file with search disabled."],
    ["Source withdrawn · 23:10 ferry","Two answers need a fresh check.","The last ferry time has been withdrawn from the draft. The train time stands. Only answers citing the ferry line reopen."],
    ["Stale review rejected","The earlier check can’t clear this.","Two attempts to reuse the old decisions failed. A repeated withdrawal produced no duplicate reminder."],
    ["Source restored · Review still open","The wording is back. Is it current?","The agent keeps both checks open until an editor reviews the evidence again. Restoring text cannot confirm a departure."]
  ];
  const actions=["Compare with hybrid","Withdraw the 23:10 line","Try the old review","Restore the same line","Run it again"];
  let step=0,mode="text",method="meaning";
  const main=cases.pierQ07;
  const ferry=report.evidence.pierQ07;
  function route(){
    const removed=step===2||step===3;
    const boat=removed?"Withdrawn":"23:10";
    return '<svg viewBox="0 0 360 112" aria-hidden="true"><g fill="none" stroke="#92e7d5" stroke-width="3" stroke-linecap="round">'+
      '<path d="M22 18V89M22 30H52M22 82H52"/><circle cx="22" cy="30" r="6" fill="#102b40"/><circle cx="22" cy="82" r="6" fill="#102b40"/>'+
      '<path d="M61 35h31l-6 7H68zM67 35V23h18v12M72 23v-5h7v5M64 46q4-3 8 0t8 0t8 0"/>'+
      '<rect x="65" y="65" width="23" height="24" rx="5"/><path d="M66 79h21M70 89l-5 7m18-7 5 7M71 72h11"/></g>'+
      '<g fill="#e2eff7" font-size="16"><text x="109" y="36">Ferry</text><text x="109" y="87">Train</text></g>'+
      '<g fill="#fff" font-weight="680" text-anchor="end" font-size="18"><text x="354" y="36">'+(step===0&&mode==="text"?"Missing":boat)+'</text><text x="354" y="87">23:25</text></g></svg>'+
      '<p>'+(step?"Two answers cite the same departure.":"One query · 12 station lines · Two places on screen")+'</p>';
  }
  function searchPanel(){
    const result=ferry[mode];
    const note=mode==="text"?"The second result describes a bus stop. The draft calls the boat a ferry.":
      mode==="meaning"?"Meaning puts the ferry first, even though the question calls it a boat.":
      "Hybrid combines the word and meaning ranks. Both departures are now visible.";
    return '<div class="tag">One Pinecone response · Three views</div><div class="switch" role="group" aria-label="Show ranks">'+
      ["text","meaning","hybrid"].map(m=>'<button data-mode="'+m+'" aria-pressed="'+(mode===m)+'">'+names[m]+'</button>').join("")+
      '</div>'+lines(main,result)+'<p class="insight">'+note+'</p>';
  }
  function queue(){
    const list=[["pierQ07","West Island departures"],["pierR02","Boat and train comparison"],
      ["pierQ01","Passenger lift at berth 2"],["forgeR01","Lifts to platform 4"],["pierQ05","Stroller clearance"]];
    const linked=step===4?report.still_open_after_restore:report.reopened;
    const total=step>1?linked.length+" reopened · "+report.unrelated_citations_retained+" unchanged · 1 unanswered":
      report.reused+" searches reused · No new requests";
    return '<div class="tag">'+total+'</div>'+list.map(([k,label])=>{
      const open=report.unanswered.includes(k),flag=step>1&&linked.includes(k);
      const what=flag?"Recheck":open?"Unanswered":step===1?"Cited":"Unchanged";
      const cites=open?"Width missing":linked.includes(k)?"pier07 · pier08":k==="pierQ01"?"pier04":"forge01 · forge03";
      return '<div class="row"><div><b>'+label+'</b><small>'+cites+'</small></div><span class="'+(flag?"warning":open?"":"safe")+'">'+what+'</span></div>';
    }).join("")+'<p class="insight">'+[
      "", "A search hit alone never creates a citation. The lift width remains unknown.",
      "The Sprite followed the saved citations. It needed no new Pinecone query.",
      report.stale_refused+" outdated saves blocked · "+report.duplicate_reminders+" duplicate reminders.",
      "Only the editor can accept new evidence. No passenger message has been sent."
    ][step]+'</p>';
  }
  function render(focus=false){
    const t=transition[step];
    ["label","title","lead"].forEach((id,i)=>{$(id).textContent=t[i]});
    [...$("stage").children].forEach((li,i)=>{
      li.dataset.step=i+1;
      if(i===Math.min(step,2))li.setAttribute("aria-current","step");
      else li.removeAttribute("aria-current");
    });
    $("desk").innerHTML=step?queue():searchPanel();
    $("diagram").innerHTML=route();
    $("next").textContent=step===0&&mode!=="text"?"Cite both and resume the shift":actions[step];
    $("back").hidden=step===0;
    if(focus){
      $("title").focus({preventScroll:true});
      document.querySelector(".steps").scrollIntoView({block:"start"});
    }
  }
  function choose(m,focus){
    mode=m;
    render();
    if(focus)document.querySelector('[data-mode="'+m+'"]').focus({preventScroll:true});
    $("update").textContent=names[m]+". "+$("desk").querySelector(".insight").textContent;
  }
  $("desk").onclick=e=>{if(e.target.dataset.mode)choose(e.target.dataset.mode,true)};
  const restart=()=>{step=0;mode="text";render(true)};
  $("restart").onclick=restart;
  $("back").onclick=()=>{step=Math.max(0,step-1);render(true)};
  $("next").onclick=()=>{
    if(step===4)return restart();
    if(step===0&&mode==="text")return choose("hybrid",false);
    step++;render(true);
  };
  $("totals").innerHTML=Object.entries(stats).map(([m,r])=>
    '<button data-method="'+m+'" aria-pressed="false">'+names[m]+'<strong>'+r.complete+' / 52</strong><small>'+r.lines+' lines shown</small></button>').join("");
  for(const [id,q] of entries){
    const option=document.createElement("option");
    option.value=id;
    option.textContent=id+" · "+q.question;
    $("question").appendChild(option);
  }
  function inspect(){
    const k=$("question").value,row=cases[k], shown=ranks(row,method);
    const missing=row.expected.filter(i=>!shown.includes(i)), score=stats[method];
    for(const b of document.querySelectorAll("[data-method]"))b.setAttribute("aria-pressed",b.dataset.method===method);
    $("score").textContent=names[method]+" surfaced "+score.refs+" of 71 required lines. "+score.absent+" suggestions appeared on questions with no answer.";
    $("query").textContent=row.question;
    $("outcome").textContent=!supported(row)?"No answer in this draft. Leave the question open.":
      missing.length?"Missing evidence · "+missing.join(", "):"Every required line is visible.";
    $("outcome").className=full(row,shown)?"safe":"warning";
    $("all").open=false;
    $("source").innerHTML=lines(row,row.hits.map(h=>h.id).sort());
    $("method").textContent=names[method]+" · "+k+" · "+(row.group==="wide-test"?"Earlier":"Follow-up");
    $("returned").innerHTML=lines(row,shown,true);
    const extra=row.hits[1].score===row.hits[2].score;
    $("reason").textContent=k==="forgeR01"?"Lift C gets riders to the hall. Lift D completes the trip. The exit and lift D tied for second in the combined results. "+(method==="ties"?"Both tied lines stay visible.":"Try Hybrid + ties."):
      k==="glenQ06"?"The missing exception starts at 21:00. Inspect glen09 in the full draft.":
      k==="pierQ05"?"A mention of a lift gives no measurement of its width.":
      extra?"The combined score ties at the cutoff. Hybrid + ties keeps that entire group.":
      "The line labels show Pinecone’s text and meaning ranks for comparison. A dash means no text match.";
    $("update").textContent=$("method").textContent+". "+$("outcome").textContent;
  }
  $("totals").onclick=e=>{
    const key=e.target.closest("button")?.dataset.method;
    if(key){method=key;inspect()}
  };
  $("shortcuts").onclick=e=>{
    const k=e.target.dataset.show;
    if(k){$("question").value=k;inspect()}
  };
  $("question").onchange=inspect;
  $("question").value="forgeR01";
  render();inspect();
})();
