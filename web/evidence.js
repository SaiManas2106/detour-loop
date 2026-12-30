'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const sample = JSON.parse($('sample').textContent);
  const firstTasks = new Map([['forgeR01','Two lifts'],['forgeR03','Adult fare'],['glenQ06','Last bus']]);
  const choices = [...sample.sets.follow, ...sample.sets.test].sort((a,b)=>
    Number(firstTasks.has(b.id))-Number(firstTasks.has(a.id)));
  const methods = {pine: 'Recorded Pinecone ranking', word: 'Local BM25 word search', source: 'Original draft order'};
  const title = s => s[0].toUpperCase()+s.slice(1);
  const el = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  let review, note, custom = false;
  const selected = new Set();
  for (const [i, row] of choices.entries()) {
    const label = (i+1)+' · '+title(row.station)+' · '+(firstTasks.get(row.id)||row.question);
    const option = new Option(label, row.id);
    option.title=row.question;
    $('case').add(option);
  }
  $('case').value='forgeR01';

  // Only for the editor’s own text. Terms absent everywhere receive no score.
  // BM25 parameters follow the reproducible local comparator in tools/wide_eval.py.
  function localOrder(question, lines) {
    const words = text => text.normalize('NFKC').toLowerCase().match(/[\p{L}\p{N}_]+/gu) || [];
    const terms = [...new Set(words(question))];
    const docs = lines.map(text => {
      const tokens = words(text), counts = new Map();
      for (const term of tokens) counts.set(term, (counts.get(term)||0)+1);
      return {counts, size:tokens.length};
    });
    const n = docs.length, mean = docs.reduce((s,d) => s+d.size, 0)/n || 1;
    const frequency = terms.map(term => docs.filter(d => d.counts.has(term)).length);
    const scores = docs.map(d => terms.reduce((sum,term,j) => {
      const f = d.counts.get(term) || 0, count = frequency[j];
      return sum + Math.log(1+(n-count+.5)/(count+.5))*f*2.2/(f+1.2*(.25+.75*d.size/mean));
    },0));
    return {match:scores.some(score=>score>0),order:docs.map((_,i)=>i).sort((a,b)=>scores[b]-scores[a] || a-b)};
  }

  function forgetNote() {
    note = null;
    $('receipt').hidden = true;
    for (const id of ['verdict','reason','references','reviewed']) $(id).replaceChildren();
  }
  function reset() {
    forgetNote();
    selected.clear();
    review = null;
    $('work').hidden = true;
    for (const id of ['lines','place','method','question','invalid','counter','selection','remaining']) $(id).replaceChildren();
  }
  function refresh() {
    const {shown,lines} = review;
    const left = lines.length-shown;
    $('counter').textContent=shown+' of '+lines.length+' shown';
    $('selection').textContent=selected.size ? 'Selected from draft · '+[...selected].map(key=>review.lines.find(d=>d.key===key).number).sort((a,b)=>a-b).join(', ') : 'No lines selected.';
    $('expand').hidden = left===0;
    $('more').hidden = left<=2;
    $('cite').disabled = !selected.size;
    $('missing').disabled = left!==0;
    $('remaining').textContent = left ? 'Open the full draft before marking evidence missing. '+left+' lines remain.' :
        'All lines are visible. If a fact is missing, keep any partial evidence selected.';
  }
  function show(count, focus) {
    forgetNote();
    const start = review.shown;
    review.shown = Math.min(review.lines.length, start+count);
    for (const d of review.lines.slice(start, review.shown)) {
      const label = el('label',undefined,'sentence'), check=el('input');
      check.type='checkbox';
      check.addEventListener('change',()=>{
        forgetNote();
        if (check.checked) selected.add(d.key); else selected.delete(d.key);
        refresh();
      });
      label.append(check, el('span','Line '+d.number,'tag'), el('span',d.text));
      $('lines').append(label);
    }
    refresh();
    if (focus) $('lines').children[start]?.querySelector('input').focus();
  }
  function begin(station, question, method, lines, task=null) {
    reset();
    review = {station,question,method,lines,task,shown:0,expansions:0};
    $('place').textContent=station+(task?' · Fictional draft':' · Your draft');
    $('question').textContent=question;
    $('method').textContent=methods[method]+(task?' · Compare your choice with the reference after you decide.':' · Runs in this tab. You decide whether the evidence is sufficient.');
    $('work').hidden=false;
    show(2,false);
  }
  function practice() {
    const q=choices.find(row=>row.id===$('case').value);
    const method=$('order').value;
    const lines=q.order[method].map(key=>({key, text:sample.docs[key],number:q.order.source.indexOf(key)+1}));
    begin(title(q.station),q.question,method,lines,q);
  }
  function decide(decision) {
    if (!review) return;
    const {station,question,method,lines,shown,expansions,task}=review;
    if ((decision==='cite' && !selected.size) || (decision==='missing' && shown!==lines.length)) return;
    forgetNote();
    const quotes=lines.slice(0,shown).filter(d=>selected.has(d.key)).map(d=>({line:d.number,text:d.text}));
    note={scope:'Private reading note. Check original notices before reuse. No publication or route approval.',
          practice:!!task,station,question,order:methods[method],decision,quotes,
          linesShown:shown,totalLines:lines.length,expansions};
    let verdict={cite:'Citations selected for review',missing:'Missing evidence · Hold for clarification',
                 defer:'Second review requested'}[decision];
    let reason='Check every requested fact against the full source. Neither the ranking nor these selections establish that a lift works.';
    let matched=false;
    // The reference is consulted only after a choice and never affects ranking, expansion or eligibility.
    if (task) {
      const required=task.expected, absent=required.length===0;
      const uncovered=required.filter(key=>!selected.has(key)).map(key=>task.order.source.indexOf(key)+1);
      matched = absent ? decision==='missing' && !selected.size :
        decision==='cite' && !uncovered.length && quotes.length===required.length;
      if (matched) verdict=absent?'Correct · No supporting line':'All required lines selected';
      else if (decision!=='defer') {
        if (absent) verdict='The draft lacks this answer';
        else if (uncovered.length) verdict='Still needed · Line '+uncovered.join(', ');
        else verdict=quotes.length>required.length?'Remove unrelated lines':'The draft contains the evidence';
      }
      reason=task.reason;
      note.reference={matched,lines:required.map(key=>task.order.source.indexOf(key)+1),reason};
    }
    $('verdict').textContent=verdict;
    $('verdict').className=matched?'good':'warn';
    $('reason').textContent=reason;
    for (const quote of quotes) $('references').append(el('p','Line '+quote.line+' · '+quote.text));
    $('reviewed').textContent=shown+' of '+lines.length+' lines shown. '+expansions+' expansions. Nothing published.';
    $('receipt').hidden=false;
    $('receipt').focus();
  }
  $('save').onclick=()=>{
    if (!note) return;
    const file=el('a');
    file.href=URL.createObjectURL(new Blob([JSON.stringify(note,null,2)],{type:'application/json'}));
    file.download='detour-evidence-note.json';
    file.click();
    setTimeout(()=>URL.revokeObjectURL(file.href),1000);
  };
  for (const d of ['cite','missing','defer']) $(d).onclick=()=>decide(d);
  for (const id of ['more','all']) $(id).onclick=()=>{
    review.expansions++;
    show(id==='more'?2:review.lines.length,true);
  };
  $('case').onchange=$('order').onchange=practice;
  $('next').onclick=()=>{
    $('case').selectedIndex=($('case').selectedIndex+1)%choices.length;
    practice();
    $('question').focus();
  };
  $('mode').onclick=()=>{
    custom=!custom;
    $('form').reset();
    $('custom').hidden=!custom;
    $('examples').hidden=$('impact').hidden=custom;
    $('mode').textContent=custom?'Clear and return to practice':'Use my draft';
    if (custom) $('station').focus();
    else { practice(); $('case').focus(); }
  };
  $('form').oninput=$('form').onreset=reset;
  $('form').onsubmit=e=>{
    e.preventDefault();
    reset();
    const station=$('station').value.trim(), q=$('ask').value.trim();
    const lines=$('copy').value.split(/\r?\n/).map((text,i)=>({text:text.trim(),number:i+1,key:String(i)})).filter(d=>d.text);
    if (!q || !station || !lines.length || lines.length>100) {
      $('invalid').textContent='Enter a name, a question and 1 to 100 nonblank lines.';
      return;
    }
    const ranked=localOrder(q,lines.map(d=>d.text));
    begin(station,q,ranked.match?'word':'source',ranked.order.map(i=>lines[i]));
    if (!ranked.match) {
      $('method').textContent='No shared words found. Check the full draft in its original order, including possible alternative wording.';
      show(lines.length,false);
    }
    $('question').focus();
  };
  for (const group of ['test','follow']) {
    const result=sample.summary[group], table=el('table');
    table.append(el('caption',(group==='test'?'Earlier':'Follow-up')+' · '+sample.sets[group].length+' questions'));
    const heads=table.insertRow();
    for (const text of ['Review','Lines','Expansions']) heads.append(el('th',text));
    for (const [name,key,description] of [
        ['pine','pairs','Pinecone · Pairs'],['pine','rest','Pinecone · Two then rest'],
        ['word','pairs','Word search · Pairs'],['source','pairs','Draft order · Pairs'],['source','full','Full draft']]) {
      const r=table.insertRow(), scores=result[name][key], heading=el('th',description);
      heading.scope='row';
      r.append(heading,el('td',scores.lines),el('td',scores.expansions));
    }
    $('numbers').append(table);
  }
  $('form').reset();
  practice();
})();
