'use strict';
(() => {
  const el = id => document.getElementById(id);
  const datasets = JSON.parse(el('reportsData').textContent);
  const tabs = {different:'Reports differ',stopped:'Both stopped',unresolved:'Unresolved',listed:'Both listed',all:'All drafts'};
  const states = {listed:'Listed',stopped:'Stopped',unknown:'Unknown'};
  const fields = ['drafts','sourceA','sourceB'];
  const size = 5;
  let board, jobs, selection, filtered, filter, start, subset, trace, brief;
  const emova=()=>['ba','shift'].includes(el('dataset').value);

  function node(tag, value, cls) {
    const n = document.createElement(tag);
    if (value !== undefined) n.textContent = value;
    if (cls) n.className = cls;
    return n;
  }
  function button(value, pressed, click) {
    const b = node('button',value);
    b.type = 'button';
    b.setAttribute('aria-pressed',String(pressed));
    b.addEventListener('click',click);
    return b;
  }
  function titles() {
    if (el('dataset').value === 'shift') return ['Report B','Report C'];
    return el('dataset').value === 'prague' ? ['Direct copy','Indexed copy'] : ['Report A','Report B'];
  }
  function nameOf(job) {
    const [operator,line,station] = job.ref;
    const label = board.names?.[line + '/' + station];
    return label || [operator + ' · ' + line,station];
  }
  function report(title, side) {
    const card = node('div',undefined,side.stopped ? 'stop' : '');
    card.append(node('p',title,'kicker'));
    if (side.problem) card.append(node('strong',side.problem,'warn'));
    for (const row of side.hits) {
      const state=emova() && row[5]==='listed' ? 'Reported working' : states[row[5]];
      card.append(node('b',state),
        node('p','Lift ' + row[3] + (row[4] === '-' ? ' · No code' : ' · Code ' + row[4]),'help'));
    }
    if (!side.hits.length) card.append(node('p','No matching lift','help'));
    return card;
  }
  function decision(job) {
    if (job.kind === 'unresolved') {
      return [job.reason + ' · Verify the reference',
        (job.left.stopped || job.right.stopped ? 'A matching row reports a stop. ' : '') +
        'Check the printed ID and source rows with the operator before reusing this draft.'];
    }
    if (job.kind === 'different') {
      return ['Keep the draft on hold',el('dataset').value === 'prague'
        ? 'The copies disagree. Their order is unknown. Ask the operator which status applies.'
        : 'One report lists this lift as stopped. Confirm which report applies and whether the lift serves this journey.'];
    }
    if (job.kind === 'stopped') return ['Hold this direction',
      'Both reports mark this lift as stopped. Ask for a verified alternative before reusing the instruction.'];
    return ['Check the route before reuse',
      'Neither row reports a stop. The lift may lead to another platform. Check the source directions and access conditions.'];
  }
  function drawDetail() {
    const job=selection, [line,station]=nameOf(job);
    const [a,b]=titles(), [heading,action]=decision(job);
    el('where').textContent=line + (board.names ? ' · Station ' + job.ref[2] : '');
    el('name').textContent=station + ' · Lift ' + job.ref[3];
    el('draft').replaceChildren(node('small',board.names?'Example draft':'Draft label'),job.ref[4]);
    el('flag').textContent=tabs[job.kind] + ' · Review';
    el('reports').replaceChildren(report(a,job.left),report(b,job.right));
    // Show an internal-code mismatch only as a caution. Never use it to pick a lift.
    const code=job.left.hits[0]?.[4];
    const suffix=emova() && /^A([0-9]+)$/.exec(code)?.[1];
    const related=suffix && suffix!==job.ref[3] && board.first.find(
      r=>r[1]===job.ref[1] && r[2]===job.ref[2] && r[3]===suffix);
    el('identity').hidden=!related;
    el('identity').textContent=related
      ? 'Code '+code+' belongs to lift '+job.ref[3]+'. Lift '+suffix+' here has code '+related[4]+'. Dropping the letter would flag a different lift.'
      : '';
    el('swap').hidden=!emova() || !!related;
    el('reason').textContent=heading;
    el('action').textContent=action;
  }
  function drawList() {
    const end=Math.min(start+size,filtered.length);
    el('portion').textContent=end ? (start+1)+'–'+end+' of '+filtered.length : '0 matches';
    el('empty').textContent=end ? '' : 'No match in this list. Clear the search or try All drafts.';
    const list=el('list');
    list.replaceChildren();
    for (const job of filtered.slice(start,end)) {
      const [line,station]=nameOf(job);
      const b=button(station+' · Lift '+job.ref[3],job===selection,()=>{
        selection=job;
        for(const other of list.children) other.setAttribute('aria-pressed',String(other===b));
        drawDetail();
        el('name').focus();
      });
      b.append(node('span',line+' · '+tabs[job.kind]+(board.names?'':' · '+job.ref[4])));
      list.append(b);
    }
    el('pages').hidden=filtered.length<=size;
    el('prev').disabled=start===0;
    el('next').disabled=end===filtered.length;
    el('queuehelp').textContent={
      different:'Compare these rows first. A difference alone cannot establish that service resumed.',
      stopped:'These instructions still point to a reported stop. Keep them on hold even when nothing changes.',
      unresolved:'Review the identity and source rows. The comparison never resolves a tie by order.',
      listed:'These are status records. Check whether each lift actually connects the required locations.',
      all:'Every reference remains available. No review is silently cleared.'
    }[filter];
  }
  function jump(pos) {
    start=pos;
    selection=filtered[pos];
    el('evidence').hidden=!selection;
    if (selection) drawDetail();
    drawList();
  }
  function show(key) {
    filter=key;
    subset=jobs.filter(j=>key==='all'||j.kind===key);
    filtered=subset;
    el('find').value='';
    el('findLabel').hidden=subset.length<=size;
    for(const b of el('filters').children) b.setAttribute('aria-pressed',String(b.value===key));
    jump(0);
  }
  function preview(exact) {
    const {i,j,job}=trace.changes[Number(el('position').value)];
    el('exact').setAttribute('aria-pressed',String(exact));
    el('naive').setAttribute('aria-pressed',String(!exact));
    const cards=['first','second'].map((side,k)=>{
      const position=k && exact ? j : i;
      const row=board[side][position], card=node('div');
      card.append(node('span',titles()[k]+' · Row '+(position+1),'kicker'),
        node('p',board.names[row[1]+'/'+row[2]].join(' · ')),
        node('b','Lift '+row[3]+' · '+(row[5]==='stopped'?'Stopped':'Reported working'),
          row[5]==='stopped'?'stop':''));
      return card;
    });
    el('tracedRows').replaceChildren(...cards);
    el('outcome').textContent=!exact && i!==j
      ? 'Different lifts. Selecting the same row makes it look as if the status changed. Choose By lift ID to follow lift '+job.ref[3]+'.'
      : job.kind==='different'
        ? 'Same lift, different reports. Ask the operator which status applies.'
        : 'Same lift, same reported status. The entry moved from row '+(i+1)+' to row '+(j+1)+'.';
  }
  function explain() {
    const enabled=emova();
    el('reorder').hidden=!enabled;
    if (!enabled) return;
    trace=BoardReview.byPosition(board,jobs);
    const {changes,moved,actual}=trace;
    el('explain').textContent='Why do '+changes.length+' apparent changes become '+actual+' after matching lift IDs?';
    el('rowSummary').textContent=moved+' of '+jobs.length+' lifts moved to a different row. Matching the same row number would compare different lifts in '+
      changes.filter(item=>item.i!==item.j).length+' of the '+changes.length+' apparent status changes.';
    el('position').replaceChildren(...changes.map(({i,job},k)=>{
      const opt=node('option','Row '+(i+1)+' · '+nameOf(job)[1]+' · Lift '+job.ref[3]);
      opt.value=String(k);
      return opt;
    }));
    el('position').selectedIndex=changes.findIndex(item=>item.i!==item.j);
    preview(false);
  }
  el('position').addEventListener('change',()=>preview(false));
  el('exact').addEventListener('click',()=>preview(true));
  el('naive').addEventListener('click',()=>preview(false));
  function jumpToDraft(i) {
    const job=jobs[i];
    show(job.kind);
    const pos=filtered.indexOf(job);
    start=pos-pos%size;
    selection=job;
    drawList();
    drawDetail();
    el('name').focus();
  }
  function displayStation(pos) {
    const group=brief.groups[pos];
    el('stationGroup').selectedIndex=pos;
    el('groupCount').textContent=(pos+1)+' of '+brief.groups.length;
    el('backNote').disabled=pos===0;
    el('nextNote').disabled=pos===brief.groups.length-1;
    const entries=group.items.map(i=>{
      const job=jobs[i], b=node('button');
      b.type='button';
      const state=job.kind==='stopped' ? 'Stopped in both' : job.reason||tabs[job.kind];
      b.append(node('b','Lift '+job.ref[3]),node('span',state),node('span','→'));
      if (!board.names) b.append(node('small','#'+(i+1)+' · '+job.ref[4]));
      b.addEventListener('click',()=>jumpToDraft(i));
      return b;
    });
    el('noteItems').replaceChildren(...entries);
    el('noteItems').scrollTop=0;
  }
  function prepareBrief() {
    brief=BoardReview.handoff(jobs);
    const {flagged,changed,omitted,routes,groups}=brief;
    const plural=(n,unit)=>n+' '+unit+(n===1?'':'s');
    el('shiftTitle').textContent='Shift handoff · '+plural(flagged,'flagged reference')+' in '+plural(groups.length,'station note');
    el('shiftQuestion').textContent=!flagged?'What still needs review?':
      !changed?'No status changes. What stays on hold?':'What would a list of changes miss?';
    if (!changed && jobs.some(j=>j.kind==='unresolved'))
      el('shiftQuestion').textContent='What still needs confirmation?';
    el('gap').textContent=!flagged
      ? 'Both reports list each reference. Check where each lift leads before reusing a direction.'
      : !changed ? 'A list of changes would be empty. Carry forward '+
        plural(omitted,'flag')+' for the next editor.'
      : !omitted ? 'Every flagged reference has a status difference. Confirm which report applies.'
      : 'Checking only '+plural(changed,'difference')+' would leave out '+plural(omitted,'other flag')+
        '. Keep every flagged reference together with its station.';
    el('coverage').textContent=plural(routes.length,flagged?'other route check':'route check')+
      ' · '+(jobs.length===1?'This reference still requires review.':'All '+jobs.length+' references still require review.');
    el('groupCard').hidden=!groups.length;
    el('stationGroup').replaceChildren(...groups.map(({items},i)=>{
      const [line,station]=nameOf(jobs[items[0]]);
      const opt=node('option',station+' · '+line+' ('+items.length+')');
      opt.value=String(i);
      return opt;
    }));
    if (groups.length) displayStation(0);
    el('handoff').open=el('dataset').value==='shift';
  }
  el('stationGroup').addEventListener('change',()=>displayStation(el('stationGroup').selectedIndex));
  el('backNote').addEventListener('click',()=>displayStation(el('stationGroup').selectedIndex-1));
  el('nextNote').addEventListener('click',()=>displayStation(el('stationGroup').selectedIndex+1));
  function open(source) {
    const rows=BoardReview.compare(source.refs,source.first,source.second);
    const counts=BoardReview.count(rows);
    board=source;
    jobs=rows;
    counts.all=jobs.length;
    const info = {
      ba:[
        'Two historical Emova reports, 30 December 2026. Each lift has an example draft. Start with the one status that changed.',
        'Both captures cover 42 Buenos Aires stations with numbered lifts. Report B was downloaded at 22:02 UTC. Times of service changes are unknown.',
        'At Correo Central, code A1 means lift 4 and A4 means lift 1. Removing the letter could send the editor to the wrong lift.'],
      shift:[
        'Buenos Aires · 30 December 2026. Compare the 22:02 and 22:31 UTC reports. The lift rows moved again. Which directions would you carry into the next shift?',
        'Two historical Emova reports, B and C. Each printed ID has one fictional draft. The times are download times.',
        'The same 115 lifts at 42 stations appear in both. Grouping by station keeps each flagged reference visible. A station note is an editorial task, never an instruction to passengers.'],
      prague:[
        'Two saved views of the Prague metro. Check the disagreement, then inspect the repeated number under Unresolved.',
        'The direct DPP capture and a search-index copy each contain 86 lift rows. There are 85 distinct station and lift references. The example drafts use these exact IDs.',
        'The copies have no reliable event order. Radlická lists 417 twice. The desk retains both entries and asks for a check.'],
      mine:[
        'Checking '+rows.length+' draft references against the two reports you supplied. Every row still needs human review.',
        'You supplied the draft keys and both reports. Only the exact printed lift ID within the operator, line and station is matched.',
        'Edit any field to invalidate the results. Recheck after changes. No automated status lookup is performed.']
    }[el('dataset').value];
    ['summary','origin','caution'].forEach((id,i)=>el(id).textContent=info[i]);
    el('filters').replaceChildren(...Object.entries(tabs).map(([key,title])=>{
      const b=button(title,false,()=>show(key));
      b.prepend(node('b',counts[key]));
      b.value=key;
      b.disabled=!counts[key];
      return b;
    }));
    el('workspace').hidden=false;
    show(Object.keys(tabs).find(k=>counts[k]));
    prepareBrief();
    explain();
  }
  function invalidate() {
    selection=board=jobs=filtered=subset=null;
    el('find').value='';
    el('sample').disabled=fields.some(id=>el(id).value.length>0);
    el('workspace').hidden=true;
    el('reorder').open=false;
    trace=brief=null;
    el('handoff').open=false;
    for (const id of ['shiftTitle','stationGroup','groupCount','noteItems','shiftQuestion','coverage','gap',
                      'position','tracedRows','outcome','rowSummary','explain']) el(id).replaceChildren();
    el('context').open=false;
    for(const id of ['reports','name','where','draft','list','summary','filters','flag','invalid',
                      'identity','empty','portion','queuehelp','origin','caution','action','reason']) el(id).replaceChildren();
  }
  function changeDataset() {
    invalidate();
    const id=el('dataset').value;
    el('custom').hidden=id!=='mine';
    if (id!=='mine') open(datasets[id]);
  }
  el('dataset').addEventListener('change',changeDataset);
  el('custom').addEventListener('input',invalidate);
  el('sample').addEventListener('click',()=>{
    invalidate();
    const sample=['Demo | Blue | Harbour | 07 | Morning notice\nDemo | Blue | Harbour | 7 | Evening notice',
      'Demo | Blue | Harbour | 07 | N | stopped\nDemo | Blue | Harbour | 7 | S | listed',
      'Demo | Blue | Harbour | 07 | N | listed\nDemo | Blue | Harbour | 7 | S | listed'];
    fields.forEach((id,i)=>el(id).value=sample[i]);
    el('sample').disabled=true;
    el('drafts').focus();
  });
  el('clear').addEventListener('click',()=>{
    fields.forEach(id=>el(id).value='');
    invalidate();
    el('drafts').focus();
  });
  el('custom').addEventListener('submit',event=>{
    event.preventDefault();
    invalidate();
    try {
      const [refs,first,second]=fields.map((id,i)=>BoardReview.parse(el(id).value,i?6:5,['Drafts','Report A','Report B'][i]));
      open({refs,first,second});
      el('name').focus();
    } catch (e) {
      invalidate();
      el('invalid').textContent=e.message;
    }
  });
  el('find').addEventListener('input',()=>{
    const query=el('find').value.trim().toLowerCase();
    filtered=subset.filter(j=>[...nameOf(j),...j.ref,...j.left.hits.map(r=>r[4]),...j.right.hits.map(r=>r[4])]
      .some(value=>value.toLowerCase().includes(query)));
    jump(0);
  });
  el('swap').addEventListener('click',()=>{
    show('all');
    el('find').value='Correo Central';
    el('find').dispatchEvent(new Event('input'));
    const pos=filtered.findIndex(j=>j.ref[3]==='4');
    if (pos>=0) {
      selection=filtered[pos];
      drawDetail();
      drawList();
      el('name').focus();
    }
  });
  el('prev').addEventListener('click',()=>{jump(start-size);el('list').firstElementChild.focus();});
  el('next').addEventListener('click',()=>{jump(start+size);el('list').firstElementChild.focus();});
  function saveFile(body,type,name) {
    const url=URL.createObjectURL(new Blob([body],{type}));
    const a=node('a');
    a.href=url;
    a.download=name;
    a.click();
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  el('saveShift').addEventListener('click',()=>{
    if (!brief || el('workspace').hidden) return;
    const body=BoardReview.brief(board,jobs,el('dataset').selectedOptions[0].textContent,titles());
    saveFile(body,'text/plain;charset=utf-8','detour-shift-brief.txt');
  });
  el('save').addEventListener('click',()=>{
    if(!selection || el('workspace').hidden) return;
    const note={version:1,dataset:el('dataset').selectedOptions[0].textContent,
      example:!!board.names,station:nameOf(selection),referenceFields:['operator','line','station','printed','draft label'],
      reportFields:['operator','line','station','printed','asset','status'],
      sources:titles(),digests:board.names?[board.original,board.followup]:null,
      review:selection,next:decision(selection),scope:'Evidence for an editor. No clearance or current status.'};
    saveFile(JSON.stringify(note,null,2)+'\n','application/json','detour-board-review.json');
  });
  if (location.hash==='#shift') el('dataset').value='shift';
  changeDataset();
})();
