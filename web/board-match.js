/* Exact draft references only. This module never infers a route or an equipment ID. */
'use strict';
const BoardReview = (() => {
  const valid = value => typeof value === 'string' && value.length <= 100 &&
    value.length > 0 && value === value.trim() && !/[\u0000-\u001f\u007f-\u009f|\u2028-\u202e\u2066-\u2069]/u.test(value);
  function check(row, size) {
    if (!Array.isArray(row) || row.length !== size || !row.every(valid) ||
        !/^[a-zA-Z0-9][a-zA-Z0-9._/-]{0,29}$/.test(row[3]) ||
        (size === 6 && !['listed', 'stopped', 'unknown'].includes(row[5]))) {
      throw new Error('Check the number of fields, printed lift ID and report status.');
    }
  }
  function parse(text, size, label) {
    const rows = [];
    if (!text.trim()) throw new Error('Enter rows for ' + label + '.');
    if (text.length > 100000) throw new Error('Use up to 100,000 characters for ' + label + '.');
    text.split(/\r?\n/).forEach((line, i) => {
      if (!line.trim()) return;
      const row = line.split('|').map(v => v.trim());
      try { check(row, size); }
      catch (err) { throw new Error(label + ', row ' + (i + 1) + '. ' + err.message); }
      rows.push(row);
    });
    if (rows.length > 1000) throw new Error('Use up to 1,000 rows for ' + label + '.');
    return rows;
  }
  const key = row => JSON.stringify(row.slice(0, 4));
  const assetKey = row => JSON.stringify([row[0], row[1], row[2], row[4]]);
  function index(rows) {
    const numbers = new Map(), assets = new Map();
    for (const row of rows) {
      check(row, 6);
      if (!numbers.has(key(row))) numbers.set(key(row), []);
      numbers.get(key(row)).push(row);
      if (row[4] !== '-') assets.set(assetKey(row), (assets.get(assetKey(row)) || 0) + 1);
    }
    return ref => {
      const hits = numbers.get(key(ref)) || [];
      let problem = '';
      if (!hits.length) problem = 'Missing row';
      else if (hits.length > 1) problem = 'Repeated number';
      else if (assets.get(assetKey(hits[0])) > 1) problem = 'Shared asset code';
      else if (hits[0][5] === 'unknown') problem = 'Unknown status';
      return {hits, problem, stopped:hits.some(row => row[5] === 'stopped')};
    };
  }
  function compare(references, first, second) {
    const a = index(first), b = index(second);
    return references.map(ref => {
      check(ref, 5);
      const left = a(ref), right = b(ref);
      let reason = left.problem || right.problem;
      if (!reason && left.hits[0][4] !== right.hits[0][4]) reason = 'Asset code changed';
      const kind = reason ? 'unresolved' : left.stopped !== right.stopped ? 'different'
        : left.stopped ? 'stopped' : 'listed';
      return {ref, left, right, reason, kind, hold:true};
    });
  }
  function count(rows) {
    const totals = {different:0, stopped:0, unresolved:0, listed:0};
    for (const row of rows) totals[row.kind]++;
    return totals;
  }
  // Diagnostic on the two recorded Emova reports only. This never updates the
  // matching result. A row number here means the position after removing non-lifts.
  function byPosition({first,second},jobs) {
    const source = new Map(second.map((row,i)=>[key(row),i]));
    const decisions = new Map(jobs.map(job=>[key(job.ref),job]));
    if (source.size!==first.length || first.length!==second.length || decisions.size!==first.length)
      throw new Error('Review the report structure before comparing positions.');
    const changes=[];
    let moved=0;
    for (const [i,row] of first.entries()) {
      const j=source.get(key(row)), job=decisions.get(key(row));
      if (j===undefined || !job || job.kind==='unresolved' || job.right.hits[0]!==second[j])
        throw new Error('Unresolved lift identity.');
      if (i!==j) moved++;
      if (row[5]!==second[i][5]) changes.push({i,j,job});
    }
    return {moved,changes,actual:count(jobs).different};
  }
  // Partition by position in the full draft list. Equal labels or equal lift
  // numbers can refer to separate instructions and must survive the handoff.
  function handoff(jobs) {
    const byStation = new Map(), routes = [], counts = count(jobs);
    for (const [i, job] of jobs.entries()) {
      if (!job.hold || !Object.hasOwn(counts, job.kind)) throw new Error('Review state is incomplete.');
      if (job.kind === 'listed') { routes.push(i); continue; }
      const site = job.ref.slice(0, 3), id = JSON.stringify(site);
      if (!byStation.has(id)) byStation.set(id, {site, items:[]});
      byStation.get(id).items.push(i);
    }
    const groups = [...byStation.values()].sort((a,b)=>b.items.length-a.items.length);
    // Display in printed-ID order without ever using collation for identity.
    const order = new Intl.Collator('en',{numeric:true});
    for (const group of groups)
      group.items.sort((a,b)=>order.compare(jobs[a].ref[3],jobs[b].ref[3]));
    return {groups, routes, flagged:jobs.length-routes.length, changed:counts.different,
      omitted:counts.stopped+counts.unresolved};
  }

  // Plain text, with every supplied draft exactly once. Print the source
  // registers once too, even if a repeated draft matches many duplicate rows.
  function brief(board, jobs, dataset, titles) {
    const {groups, routes, flagged, changed, omitted} = handoff(jobs);
    const lines = ['DETOUR LOOP   /   SHIFT HANDOFF', dataset,
      board.names ? 'Historical reports and fictional draft instructions. For editorial review only.' :
        'Private. Includes all supplied draft references and both reports.',
      ...(board.retrieved ? ['Second report downloaded '+board.retrieved+'. The time of any status change is unknown.'] : []),
      'Hold for human review. No route or publication is cleared.',
      'Verify which report applies, the complete route and access conditions with the operator.',
      '', flagged+' flagged references in '+groups.length+' station notes.',
      changed+' status differences. Reviewing only differences would omit '+omitted+' other flags.',
      routes.length+' further route checks. '+jobs.length+' references in total.',
      '', 'STATION NOTES   /   Check each printed lift ID separately'];
    const actions = {different:'Confirm which status applies', stopped:'Check for a verified alternative',
      unresolved:'Resolve identity or evidence', listed:'Verify route and access'};
    const label = site => {
      const pair = board.names?.[site[1]+'/'+site[2]];
      return (pair ? pair.join(' · ')+'   /   ' : '') + site.join(' | ');
    };
    function draft(i, route) {
      const j = jobs[i], fields = j.ref;
      const side = part => (part.problem || part.hits[0][5]) +
        (part.problem && part.stopped ? ' (includes a stop)' : '');
      const states = [side(j.left), side(j.right)];
      lines.push('#'+(i+1)+'   '+(route ? label(fields.slice(0,3))+'   /   ' : '')+
        'Lift '+fields[3]+'   |   '+fields[4], '    '+titles[0]+' '+states[0]+'   /   '+titles[1]+' '+states[1]+
        '   ·   '+actions[j.kind]+(j.reason==='Asset code changed' ? ' ('+j.reason+')' : ''));
    }
    for (const [n, group] of groups.entries()) {
      lines.push('', (n+1)+'. '+label(group.site));
      group.items.forEach(i=>draft(i,false));
    }
    lines.push('', 'OTHER ROUTE CHECKS   /   Both reports list the lift');
    routes.forEach(i=>draft(i,true));
    lines.push('', 'SOURCE ROWS   /   listed means the report did not mark a stop.',
      'Operator | Line | Station | Printed ID | Asset code | Status');
    for (const [i, rows] of [board.first,board.second].entries()) {
      lines.push('', titles[i]+(board.names ? '   /   SHA-256 '+[board.original,board.followup][i] : ''));
      for (const row of rows) lines.push(row.join(' | '));
    }
    return lines.join('\n')+'\n';
  }
  return {parse, compare, count, byPosition, handoff, brief};
})();
if (typeof module !== 'undefined') module.exports = BoardReview;
