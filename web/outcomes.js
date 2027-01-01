'use strict';
// A separate view over the unmodified historical desk, local benchmarks and field replay.
function createOutcomeGuide(study, field) {
  const panel=$('#walkOutcomes'), metrics=$('#walkMetrics');
  const workload=study.workload, draft=study.impact;
  const median=values=>{
    const sorted=values.slice().sort((a,b)=>a-b);
    return (sorted[2]+sorted[3])/2;
  };
  const full=median(workload.full_ms), cached=median(workload.cached_ms);
  const number=n=>n.toLocaleString('en-US');
  const seconds=ms=>(ms/1000).toFixed(2)+' s';
  const options=(pairs,key)=>pairs.map(([value,name])=>'<option value="'+esc(value)+'"'+
    (key===value?' selected':'')+'>'+esc(name)+'</option>').join('');
  const report=(name,path)=>'<a target="_blank" rel="noopener noreferrer" href="https://github.com/SaiManas2106/detour-loop/blob/main/'+
    path+'">'+esc(name)+' <span aria-hidden="true">↗</span></a>';
  const chart=(name,note,items,max=Math.max(...items.map(r=>r[1])))=>{
    return '<div class="outChart"><div class="outKicker">'+esc(name)+'</div>'+items.map(([label,value,description])=>
      '<div class="outRow"><span>'+esc(label)+'</span><b>'+esc(description)+'</b>'+
      '<div aria-hidden="true"><div style="width:'+(value*100/max).toFixed(2)+'%"></div></div></div>'
    ).join('')+'<p>'+esc(note)+'</p></div>';
  };
  const details=(title,body)=>'<details><summary>'+esc(title)+'</summary>'+body+'</details>';
  const origin='https://github.com/SaiManas2106/detour-loop/blob/49792ae6e6e86afaf41ef3746a50963166af613e/docs/';
  const buttons=[
    ['impact',draft.methods.all.lines+' → '+draft.methods.revised.lines+' lines','First review · 5 fictional drafts'],
    ['languages',Object.keys(field.languages).length+' languages',field.rows.length+' passages tested'],
    ['performance',Math.round(full/cached)+'× faster','Cached vs full run · engine time']
  ];
  metrics.innerHTML=buttons.map(([key,title,desc])=>
    '<button data-outcome="'+key+'" aria-controls="walkOutcomes"><span>'+esc(title)+'</span>'+
    '<small>'+esc(desc)+'</small><b aria-hidden="true">↗</b></button>').join('');
  function layout(kicker,title,intro,body,right,link){
    panel.innerHTML='<div class="outIntro"><div class="walkTag">'+esc(kicker)+'</div>'+
      '<h1 id="outTitle" tabindex="-1">'+esc(title)+'</h1><p class="walkIntro">'+esc(intro)+'</p>'+body+'</div>'+
      '<div class="outPanel">'+right+'</div><div class="outLinks">'+link+
      '<button class="walkLink" id="outDesk">Open the impact report in the desk <span aria-hidden="true">↗</span></button></div>';
  }

  let draftId='all', strict=false;
  function queue(){
    layout('Editorial workload · Five fictional drafts','Which lines need a second look?',
      'A bulletin editor starts with 22 sentences. The agent brings 12 to the front, including every sentence marked relevant in the original review.',
      '<div class="outForm"><label for="outStation">Choose a draft</label><select id="outStation">'+
      options([['all','All five stations'],...draft.cases.map(c=>[c.station,c.name])],draftId)+'</select>'+
      '<label class="outToggle"><input type="checkbox" id="outStrict"'+(strict?' checked':'')+
      '>Count only unambiguous references</label></div>'+
      '<p class="outNote">This measures the initial reading list. An editor can still open the rest of the draft. Human review time was not measured.</p>'+
      '<button id="outHeading" class="walkPrimary">Would you reuse lift 858? <span aria-hidden="true">→</span></button>'+
      '<button id="outCopies">Try a copy error from the Boston replay <span aria-hidden="true">→</span></button>',
      '<div id="outQueue"></div>',report('See workload methods','docs/impact.md'));
    function update(){
      draftId=$('#outStation').value;
      strict=$('#outStrict').checked;
      const cases=draft.cases.filter(c=>draftId==='all'||draftId===c.station);
      const relevant=cases.flatMap(c=>c.expected).filter(id=>!strict||!draft.ambiguous.includes(id));
      function method(key){
        const ids=cases.flatMap(c=>c.methods[key]);
        return {ids,found:ids.filter(i=>relevant.includes(i)).length};
      }
      const all=method('all'), queue=method('revised'), simple=method('simple');
      const saved=all.ids.length-queue.ids.length, extra=queue.ids.length-queue.found;
      const tied=simple.found===queue.found && simple.ids.length===queue.ids.length;
      const source=new Map(study.bulletins.map(item=>[item.id,item]));
      const names=new Map(cases.map(c=>[c.station,c.name]));
      const lines=all.ids.map(id=>{
        const text=source.get(id).text, included=queue.ids.includes(id);
        const decision=included?(relevant.includes(id)?'Review':'Extra question'):'Outside shortlist';
        return '<li><b>'+esc(names.get(source.get(id).station))+' · '+esc(decision)+'</b>'+esc(text)+'</li>';
      }).join('');
      const note=queue.found+' of '+relevant.length+' relevant lines found · '+extra+' extra';
      const chartRows=[['all','Read everything'],['number','Lift numbers only'],['revised','Agent shortlist']].map(([key,title])=>{
        const s=method(key);
        return [title,s.ids.length,s.ids.length+(s.ids.length===1?' line · ':' lines · ')+s.found+'/'+relevant.length+' found'];
      });
      const summary=saved+' fewer lines to open first';
      const share=Math.round(100*saved/all.ids.length);
      $('#outQueue').innerHTML=chart('Sentences shown',share+'% fewer lines on the initial list',chartRows)+
        '<div class="walkBody"><div role="status" aria-atomic="true"><strong>'+esc(summary)+'</strong><p class="walkText">'+esc(note)+
        '. '+(tied?'A simple local rule matched the shortlist totals.':'The simple local rule showed '+simple.ids.length+' and found '+simple.found+'.')+
        '</p></div>'+details('Inspect the '+all.ids.length+' draft lines','<ul class="walkLines">'+lines+'</ul>')+'</div>';
    }
    $('#outStation').onchange=$('#outStrict').onchange=update;
    update();
  }

  let timing='median';
  let copyIndex='0';
  function heading(){
    const example=JSON.parse($('#headingAudit').textContent);
    const {alert,unit,modes,copy_revisions,affected,retained_links,lost_warnings}=example;
    const body='The notice suggests lift '+unit+' for another platform and offers a shuttle option.';
    const title='Lift '+unit+' is unavailable for maintenance.';
    const draft='<div class="outHead" id="headingDraft"><div class="outKicker">Example draft</div><strong>Use lift '+unit+'.</strong></div>';
    layout('Tufts Medical Center · Boston','Would you keep this line?',
      'You receive the directions from an elevator alert. The heading is missing. The number in your draft matches the directions.',
      '<div id="headingStudy"><p class="outNote">Choose an action to reveal the missing heading. This exercise runs on your device.</p></div>',
      draft+'<div class="walkBody" id="headingTask">'+
      '<div class="outKicker">Copied directions</div><p>'+body+'</p>'+
      '<div class="headingChoices" role="group" aria-label="Your draft decision">'+
      '<button class="walkPrimary" id="headingKeep">Keep the line</button>'+
      '<button class="walkPrimary" id="headingHold">Hold for review</button></div>'+
      '</div><div class="headingSource">MBTA alert '+alert+' · 31 October 2023 · Paraphrased<br>Local replay · Historical data</div>',
      '<button class="walkLink" id="headingBack">← Compare the reading lists</button>'+
      report('Check this revision and all counts','docs/field-loss.md'));

    function reveal(held){
      const task=$('#headingTask');
      task.innerHTML='<h2 id="headingVerdict" tabindex="-1">'+
        (held?'Keep the hold.':'Reconsider this line.')+' The heading says lift '+unit+' is closed.</h2>'+
        '<p>Ask the issuer to resolve the conflict. Verify the shuttle separately.</p>'+
        '<div class="walkControls" role="group" aria-label="Compare alert fields">'+
        [['original','Both fields'],['body','Body only'],['heading','Heading only']].map(([key,label])=>
          '<button data-fields="'+key+'" aria-controls="headingRead">'+label+'</button>').join('')+'</div>'+
        '<div id="headingRead" role="status" aria-atomic="true"></div>'+
        '<button class="walkLink" id="headingReset">Try again</button>';
      $('#headingStudy').innerHTML=chart('Specific warnings on '+affected+' closure drafts',
        'Controlled replay of '+copy_revisions+' Boston alert revisions. Every draft still goes to an editor.',
        [['With heading',modes.original.warnings,modes.original.warnings+' of '+affected],
         ['Body only',modes.body.warnings,modes.body.warnings+' of '+affected]],affected)+
        '<p class="outNote">Copying only the directions kept all '+retained_links+
        ' passenger links but lost '+lost_warnings+' specific warnings. Keep the two fields together.</p>';
      const buttons=task.querySelectorAll('[data-fields]');
      function compare(key){
        const mode=modes[key];
        for(const button of buttons)button.setAttribute('aria-pressed',String(button.dataset.fields===key));
        const first=mode.affected.length?'<p><b>Heading</b> · '+title+'</p>':'';
        const second=mode.passenger.length?'<p><b>Body</b> · '+body+'</p>':'';
        const outcome=mode.conflicts.length?'Specific warning · Same lift closed and recommended':
          mode.action==='blocked'?'Specific warning · No recommendation visible':'General hold · No closure visible';
        $('#headingRead').innerHTML=first+second+'<p class="headingAction">'+outcome+'</p>'+
          '<p class="outNote">Across this sample · '+mode.warnings+' of '+affected+' specific warnings and '+
          mode.links+' of '+retained_links+' passenger links.</p>';
      }
      for(const b of buttons)b.onclick=()=>compare(b.dataset.fields);
      compare('original');
      $('#headingReset').onclick=()=>{heading();$('#headingKeep').focus()};
      $('#headingVerdict').focus();
    }
    $('#headingHold').onclick=()=>reveal(true);
    $('#headingKeep').onclick=()=>reveal(false);
  }

  function copies(){
    const data=JSON.parse($('#copyAudit').textContent), t=data.totals;
    const edits=t.lift_blocked+t.address_changed, notices=t.original_same+t.original_conflict;
    const stations=['Assembly','Downtown Crossing','Tufts Medical Center','Assembly'];
    const names=['A closed lift','A street address','An unchanged contradiction','A matching number'];
    const roles=['Closed lift','Street address','Closed lift','Closed lift'];
    const reasons=[
      'The draft sends passengers to the lift reported unavailable. Restore the original instruction, then check the source again.',
      'The draft turns a street number into a lift. Verify the equipment ID against the original before handing it on.',
      'The source itself gives conflicting instructions. Ask the operator to resolve them before reusing this sentence.',
      'The draft preserves the suggested ID. Continue normal editorial checks, including access conditions and timing.'
    ];
    layout('Copy check · Historical Boston notices','Right number, wrong lift?',
      'Every edited draft reuses a number from the source. Checking only for new numbers misses all '+edits+' edits.',
      '<div class="outForm"><label for="copyExample">Choose an example</label><select id="copyExample">'+
      options(names.map((s,i)=>[String(i),s]),copyIndex)+'</select></div>'+
      '<div id="copySummary"><div class="copyTotals"><div><strong>'+t.lift_blocked+'</strong>closed lift warnings</div>'+
      '<div><strong>'+t.address_changed+'</strong>other changes</div>'+
      '<div><strong>'+t.original_conflict+'</strong>source conflict</div></div>'+
      '<p class="outNote">'+edits+' simulated edits and '+notices+' unchanged notices. '+
      t.original_same+' originals had no number conflict. These are replay results, not reports of published errors.</p>'+
      '<button class="walkLink" id="copyBack">← Compare the reading lists</button></div>',
      '<div id="copyExampleBody" role="status" aria-atomic="true"></div>',
      report('Inspect the copy test','docs/number-edits.md'));
    const main=$('#copyExampleBody').closest('.outPanel');
    main.classList.add('copyEvidence');
    main.insertAdjacentElement('afterend',$('#copySummary'));
    function draw(){
      copyIndex=$('#copyExample').value;
      const i=Number(copyIndex), c=data.cases[i], first=c.number;
      const unchanged=c.was===null;
      const target=unchanged?(i===2?first:data.cases[0].was):c.was;
      const draft=unchanged?target:first;
      const action={same:'Continue review',changed:'Check the change',hold:'Hold for review'}[c.status];
      const row=(label,note,id)=>'<div class="copyRow"><div><small>'+esc(label)+'</small>'+esc(note)+
        '</div><strong>'+esc(id)+'</strong></div>';
      $('#copyExampleBody').innerHTML='<div class="copyHeader"><div class="outKicker">'+esc(stations[i])+
        ' · Alert '+esc(String(c.id))+'</div><strong>'+(unchanged?'Unchanged notice':'Simulated edit')+'</strong></div>'+
        '<div class="copyRows">'+row('Heading',roles[i],first)+row('Original instruction','Use lift',target)+
        row('Draft instruction','Use lift',draft)+'</div><div class="copyAction '+(c.status==='same'?'copyOk':'')+
        '"><strong>'+esc(action)+'</strong><p>'+esc(reasons[i])+'</p></div>';
    }
    $('#copyExample').onchange=draw;
    draw();
  }

  function speed(){
    const c=workload.counts, pairs=workload.full_ms;
    layout('Engine performance · Boston archive','What makes repeated checks faster?',
      'When the wording stays the same, the engine can reuse its reading. It still checks which notices apply at each hour.',
      '<div class="outForm"><label for="outTiming">Compare paired runs</label><select id="outTiming">'+
      options([['median','Median times · six pairs'],...pairs.map((_,i)=>[String(i),'Pair '+(i+1)])],timing)+'</select></div>'+
      '<p class="outNote">Recorded on one laptop with repetitive historical text. The timer excludes data loading, cloud search, the browser and the editor’s work.</p>',
      '<div id="outSpeed"></div>',report('Inspect all six timing pairs','data/workload.json'));
    function update(){
      timing=$('#outTiming').value;
      const base=timing==='median'?full:pairs[Number(timing)];
      const current=timing==='median'?cached:workload.cached_ms[Number(timing)];
      const label=(base/current).toFixed(1)+'× faster in this replay';
      $('#outSpeed').innerHTML=chart('Time for '+number(c.observations)+' hourly checks',label,
        [['Read each time',base,seconds(base)],['Reuse unchanged text',current,seconds(current)]])+
        '<div class="walkBody"><div role="status" aria-atomic="true"><strong>Same decisions and evidence</strong>'+
        '<p class="walkText">'+seconds(base)+' → '+seconds(current)+'. '+number(c.reused)+' readings reused out of '+
        number(c.reads)+'. The engine parsed text '+number(c.parses)+' times.</p></div>'+
        details('How was this checked?', '<p>Both versions saw the same revisions in time order. Each pair began with a fresh cache. The test compared every output, including the evidence. The run order alternated between pairs.</p>'+
        '<p>'+report('Read the benchmark','tools/workload.py')+'</p>')+'</div>';
    }
    $('#outTiming').onchange=update;
    update();
  }
  const explanations={
    "priority/hewitt": "The reader now separates the two suggested lifts from the third lift under repair.",
    "nordic/sjrail": "A draft can name the right train and still omit an assistance booking condition. The reader now flags that condition.",
    "nordic/banenor": "The earlier reading missed a step for requesting help at a station. The replay flags it for review.",
    "multilingual/hamburg": "Numbers 7 and 8 identify tracks. The reader now flags the access condition without turning track numbers into lift instructions.",
    "multilingual/sejong": "An entrance and a lobby can have different directions. The replay recovered both lift numbers.",
    "multilingual/aix": "The earlier reading found all three lettered lifts. The replay also flags an access condition.",
    "actions/lombardy": "Rail assistance can depend on a passenger request. The reader now flags that condition for the editor.",
    "sections/cotai": "The letter A identifies an entrance. Neither reading treats it as a replacement lift.",
    "multilingual/capao": "A platform number can look like a lift ID. Neither reading invents a numbered replacement.",
    "nordic/aero": "The test asks whether the editor would be alerted to an emergency arrangement on a ferry.",
    "actions/madeleine": "A passenger may need advance notice for assistance. Both readings flag the condition.",
    "advice/utrecht": "Help with a transfer can depend on how a passenger asks. Both readings missed that condition.",
    "advice/murcia": "The coach notice includes arrangements for adapted seats. Both readings flag a condition."
  };
  const kinds={'operator-outage':'Operator outage','facility-outage':'Facility outage',
    'station-guide':'Station guide',venue:'Venue',guidance:'Guidance',contingency:'Contingency plan',
    'public-bridge':'Public bridge',restoration:'Restoration',reprint:'Reprint'};
  const showValue=v=>Array.isArray(v)?(v.length?v.join(', '):'None'):(v?'Yes':'No');
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  let group='ja', sourceKey=field.features.ja[0];
  function languages(){
    const rows=field.rows, whole=field.comparison.whole;
    const all=rows.length, early=whole.same_correct+whole.lost, late=whole.same_correct+whole.gained;
    const list=Object.entries(field.languages).sort((a,b)=>a[1].localeCompare(b[1],'en'));
    const matches=(r,g)=>g==='rail'?r.kind==='operator-outage':g==='all'||r.lang===g;
    const choices=[['all','All passages'],['rail','Operator outages'],...list].map(([key,title])=>
      [key,title+' · '+rows.filter(r=>matches(r,key)).length]);
    layout('Local reader · '+field.rounds+' test rounds','What changed across languages?',
      'From Swedish trains to Japanese lift repairs, see how one version reads '+all+' previously tested passages. Compare its results with the earlier readings and project labels.',
      '<div class="outForm"><label for="outLanguage">Language or source group</label><select id="outLanguage">'+
      options(choices,group)+'</select><label for="outPublisher">Source</label><select id="outPublisher"></select></div>'+
      '<p class="outNote">This replay covers transit notices, station guides and facilities. The project used AI assistance to label these examples.</p>',
      '<div id="outCase"></div>',report('See the full comparison','docs/field-panel.md#what-changed-across-the-268-passages'));
    function draw(){
      sourceKey=$('#outPublisher').value;
      const r=rows.find(item=>item.key===sourceKey);
      const featured=field.features[r.lang], region=r.key===featured[0]?featured[1]+' · ':'';
      const sourceType={direct:'Direct source',indexed:'Indexed excerpt',reprint:'Reprint'}[r.source];
      const route=origin+r.key.split('/')[0]+'-sources.md?plain=1#L'+r.line;
      const body=['Passenger lifts','Restricted lifts','Access condition'].map((name,i)=>{
        const exact=same(r.now[i],r.reference[i]), prior=same(r.first[i],r.reference[i]);
        const label=exact?(prior?'Matches':'Now matches'):(prior?'Changed · check':'Check');
        return '<tr><th scope="row">'+name+'</th><td>'+esc(showValue(r.first[i]))+'</td><td>'+
          esc(showValue(r.now[i]))+'<small class="'+(exact?'outOk':'outCheck')+'">'+label+'</small></td>'+
          '<td>'+esc(showValue(r.reference[i]))+'</td></tr>';
      }).join('');
      const question=group==='rail'?
        '<p class="walkText">These eight notices contain no numbered replacement recommendations. Three name restricted IDs that the reader missed. Open an individual case to check the details.</p>':'';
      const summary=whole.gained+' passages now match where the original reading differed. '+whole.lost+' moved the other way and '+whole.still_wrong+' still differ. The earlier versions varied by round.';
      const counts=field.comparison;
      const changes=[['passenger','Passenger lift IDs'],['closed','Restricted lift IDs'],['condition','Access conditions']].map(([key,title])=>{
        const m=counts[key];
        return '<li><b>'+title+'</b>'+m.found+' of '+(m.found+m.missed)+' labeled items found, '+
          m.extra+' extra. '+m.recovered+' recovered, '+m.dropped+' dropped.</li>';
      }).join('');
      $('#outCase').innerHTML='<div class="outHead" role="status" aria-atomic="true"><div class="outKicker">'+
        esc(region+field.languages[r.lang]+' · '+kinds[r.kind])+'</div><h2>'+esc(r.agency)+'</h2>'+
        '<p>'+esc(r.topic)+'</p></div><div class="walkBody">'+
        (explanations[r.key]?'<p class="outLesson">'+esc(explanations[r.key])+'</p>':'')+
        '<table class="outTable" aria-label="Recorded model readings and project labels"><thead><tr>'+
        '<th scope="col">Field</th><th scope="col">Earlier</th><th scope="col">Replay</th><th scope="col">Label</th></tr></thead>'+
        '<tbody>'+body+'</tbody></table><a class="outSource" href="'+esc(route)+'" target="_blank" rel="noopener noreferrer">'+
        esc(sourceType)+' · See source note <span aria-hidden="true">↗</span></a>'+question+
        details('All three fields matched · '+early+' → '+late+' of '+all,
          '<p>'+esc(summary)+'</p><p>These are totals for the whole catalog, including controls with no lift IDs. Counts below cover individual items.</p>'+
          '<ul class="walkLines">'+changes+'</ul><p>Only eight passages are operator outages. Select that group to inspect them.</p>')+'</div>';
    }
    function filter(change){
      group=$('#outLanguage').value;
      const filtered=rows.filter(r=>matches(r,group)).sort((a,b)=>a.agency.localeCompare(b.agency,'en'));
      if(change)sourceKey=field.features[group]?.[0]??filtered[0].key;
      $('#outPublisher').innerHTML=options(filtered.map(r=>[r.key,r.agency]),sourceKey);
      draw();
    }
    $('#outLanguage').onchange=()=>filter(true);
    $('#outPublisher').onchange=draw;
    filter(false);
  }

  return function show(name){
    for(const button of metrics.querySelectorAll('button')){
      button.setAttribute('aria-pressed',String((['copy','heading'].includes(name)?'impact':name)===button.dataset.outcome));
    }
    if(!name)return;
    ({impact:queue,copy:copies,heading,languages,performance:speed})[name]();
  };
}
