/* Exact draft references only. This module never infers a route or an equipment ID. */
'use strict';
const BoardReview = (() => {
  const valid = value => typeof value === 'string' && value.length <= 100 &&
    value.length > 0 && value === value.trim() && !/[\u0000-\u001f\u007f|\u202a-\u202e\u2066-\u2069]/u.test(value);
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
  return {parse, compare, count, byPosition};
})();
if (typeof module !== 'undefined') module.exports = BoardReview;
