// Run with node tools/check_lab.cjs. All checks use local inputs only.
"use strict";
const assert = require("node:assert/strict");
const {existsSync, readFileSync} = require("node:fs");
const path = require("node:path");
require("../web/inspect.js");
const {inspect} = globalThis.DetourAudit;

const now = 1000;
function notice(lift, text = "", changes = {}) {
  return {
    id: "alert-" + lift, lift: String(lift), modified: now - 60, start: now - 60,
    end: now + 60, closed: null, header: "Test Station Elevator " + lift, text, ...changes
  };
}

function check(rows, status) {
  const original = structuredClone(rows);
  const result = inspect(rows, now);
  assert.deepEqual(rows, original);
  assert.equal(result.status, status);
  assert.equal(result.at, now);
  assert.equal(result.revision, null);
  for (const row of result.notices) {
    assert(row.modified <= now && (row.closed == null || row.closed <= now));
  }
  for (const ref of [...result.links, ...result.possible, ...result.conflicts]) {
    const source = result.notices.find(row => row.id === ref.source && row.lift === ref.from);
    assert.equal(source.text.slice(ref.offset, ref.offset + ref.length), ref.to);
    if ("target" in ref) {
      assert(result.notices.some(row => row.id === ref.target && row.lift === ref.to));
    }
  }
  return result;
}

// Each occurrence keeps its own span. The graph should deduplicate arcs only.
const loop = check([
  notice(104, "Take Lift 101."),
  notice(103, "To board the Red Line: use elevator 101 or 104."),
  notice(102, "Take lift #103. Then use lift 103."),
  notice(101, "🚧 To exit the Red Line, take elevator 102.")
], "loop");
assert.deepEqual(loop.cycles, [["101", "102", "103"], ["101", "102", "103", "104"]]);
assert.deepEqual(loop.conflicts.map(edge => edge.use), ["exit", "access", "access", "board", "board", "access"]);
assert.equal(loop.conflicts[0].offset, loop.notices[0].text.indexOf("102"));
assert.deepEqual(check([notice(21, "Lift 20."), notice(20, "Lift 21.")], "loop").cycles, [["20", "21"]]);
assert.deepEqual(check([
  notice(101, "Take lift 102."), notice(102, "Use lift 103."), notice(103)
], "conflict").cycles, []);

const list = check([
  notice(200, "To transfer, use ELV. #201, 202 / #203 & 204, or 205.\nTO ENTER: take Elev. 206 and Lift 207."),
  notice(201), notice(205), notice(207)
], "conflict");
assert.deepEqual(list.conflicts.map(({to, use}) => [to, use]), [["201", "transfer"], ["205", "transfer"], ["207", "enter"]]);
assert.deepEqual(list.unverified, ["202", "203", "204", "206"]);
assert.deepEqual(check([
  notice(201, "Lift 201. 202 Main St. Lift 2020, elevator 202X and lift 202012."), notice(202)
], "limited").unverified, ["2020"]);

for (const text of [
  "Avoid lift 123, use lift 124 instead.",
  "Do not use elevator 123. Take lift 124.",
  "Don't use lift 123; instead take lift 124.",
  "Don’t take lift 123 but use lift 124.",
  "Instead of using lift 123, take elevator 124.",
  "Take elevator 124 instead of lift 123.",
  "Use lift 124, not the elevator 123.",
  "Use lift 124 rather than lift 123.",
  "Elevator 123 is unavailable. Use lift 124.",
  "Lift 123 and elevator 125 are currently unavailable. Take lift 124.",
  "Avoid lifts 123, 125 and 126, instead use elevator 124."
]) {
  const result = check([notice(120, text), notice(123), notice(124)], "conflict");
  assert.deepEqual(result.links.map(link => link.to), ["124"], text);
}

const source = notice(301, "Use Lift 302.");
const target = notice(302, "Use Lift 301.");
check([source, {...target, modified: now, start: now}], "loop");
assert.deepEqual(check([], "unknown").notices, []);
assert.deepEqual(check([{...source, modified: now + 1}], "unknown").notices, []);
const hidden = check([
  {...source, text: "Future advice.", modified: now + 1}, source, {...target, closed: now + 1}
], "loop");
assert.equal(hidden.notices[1].closed, null);
assert(!JSON.stringify(hidden).includes("Future advice"));

// Newer revisions always supersede older records, even outside the impact window.
for (const [changes, state, status] of [
  [{closed: now}, "withdrawn", "limited"],
  [{start: now + 1}, "scheduled", "limited"],
  [{end: now}, "elapsed", "unknown"],
  [{start: null}, "unknown", "unknown"],
  [{end: now - 90}, "unknown", "unknown"],
  [{impact_start: null}, "unknown", "unknown"],
  [{impact_start: now - 1, impact_end: now}, "elapsed", "unknown"]
]) {
  const latest = {...target, ...changes, modified: now, text: "Newer revision."};
  const result = check([latest, target, source], status);
  assert.deepEqual(result.notices.map(row => row.state), ["active", state]);
  assert.deepEqual(result.possible, []);
  assert.deepEqual(result.conflicts, []);
  assert.deepEqual(result.unverified, ["302"]);
}
const possible = check([source, {...target, end: null}], "unknown");
assert.deepEqual(possible.cycles, []);
assert.deepEqual(possible.conflicts, []);
assert.deepEqual(possible.possible.map(edge => [edge.source, edge.target]), [
  ["alert-301", "alert-302"], ["alert-302", "alert-301"]
]);
assert.deepEqual(check([source, {...target, id: source.id}], "limited").conflicts, []);
console.log("Synthetic browser-engine checks passed.");

