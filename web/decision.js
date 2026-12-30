'use strict';
// Practice only. A choice is discarded on leaving a question. No response store or network.
function createDecisionGuide(wide, audit) {
  const panel=$('#walkDecision');
  const featured=['glenR04','forgeR01','canalR05','pierR01','elmR01'];
  const all=wide.filter(q=>q.split==='follow'||q.split==='test');
  const examples=featured.map(id=>all.find(q=>q.id===id));
  const queries=examples.concat(all.filter(q=>!featured.includes(q.id)));
  const answers=['Neither','A only','B only','Both'];
  const station=q=>q.station[0].toUpperCase()+q.station.slice(1);
  let index=0;
  // A fixed presentation order makes the exercise reproducible. It is not a survey.
  function orders(q){
    const candidates=[
      {label:'Word search · BM25',ids:[...q.bm25,audit[q.split].third[q.id]]},
      {label:'Pinecone · recorded',ids:q.docs.slice(0,3).map(doc=>doc.id)}
    ];
    return (index%4===2||index%4===3)?candidates.reverse():candidates;
  }
  function evidence(q,cards,reveal,third){
    const full=new Map(q.docs.map(d=>[d.id,d.text]));
    return cards.map((c,i)=>{
      const ids=c.ids.slice(0,third?3:2);
      const n=ids.filter(id=>q.expected.includes(id)).length;
      const status=!q.expected.length?'Absent from draft':n===q.expected.length?'Complete':n+' of '+q.expected.length+' found';
      return '<section class="choicePair"><div class="choiceHeading"><h2>List '+(i?'B':'A')+'</h2>'+
        (reveal?'<span>'+esc(c.label)+'</span>':'<span>2 draft lines</span>')+'</div><ol>'+
        ids.map((id,j)=>{
          const needed=q.expected.includes(id);
          return '<li'+(j===2?' class="newLine"':'')+'><span class="rank">'+(j+1)+'</span><div>'+
            (reveal?'<strong class="'+(needed?'needed':'other')+'">'+(needed?'Required':'Other line')+'</strong>':'')+
            esc(full.get(id))+'</div></li>';
        }).join('')+'</ol>'+(reveal?'<p class="choiceCount">'+status+'</p>':'')+'</section>';
    }).join('');
  }
  function result(q,cards,answer){
    const complete=c=>q.expected.length>0&&q.expected.every(id=>c.ids.slice(0,2).includes(id));
    const key=Number(complete(cards[0]))+2*Number(complete(cards[1]));
    const more=q.bm25.some(id=>!q.docs.slice(0,2).some(d=>d.id===id));
    const why=more?'The searches disagree on the first two lines. Compare what each finds in third place.':
      'Both methods selected the same pair. The rule stops at two. You can still inspect the whole draft.';
    const step=q.expected.length?'Check the original draft before using the information.':'Ask the operator for the missing information.';
    const verdict=['Neither list has every fact','Only list A has every fact','Only list B has every fact','Both lists have every fact'];
    return '<div class="choiceResult"><h2 id="decisionResult" tabindex="-1">'+
      (key===answer?'Correct':'You chose '+answers[answer].toLowerCase())+' · '+verdict[key]+
      ' in the first two lines</h2><p>'+esc(q.reason)+' '+step+'</p>'+
      '<p>'+why+'</p><div class="choiceActions">'+(more?'<button id="decisionThird" aria-expanded="false" aria-controls="decisionLists">Show third lines</button>':'')+
      '<button class="walkPrimary" id="decisionNext">Next question <span aria-hidden="true">→</span></button></div></div>'+
      '<details id="decisionAll"><summary>Inspect all 12 draft lines</summary><ul>'+[...q.docs].sort((a,b)=>a.id.localeCompare(b.id)).map(d=>
        '<li>'+(q.expected.includes(d.id)?'<b class="needed">Required · </b>':'')+esc(d.text)+'</li>').join('')+'</ul></details>';
  }
  function report(q){
    const totals=audit[q.split].totals, label=q.split==='follow'?'follow-up':'earlier';
    const count=totals.p2.lines/2;
    const answered=count-totals.all.absent;
    return '<details id="decisionReport"><summary>Compare the '+count+' '+label+' questions</summary>'+
      '<p>Both methods start with two lines. If their selections differ, each can show its own third line. The counts include '+
      totals.all.absent+' questions with no answer in the draft. A complete answer needs every required line.</p>'+
      '<table><caption>First list per question · '+answered+' answerable</caption><thead><tr><th scope="col">Search</th><th scope="col">Lines</th><th scope="col">Complete</th></tr></thead><tbody>'+
      [['p2','Pinecone · 2'],['w2','Words · 2'],['pCheck','Pinecone · 2 or 3'],['wCheck','Words · 2 or 3'],['p3','Pinecone · 3'],['w3','Words · 3']].map(([key,title])=>
        '<tr><th scope="row">'+title+'</th><td>'+totals[key].lines+'</td><td>'+totals[key].complete+'/'+answered+'</td></tr>').join('')+'</tbody></table>'+
      '<p>With Pinecone first, '+(totals.p3.lines-totals.pCheck.lines)+' fewer initial lines than always opening three. If editors spot every gap and read the rest, the difference falls to '+
      (totals.p3.after_check-totals.pCheck.after_check)+' lines. Editor time was not measured.</p>'+
      '<a href="https://github.com/SaiManas2106/detour-loop/blob/main/docs/second-look.md" target="_blank" rel="noopener noreferrer">Methods and both sets ↗</a></details>';
  }
  function show(focus=false){
    const q=queries[index], cards=orders(q);
    const options=queries.map((item,i)=>'<option value="'+i+'"'+(i===index?' selected':'')+'>'+
      (i+1)+' · '+esc(station(item))+' · '+(item.split==='test'?'Earlier':'Follow-up')+'</option>').join('');
    panel.innerHTML='<div class="choiceTop"><span class="walkTag">Editor exercise · Fictional draft</span>'+
      '<label>Question <select id="decisionCase">'+options+'</select></label></div>'+
      '<h1 id="decisionTitle" tabindex="-1">'+esc(q.query)+'</h1>'+
      '<p id="decisionHint" class="choiceIntro">Which list gives you everything you need to answer? Choose to reveal the two search methods.</p>'+
      '<div id="decisionLists">'+evidence(q,cards,false,false)+'</div><div id="decisionReply">'+
      '<div class="choiceActions" role="group" aria-label="Which list has all the evidence?">'+[1,2,3,0].map(n=>
        '<button data-choice="'+n+'">'+answers[n]+'</button>').join('')+'</div>'+
      '<p class="choicePrivacy">Practice only · Your choice stays on this page.</p></div>'+
      '<div id="decisionStudy"></div><div class="choiceFooter"><button class="walkLink" id="decisionBack">← Search evidence</button>'+
      '<button class="walkLink" id="decisionImpact">Explore the impact →</button></div>';
    $('#decisionCase').onchange=e=>{index=Number(e.target.value);show(true)};
    $('#decisionReply').onclick=e=>{
      const btn=e.target.closest('button');
      if(!btn)return;
      if(btn.hasAttribute('data-choice')){
        $('#decisionHint').textContent='Compare the search results with the project’s required lines. The draft and reference answers are fictional.';
        $('#decisionLists').innerHTML=evidence(q,cards,true,false);
        $('#decisionReply').innerHTML=result(q,cards,Number(btn.dataset.choice));
        $('#decisionStudy').innerHTML=report(q);
        $('#decisionResult').focus({preventScroll:true});
        $('#decisionResult').scrollIntoView({block:'nearest'});
      }else if(btn.id==='decisionNext'){
        index=(index+1)%queries.length;show(true);
      }else if(btn.id==='decisionThird'){
        const expanded=btn.getAttribute('aria-expanded')!=='true';
        $('#decisionLists').innerHTML=evidence(q,cards,true,expanded);
        btn.setAttribute('aria-expanded',String(expanded));
        btn.textContent=expanded?'Back to two lines':'Show third lines';
        $('#walkAnnouncement').textContent=(expanded?'Three':'Two')+' lines per list. '+
          Array.from(panel.querySelectorAll('.choiceCount')).map((n,i)=>(i?'B · ':'A · ')+n.textContent).join('. ');
        const lists=$('#decisionLists');
        if(lists.offsetHeight<window.innerHeight)lists.scrollIntoView({block:'nearest'});
        else lists.scrollIntoView({block:'start'});
      }
    };
    if(focus){window.scrollTo(0,0);$('#decisionTitle').focus({preventScroll:true})}
  }
  return show;
}
