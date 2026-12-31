/* From the repository root, run node tools/recount.cjs. No packages or credentials. */
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const assert = require("node:assert/strict");
const Recount = require("../web/recount.js");

const root = path.resolve(__dirname,"..");
const output = path.join(root,"artifacts","Verify-detour.html");
const revision = "b78e9b4edc0240f919e0ca679a05e3de4e5a44ea";
const read = file => fs.readFileSync(path.join(root,file),"utf8").replace(/\r\n/g,"\n");
const sha = text => crypto.createHash("sha256").update(text).digest("hex");
const safe = v => JSON.stringify(v).replace(/</g,"\\u003c");

function inputs() {
  const files = {};
  function source(file) {
    const text=read(file);
    files[file]=sha(text);
    return text;
  }
  const data = key => JSON.parse(source("data/"+key+".json"));
  const readings = data("reach").readings;
  const panel=[];
  const digests=new Set();
  for (const batch of [...new Set(Object.keys(readings).map(k=>k.split("/")[0]))].sort()) {
    assert.match(batch,/^[a-z]+$/);
    const lines=source("docs/"+batch+"-sources.md").split("\n");
    const doc=data("assistance-"+batch+"-results");
    const original=(doc.scores || doc).current;
    const cases=data("assistance-"+batch);
    assert.equal(cases.length,original.length);
    for (const [i,row] of cases.entries()) {
      if (["prior","related"].includes(row.section) ||
          row.review.some(s=>s!=="outside direct operator outages")) continue;
      const key=batch+"/"+row.id;
      const at=lines.findIndex(line=>line.startsWith("| "+row.id+" |"));
      const lang=lines[at]?.split("|")[3].trim();
      assert.match(lang,/^[a-z]{2}$/,key);
      if (row.lang) assert.equal(row.lang,lang);
      assert(!digests.has(row.sha256),key);
      digests.add(row.sha256);
      const old=original[i];
      assert.equal(old.id,row.id);
      panel.push({key,lang,line:at+1,agency:row.agency,
        reference:[row.expected.sort(),row.affected.sort(),row.condition],
        first:[Object.keys(old.recommendations).sort(),[...new Set(old.affected.map(r=>r.id))].sort(),
          Boolean(old.conditions.length && old.held)],reading:readings[key]});
    }
  }
  assert.deepEqual(panel.map(r=>r.key).sort(),Object.keys(readings).sort());

  const dev=data("wide-dev"), test=data("wide-test"), impact=data("impact");
  const years=["attention-2021","revision-census","clock/2023","clock/2024","clock/2025","clock/2026"]
    .map((file,i)=>{
      const {rows,excluded,total}=data(file);
      assert.equal(Object.keys(rows).length+Object.keys(excluded).length,total);
      return {file,year:2021+i,rows,excluded:Object.keys(excluded).length};
    });
  const result={revision,advisories:data("advisories"),trace:data("sprite-trace"),years,
    lines:data("bulletins"),labels:data("retrieval").stations,changes:impact.changes,ambiguous:impact.ambiguous,
    docs:dev.docs.concat(test.docs),questions:test.questions.concat(data("hold9")),
    hits:{...data("wide-test-hits").hits,...data("hold9-hits").hits},panel,workload:data("workload")};
  const fingerprint=sha(JSON.stringify(Object.entries(files).sort(([a],[b])=>a<b?-1:1)));
  assert.equal(fingerprint,"b3bc129bf856a9ae9d87e7f9ed59deb44012a20f824ca15469e6b01e9241465e",
    "Source files differ from "+revision+" / "+fingerprint);
  return {...result,files};
}

function page(records) {
  const raw=safe(records);
  const icon=Buffer.from(read("web/mark.svg")).toString("base64");
  const parts={ICON:icon,STYLE:read("web/recount.css"),DATA:raw,HASH:sha(raw),
    MATH:read("web/recount.js"),VIEW:read("web/recount_view.js")};
  return read("web/recount.html").replace(/@@([A-Z]+)@@/g,(_,name)=>{
    assert(Object.hasOwn(parts,name),name);
    return parts[name];
  });
}

function main(args) {
  assert(args.length===0 || (args.length===1 && ["--build","--check","--json"].includes(args[0])),
    "Usage: node tools/recount.cjs [--json | --build | --check]");
  const records=inputs();
  const {summary}=Recount.run(records);
  if (args[0]==="--json") return console.log(JSON.stringify(summary,null,2));
  console.log(Object.keys(records.files).length+" public files checked at "+revision);
  for (const [key,value] of Object.entries(summary)) console.log(key,JSON.stringify(value));
  console.log("Historical and constructed tests. Unseen precision and staff time savings remain unverified.");
  if (args[0]==="--build") {
    fs.mkdirSync(path.dirname(output),{recursive:true});
    fs.writeFileSync(output,page(records));
    console.log("Built artifacts/Verify-detour.html");
  }
  if (args[0]==="--check") {
    const html=page(records);
    assert(fs.readFileSync(output,"utf8")===html,"Rebuild the verifier with --build");
    console.log("Exact page match",sha(html));
  }
}
if (require.main===module) main(process.argv.slice(2));
module.exports={inputs,page,output,sha};
