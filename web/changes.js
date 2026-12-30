'use strict';
{
  const byId = id => document.getElementById(id);
  const el = (tag, text, cls) => {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  };
  const button = (text, click, cls = '') => {
    const n = el('button', text, cls);
    n.type = 'button';
    n.addEventListener('click', click);
    return n;
  };
  const {pairs, facts} = JSON.parse(byId('examples').textContent);
  const exercises = [
    ['What should happen to a draft recommending 831?', 'Hold it for verification', 'Reuse it as written', 0,
      'The later notice recommends 831 while still naming it as closed. Hold the instruction and ask the operator for a verified alternative.'],
    ['Does the missing warning mean 983 reopened?', 'Yes, use 983', 'Check the source again', 1,
      'Both versions still report 983 as closed. A specific warning disappeared in the second reading. The prior version can point you to the right number without asserting its current status.'],
    ['Can you carry the earlier decision forward?', 'No, verify both roles', 'Yes, it is the same alert', 0,
      'The alert ID stayed the same but the facility changed. The closed and recommended lifts swapped roles. Check the revised notice from scratch.'],
    ['Did the first reading identify every alternative?', 'Yes, trust the list', 'Check the complete wording', 1,
      'The first notice also named lift 904 after a platform description. The reader missed it. A change list cannot recover an ID never detected in either reading.']
  ];
  let selected = 0, index = 0, item = pairs[0], privateTexts = null;
  const stamp = s => new Date(s * 1000).toISOString().replace('T', ' · ').slice(0,21) + ' UTC';
  function card(row, label) {
    const n = el('section', undefined, 'card' + (label === 'Update' ? ' latest' : ''));
    const line = el('div', undefined, 'row');
    line.append(el('span', label, 'tag'), el('span', stamp(row.modified), 'time'));
    n.append(line);
    for (const [role, name] of [['affected', 'Read as closed'], ['passenger', 'Read as suggested']]) {
      const field = el('div', undefined, 'slot');
      field.append(el('span', name));
      for (const code of row[role].current) field.append(el('span', code, 'id ' + (row.conflicts.includes(code) ? 'both' : role)));
      if (!row[role].current.length) field.append(el('span', 'No ID found', 'none'));
      n.append(field);
    }
    return n;
  }
  function notice(row) {
    const n = el('section', undefined, 'notice' + (row.conflicts.length ? ' warn' : ''));
    n.append(el('div', 'Editorial check', 'tag'));
    if (row.reset) n.append(el('h3', 'The equipment reference changed.'), el('p', 'Start a fresh review. No prior lift reading was carried across this change.'));
    if (row.conflicts.length) n.append(el('h3', 'Same ID in both roles · ' + row.conflicts.join(', ')), el('p', 'Hold the conflicting instruction. Verify which lift the operator intends.'));
    let questions = false;
    for (const [role, description] of [['affected', 'closed'], ['passenger', 'suggested']]) {
      for (const [code, origin] of Object.entries(row[role].check)) {
        const p = el('p');
        p.append(el('strong', 'Recheck ' + code + '. '), document.createTextNode('Last read as ' + description +
          ' in version ' + (origin + 1) + '. The current reading no longer identifies that role.'));
        n.append(p);
        questions = true;
      }
    }
    if (questions) n.append(el('p', 'Earlier readings are questions for the editor. They cannot establish current service.', 'fine'));
    if (!row.reset && !row.conflicts.length && !questions) n.append(el('h3', row.reason === 'added' ? 'New lift evidence' : 'Verify the full wording.'),
      el('p', 'Check dates, locations and access conditions. Matching numbers alone cannot clear a draft.'));
    return n;
  }
  function textView(ordinal) {
    const details = el('details');
    const reading = item.readings[ordinal], body = el('p', undefined, 'sourceText');
    const text = Array.from(privateTexts[ordinal]);
    details.append(el('summary', 'Version ' + (ordinal + 1) + ' · read original wording'));
    let cursor = 0;
    for (const {start, end} of [...reading.spans].sort((a,b) => a.start - b.start)) {
      if (end <= cursor) continue;
      if (start > cursor) body.append(document.createTextNode(text.slice(cursor, start).join('')));
      body.append(el('mark', text.slice(Math.max(start,cursor), end).join('')));
      cursor = end;
    }
    body.append(document.createTextNode(text.slice(cursor).join('')));
    details.append(body);
    return details;
  }
  function paint() {
    const live = privateTexts !== null;
    const readings = item.readings;
    byId('work').hidden = false;
    byId('station').textContent = item.station;
    byId('ref').textContent = (live ? item.operator : 'MBTA archive') + ' / Alert ' + item.alert;
    byId('prev').hidden = index < 1;
    byId('next').hidden = index === 0;
    byId('next').textContent = index === readings.length - 1 ? (live ? 'Start again' : 'Next case →') : 'Next update →';
    byId('prev').textContent = live && index > 1 ? 'Previous' : 'Replay';
    const panels = el('div', undefined, 'columns');
    panels.append(card(readings[Math.max(0,index-1)], index < 2 ? 'First' : 'Version ' + index));
    const box = byId('change');
    box.replaceChildren(panels);
    if (index === 0) {
      const mask = el('div', undefined, 'card mask');
      const seconds = readings[1].modified - readings[0].modified;
      const duration = seconds < 120 ? seconds + ' seconds' : Math.floor(seconds/60) + ' min ' + (seconds%60) + ' sec';
      mask.append(el('span', 'Updated ' + duration + ' later', 'hint'), button('Reveal update →', () => {
        index = 1; paint(); byId('station').focus();
      }, 'solid'));
      panels.append(mask);
    } else {
      panels.append(card(readings[index], 'Update'));
      box.append(notice(readings[index]));
    }
    const source = byId('source');
    source.replaceChildren();
    if (live) {
      source.append(el('p', 'Check the original words, including any unmarked numbers. Highlights show only what the reader identified.', 'fine'));
      for(let j = index; j >= 0; j--) source.append(textView(j));
      if (index) source.prepend(wordingDiff(index));
    } else source.append(el('p', 'Recorded readings from historical notices. These summaries omit the original text.', 'fine'));
    byId('practice').hidden = live || index === 0;
    byId('reply').replaceChildren();
    const tests = byId('decisions');
    tests.replaceChildren();
    if (!live && index > 0) {
      const [question,a,b,right,reason] = exercises[selected];
      byId('prompt').textContent = question;
      [a,b].forEach((answer,i) => {
        const choose = button(answer, () => {
          for (const opt of tests.children) opt.setAttribute('aria-pressed',String(opt === choose));
          byId('reply').classList.toggle('retry', i !== right);
          byId('reply').replaceChildren(el('strong', i === right ? 'That keeps the decision with the editor.' : 'Check again.'), el('p', reason));
        });
        choose.setAttribute('aria-pressed','false');
        tests.append(choose);
      });
    }
  }
  function select(i) {
    selected = i; index = 0; item = pairs[i]; privateTexts = null;
    Array.from(byId('choices').children).forEach((n,j) => n.setAttribute('aria-pressed', String(i === j)));
    paint();
  }
  pairs.forEach((p,i) => {
    const n = button(p.station, () => select(i));
    n.prepend(el('span', '0' + (i+1)));
    byId('choices').append(n);
  });
  byId('prev').onclick = () => { index--; paint(); byId('station').focus(); };
  byId('next').onclick = () => {
    if (index < item.readings.length-1) {index++; paint();}
    else if (privateTexts) {index = 0; paint();}
    else select((selected+1)%pairs.length);
    byId('station').focus();
  };
  const stats = el('div', undefined, 'metrics');
  for (const [num,label] of [[facts.alerts, 'alerts in the Boston comparison'], [facts.resets, 'changes of equipment reference'],
      [facts.identified + ' / ' + facts.removed, 'removed recommendations identified on comparable updates']]) {
    const n = el('div', undefined, 'metric');
    n.append(el('strong', String(num)), document.createTextNode(label));
    stats.append(n);
  }
  byId('facts').append(stats, el('p', 'Specific questions appeared on ' + facts.questions +
    ' updates. Three missed removals shared one phrasing. Compare every revision against the original. No draft was automatically cleared.'));
  select(0);
  /*local-begin*/
  function wordingDiff(i) {
    const node=el('details'), cols=el('div', undefined, 'columns');
    const edits=item.readings[i].edits;
    node.append(el('summary', 'Compare every wording change'),
      el('p','Here the marks show text differences, including numbers the reader may have missed. They do not identify equipment.', 'fine'));
    for (const [j,label,ranges] of [[i-1,'Earlier wording',edits.prior],[i,'New wording',edits.current]]) {
      const col=el('div', undefined, 'card'), text=Array.from(privateTexts[j]), body=el('p', undefined, 'sourceText');
      let cursor=0;
      for (const [start,end] of ranges) {
        body.append(document.createTextNode(text.slice(cursor,start).join('')), el('mark',text.slice(start,end).join('')));
        cursor=end;
      }
      body.append(document.createTextNode(text.slice(cursor).join('')));
      col.append(el('strong',label),body);cols.append(col);
    }
    node.append(cols);
    return node;
  }
  const form = byId('inputs'), versions = byId('versions');
  let generation = 0;
  function invalidate() {
    generation++;
    byId('submit').disabled = false;
    byId('error').textContent = '';
    byId('work').hidden = true;
    byId('source').replaceChildren();
    byId('change').replaceChildren();
    byId('station').textContent = byId('ref').textContent = '';
    privateTexts = item = null;
    byId('remove').disabled = versions.children.length <= 2;
    byId('add').disabled = versions.children.length >= 6;
  }
  function add() {
    if (versions.children.length >= 6) return;
    const n = el('fieldset'), position = versions.children.length + 1;
    n.append(el('legend', 'Version ' + position));
    for (const [text,kind] of [['Published or updated (UTC)','datetime-local'],['Facility reference (optional)','text'],['Full notice','textarea']]) {
      const label = el('label',text);
      const input = el(kind === 'textarea' ? 'textarea' : 'input');
      if (kind !== 'textarea') input.type = kind;
      if (kind === 'datetime-local') input.step = '1';
      else input.maxLength = kind === 'text' ? 100 : 1600;
      input.required = kind !== 'text';
      input.spellcheck = false;
      label.append(input); n.append(label);
    }
    versions.append(n); invalidate();
    return n;
  }
  function reset() {versions.replaceChildren(); add(); add();}
  byId('toggle').onclick = () => {
    const open = byId('manual').hidden;
    generation++;
    byId('manual').hidden = !open; byId('intro').hidden = byId('evidence').hidden = open;
    byId('toggle').textContent = open ? 'Return to examples' : 'Check your own notices';
    byId('toggle').setAttribute('aria-expanded',String(open));
    if (open) {invalidate(); byId('entry').focus();}
    else {form.reset(); select(selected);}
  };
  byId('add').onclick = () => add().querySelector('input').focus();
  byId('remove').onclick = () => {if (versions.children.length > 2) versions.lastElementChild.remove(); invalidate();};
  form.addEventListener('input',invalidate);
  form.addEventListener('reset',reset);
  reset(); select(0);
  form.addEventListener('submit',async e => {
    e.preventDefault(); invalidate();
    const current = generation;
    const values = Object.fromEntries(new FormData(form));
    const series = Array.from(versions.children).map(n=>{
      const [date,facility] = n.querySelectorAll('input');
      const text = n.querySelector('textarea').value;
      return {modified: Math.floor(Date.parse(date.value+'Z')/1000),
        facility: facility.value.trim() ? 'given:'+facility.value.trim() : 'unspecified', text};
    });
    if (series.some((v,i)=>!Number.isFinite(v.modified) || (i && v.modified<=series[i-1].modified))) {
      byId('error').textContent = 'Use distinct times in chronological order, oldest first.';return;
    }
    byId('submit').disabled = true;
    byId('error').textContent = 'Comparing with the local reader…';
    try {
      const response = await fetch('/api/changes', {method:'POST', headers:{'Content-Type':'application/json','X-Desk':'1'},
        body: JSON.stringify({...values,versions:series})});
      if(!response.ok) throw Error();
      const readings = await response.json();
      if (generation !== current || byId('manual').hidden) return;
      byId('error').textContent='';
      privateTexts=series.map(v=>v.text);item={...values,readings};index=readings.length-1;
      paint(); byId('station').focus();
    } catch {
      if (generation === current) byId('error').textContent = 'No comparison available. Check every field and verify the originals manually.';
    } finally {if(generation === current) byId('submit').disabled=false;}
  });
  /*local-end*/
}
