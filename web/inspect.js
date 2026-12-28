// Offline editorial review of English lift references. Times are POSIX seconds.
(() => {
  "use strict";

  const heading = /\bto\s+(exit|board|enter|transfer)(?:\s+(?:the\s+)?[\w-]+(?:\s+[\w-]+){0,3}\s+line)?\s*[:,]/gi;
  const lift = String.raw`\b(?:elevator|lift|elv|elev)s?\.?\s*`;
  const number = String.raw`(?:#\s*)?\d{2,5}\b`;
  const separator = String.raw`\s*(?:,|/|&|\band\b|\bor\b)\s*(?:(?:and|or)\s+)?`;
  const mentions = new RegExp(lift + number + "(?:" + separator + "(?:" + lift + ")?" + number + ")*", "gi");

  // A fresh imperative can change the instruction in the middle of a sentence.
  const boundary = /[.!?;]|(?:,|[–—]|\band\b|\bbut\b)\s*(?=(?:instead\s+)?(?:use|take|board|exit|enter|go)\b)/i;
  const prohibition = /\b(?:do\s+not|don['’]t|cannot|can['’]t|must\s+not|avoid|never|unable\s+to|instead\s+of|rather\s+than|except)\b/i;
  const exclusion = /\bnot\s+(?:(?:use|take|using|taking)\s+)?(?:the\s+)?$/i;
  const unavailable = /^\s*(?:(?:is|are|remains?|will\s+be|was|were|also|currently|temporarily|both|still)\s+)*(?:unavailable|out\s+of\s+service|closed|down|not\s+(?:working|available)|out\s+of\s+order)\b/i;

  function* references(text) {
    let use = "access";
    const headings = text.matchAll(heading);
    let next = headings.next();
    for (const match of text.matchAll(mentions)) {
      while (!next.done && next.value.index < match.index) {
        use = next.value[1].toLowerCase();
        next = headings.next();
      }
      const clause = text.slice(0, match.index).split(boundary).pop();
      if (prohibition.test(clause) || exclusion.test(clause) ||
          unavailable.test(text.slice(match.index + match[0].length))) continue;

      // String.slice and JS match indexes both count UTF-16 code units.
      for (const item of match[0].matchAll(/\d{2,5}/g)) {
        yield {to: item[0], use, offset: match.index + item.index, length: item[0].length};
      }
    }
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
      const copy = {...row, lift: String(row.lift)};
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

  function inspect(rows, at) {
    const notices = snapshot(rows, at);
    const active = notices.filter(row => row.state === "active");
    const open = notices.filter(row => row.state === "open");
    const candidates = [...active, ...open];
    const links = [], conflicts = [], possible = [];
    for (const row of candidates) {
      const headingOnly = !(row.text ?? "").trim();
      const wording = headingOnly ? (row.header ?? "") : row.text;
      for (const ref of references(wording)) {
        if (headingOnly) {
          if (!/\b(?:use|take|follow|via)\b[^.!?;]*$/i.test(wording.slice(0, ref.offset))) continue;
          ref.field = "header";
        }
        if (ref.to === row.lift) continue;
        const link = {...ref, from: row.lift, source: row.id};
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
    return {at, status, notices, conflicts, possible, links, unverified, cycles, revision: null};
  }

  globalThis.DetourAudit = Object.freeze({inspect});
})();
