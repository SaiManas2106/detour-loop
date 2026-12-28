// Offline editorial review of English lift references. Times are POSIX seconds.
(() => {
  "use strict";

  // The desk, portable replay and server compile the same published grammar.
  const sourceRules = globalThis.DetourRules || require('../data/language.json');
  const rx = Object.fromEntries(Object.entries(sourceRules).map(([k,v]) =>
    [k,new RegExp(v, k === 'mention' || k === 'heading' ? 'gi' : 'i')]));
  function canonical(raw, source='') {
    if (rx.segmented.test(raw)) return String(raw).replace(/\s/g,'');
    const name=String(raw).replace(/[\s-]/g,'').toUpperCase();
    if (/^\d.*[A-Z]$/.test(name)) return /^EL/i.test(source) ? 'EL'+name : (rx.localSuffix.test(name) ? name : '');
    return name;
  }

  function admissible(text,raw,start) {
    const left=text.slice(0,start), right=text.slice(start+raw.length);
    if (/^[a-z]$/.test(raw))
      return raw!=='a' && !!rx.routeLetter && left.endsWith('\n') && rx.routeLetter.test(right);
    if (rx.segmented.test(raw) && ((rx.pluralRange.test(left)&&!rx.listContinuation.test(right))||rx.timeOrRange.test(right))) return false;
    if (raw.startsWith('x')&&left.trimEnd().endsWith('(')&&right.trimStart().startsWith(')')&&
        rx.countLabel.test('('+raw+')')) return false;
    return true;
  }

  function* references(text, source='', literal=false) {
    let end=0;
    for (const match of text.matchAll(rx.mention)) {
      if (match.index < end) continue;
      if (match[3] && !rx.series.test(text.slice(0,match.index))) continue;
      const token=match[1]||match[2]||match[3];
      end=match.index+match[0].length;
      if (!admissible(text,token,end-token.length)) continue;
      const group=[[token,end-token.length]];
      let tail;
      while ((tail=text.slice(end).match(rx.next))) {
        if (rx.address.test(text.slice(end+tail[0].length))) break;
        if (!admissible(text,tail[1],end+tail[0].length-tail[1].length)) break;
        end+=tail[0].length;
        group.push([tail[1],end-tail[1].length]);
      }
      const left=text.slice(0,match.index);
      let suffix=text.slice(end).replace(rx.statusSeparator,' ');
      if (text.slice(match.index,end).includes('(')) suffix=suffix.replace(rx.closeCode,' ');
      const clause=left.split(rx.boundary).pop();
      let sentence=left.split(/[.!?;\n]/).pop()+text.slice(match.index,end)+suffix.split(/[.!?;\n]/)[0];
      if (!literal) {
        if (rx.withdrawnAdvice.test(suffix.split(rx.scope)[0])) continue;
        const focus=clause+text.slice(match.index,end)+suffix.split(rx.scope)[0];
        if (rx.pending.test(focus)) continue;
        if (!rx.onlyWhen.test(sentence)) sentence=focus;
      }
      if (!literal && ((!rx.intent.test(clause) && !rx.purpose.test(suffix)) ||
        (rx.passive.test(suffix) && !rx.imperative.test(clause)))) continue;
      if (!literal && rx.inventory && !clause.trim() && rx.inventory.test(suffix)) continue;
      const location=suffix.match(rx.location);
      const status=location?suffix.slice(location[0].length):suffix;
      const motion=rx.motion.test(clause)&&rx.direction.test(suffix);
      if (!literal && (rx.crew.test(clause) || rx.condition.test(sentence) ||
        rx.forbid.test(clause) || rx.landmark.test(clause) ||
        (!motion && (rx.blocked.test(suffix) || rx.blocked.test(status))) || rx.future.test(sentence) ||
        (rx.description.test(suffix) && !rx.imperative.test(clause)))) continue;
      let use='access';
      for (const part of left.matchAll(rx.heading)) use=part[1].toLowerCase();
      for (const [raw,offset] of group) {
        if (!literal && rx.localSuffix.test(raw) && !/^EL/i.test(source)
            && !rx.imperative.test(clause) && !rx.purpose.test(suffix)) continue;
        const to=canonical(raw,source);
        if (to) yield {to,use,offset,length:raw.length};
      }
    }
  }

  // A directory is a separate, optional source. Never feed it into the outage graph.
  function readStation(text) {
    const clean=text.replace(/\r\n?/g,'\n').replace(/^[ \n]+|[ \n]+$/g,'');
    const tabs=clean.includes('\t');
    const rows=clean ? clean.split(tabs?/\n/:/\n[ \t]*\n+/) : [];
    const evidence=[], unresolved=new Set();
    rows.forEach((line,i)=>{
      const fields=line.split(tabs?'\t':'\n').map(v=>v.trim());
      if (!tabs&&fields.length===2&&rx.guideLift.test(fields[0])&&rx.guideLocation.test(fields[1])) fields.splice(1,0,'-');
      if (fields.length!==3||!fields.every(Boolean)) {unresolved.add(i+1);return;}
      fields.slice(0,2).forEach((cell,j)=>{
        const match=cell.match(rx.guideLift);
        if (match) {
          for (const raw of match[1].split(rx.guideSplit)) {
            const code=raw.replace(/^([a-z]+)-/i,'$1').toUpperCase();
            evidence.push({row:i+1,column:j+1,code,location:fields[2]});
          }
        } else if (!rx.guideOther.test(cell)) unresolved.add(i+1);
      });
    });
    return {ids:[...new Set(evidence.map(e=>e.code))].sort(),evidence,unresolved:[...unresolved],rows:rows.length};
  }

  function stateOf(row, at) {
    if (row.closed != null) return "withdrawn";
    const start = "impact_start" in row ? row.impact_start : row.start;
    const end = "impact_end" in row ? row.impact_end : row.end;
    if (start == null || (end != null && end <= start)) return "unknown";
    if (at < start) return "scheduled";
    if (end == null) return "open";
    return at < end ? "active" : "elapsed";
  }

  function compare(a, b) {
    return a < b ? -1 : a > b ? 1 : 0;
  }

  function snapshot(rows, at) {
    // Choose the latest publication before testing its impact window. A newer
    // scheduled or elapsed revision must never reveal an older instruction.
    const latest = new Map();
    for (const row of rows) {
      const id = String(row.id);
      if (row.modified != null && row.modified <= at && row.modified > (latest.get(id) ?? -Infinity)) {
        latest.set(id, row.modified);
      }
    }
    const visible = [];
    for (const row of rows) {
      const id = String(row.id);
      if (!latest.has(id) || row.modified !== latest.get(id)) continue;
      const copy = {...row, lift: canonical(row.lift,row.lift)};
      if (copy.closed > at) copy.closed = null;
      copy.state = stateOf(copy, at);
      visible.push(copy);
    }
    return visible.sort((a, b) => a.modified - b.modified ||
      compare(String(a.id), String(b.id)) || compare(a.lift, b.lift));
  }

  // Enumerate simple directed cycles in a small set of editor-supplied notices.
  // Start only at the smallest ID in each cycle. Repeated quotes are one arc.
  function findCycles(conflicts) {
    const graph = new Map();
    for (const {from, to} of conflicts) {
      if (!graph.has(from)) graph.set(from, new Set());
      graph.get(from).add(to);
    }
    const cycles = [];
    for (const start of [...graph.keys()].sort()) {
      const path = new Set([start]);
      function visit(current) {
        for (const next of graph.get(current) ?? []) {
          if (next === start) {
            cycles.push([...path]);
          } else if (next > start && !path.has(next)) {
            path.add(next);
            visit(next);
            path.delete(next);
          }
        }
      }
      visit(start);
    }
    return cycles;
  }

  function inspect(rows, at, decisions=new Map()) {
    const notices = snapshot(rows, at);
    const active = notices.filter(row => row.state === "active");
    const open = notices.filter(row => row.state === "open");
    const candidates = [...active, ...open];
    const links = [], conflicts = [], possible = [], mentions = [];
    for (const row of candidates) {
      const headingOnly = !(row.text ?? "").trim();
      const wording = headingOnly ? (row.header ?? "") : row.text;
      const selected=new Set([...references(wording,row.lift)].map(r=>r.offset));
      for (const ref of references(wording,row.lift,true)) {
        if (ref.to === row.lift) continue;
        if (headingOnly) ref.field = "header";
        const link = {...ref, from: row.lift, source: row.id};
        const key=JSON.stringify([row.id,ref.offset,ref.to]);
        const accepted=selected.has(ref.offset) &&
          (!headingOnly || /\b(?:use|take|follow|via)\b[^.!?;]*$/i.test(wording.slice(0,ref.offset)));
        mentions.push({...link,key,accepted});
        if (!(decisions.get(key)??accepted)) continue;
        if (!accepted) link.manual=true;
        links.push(link);
        for (const other of candidates) {
          if (other.lift !== ref.to || String(other.id) === String(row.id)) continue;
          const confirmed = row.state === "active" && other.state === "active";
          (confirmed ? conflicts : possible).push({...link, target: other.id});
        }
      }
    }

    const cycles = findCycles(conflicts);
    const known = new Set(active.map(row => row.lift));
    const unverified = [...new Set(links.map(link => link.to).filter(id => !known.has(id)))].sort();
    const uncertain = notices.some(row => ["open", "unknown", "elapsed"].includes(row.state));
    let status = "limited";
    if (cycles.length) status = "loop";
    else if (conflicts.length) status = "conflict";
    else if (!active.length || uncertain) status = "unknown";
    return {at, status, notices, mentions, conflicts, possible, links, unverified, cycles, revision: null};
  }

  globalThis.DetourAudit = Object.freeze({inspect, references, canonical, readStation, validId: id=>!/^[a-z]$/.test(id)&&new RegExp('^'+sourceRules.id+'$','i').test(id)});
})();