// Compare directed lift pairs only. Archive discrepancies are observations,
// never test expectations, tuning targets or assertions about travel safety.
const file = name => path.join(__dirname, "..", "data", name + ".json");
const data = name => JSON.parse(readFileSync(file(name), "utf8").replace(/^\uFEFF/, ""));
const pairs = edges => [...new Set(edges.map(edge => edge.from + "->" + edge.to))].sort();
const recorded = edges => edges.map(edge => edge.join("->")).sort();
const predictions = new Map(data("results").details.map(item => [item.name, item]));
for (const name of ["holdout", "new_sample","confirmation"]) {
  if (name === "new_sample" && !existsSync(file(name))) continue;
  const differences = [];
  for (const item of data(name)) {
    const result = inspect(item.rows, item.at);
    const id = item.name ?? item.id;
    function compare(field, actual, expected) {
      if (JSON.stringify(actual) !== JSON.stringify(expected)) {
        differences.push({id, field, actual, expected});
      }
    }
    compare("review vs labels", pairs([...result.conflicts, ...result.possible]), recorded(item.expected));
    if (name === "holdout") {
      const saved = predictions.get(id);
      compare("confirmed vs Python", pairs(result.conflicts), recorded(saved.confirmed));
      compare("possible vs Python", pairs(result.possible), recorded(saved.possible));
    }
  }
  console.log(name + " disagreements", JSON.stringify(differences));
  assert.deepEqual(differences, [], 'Archived decisions changed. Inspect the disagreements before release.');
}
// Compare evidence (including suppressed self-reference candidates) in native
// string coordinates. Python indexes code points, JS indexes UTF-16 units.
let checked=0;
const groups=Object.entries(data('language-regression').sets).map(([name,study])=>[data(name),study]);
const agency=[...data('real-boston'),...data('real-recent')];
groups.push([agency,{cases:agency.length,details:data('refined-results').details}]);
const network=data('real-network');
groups.push([network,{cases:network.length,details:data('network-rerun').details}]);
const whole=data('real-whole');
groups.push([whole,{cases:whole.length,details:data('whole-first').details}]);
for (const [samples,study] of groups) {
  assert.equal(samples.length,study.cases);
  samples.forEach(({text,lift,id},i)=>{
    const saved=study.details[i];
    assert.equal(id,saved.id);
    const refs=[...globalThis.DetourAudit.references(text,lift)];
    const points=[...text];
    const expected=saved.references.map(ref=>({...ref,
       offset:points.slice(0,ref.offset).join('').length,
       length:points.slice(ref.offset,ref.offset+ref.length).join('').length}));
    const own=globalThis.DetourAudit.canonical(lift||'',lift||'');
    assert.deepEqual(refs.filter(r=>r.to!==own),expected.filter(r=>r.to!==own),id);
    checked++;
  });
}
console.log('Reader parity',checked);
assert.deepEqual([...globalThis.DetourAudit.references('Elevator 24, the lift at Gate C, is closed.')],[]);
assert.deepEqual([...globalThis.DetourAudit.references('1. Use the elevator\n2. Cross the lobby.')],[]);
assert.deepEqual([...globalThis.DetourAudit.references('Take the elevators. \r\n2. Ride lift 8 down.')].map(r=>r.to),['8']);
for(const id of ['G1','G-2','S02','A17','G','01-15']) assert(globalThis.DetourAudit.validId(id));
for(const id of ['g','G 1','Exit B1','Garage 2','2-4-7']) assert(!globalThis.DetourAudit.validId(id));
const mixed=check([notice('K','Use lift 3-07 instead.'),notice('3-07','Use Lift K.'),
 notice('307','Use the elevator (x2) and change trains.')],'loop');
assert.deepEqual(mixed.conflicts.map(x=>x.to).sort(),['3-07','K']);
assert.deepEqual(mixed.unverified,[]);
const letters=check([notice('G1','Go to elevator S02 at Exit B1.'),
 notice('S02','Use garage lifts (G1 or G2).'),notice('B1','Follow the ramp.')],'loop');
assert.deepEqual(letters.unverified,['G2']);
assert.equal(letters.conflicts.length,2);
assert.deepEqual([...globalThis.DetourAudit.references('Elevator (S1) is unavailable.')],[]);
const tagged=[notice('EL-101','Use EL 102X.'),notice('EL102X','Do not use EL-101.')];
const auto=inspect(tagged,now);
assert.equal(auto.status,'conflict');
assert.equal(auto.mentions.length,2);
assert.equal(auto.conflicts[0].to,'EL102X');
const change=new Map([[auto.mentions.find(m=>!m.accepted).key,true]]);
assert.equal(inspect(tagged,now,change).status,'loop');
assert.equal(inspect(tagged,now).status,'conflict');
