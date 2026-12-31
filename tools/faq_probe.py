"""Frozen source sensitivity check. Default uses local records only. No account needed."""
import argparse
from collections import Counter
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
GUARD = "eae12c8941bcdb3d36dc3317bbb4c8069de84b729515cbacd053329636e34e74"
SOURCES = {
    "space": "https://321transit.com/faq",
    "eastbay": "https://eastbayparatransit.org/frequently-asked-questions/",
    "capitol": "https://www.capitolcorridor.org/faq/",
}
RESULT = ROOT / "data" / "faq-check.json"
TEXT = {
    "space": "958513b33b20a85bb40fc1d320dad32384162feb04a2dd2101fa9e28cbb494a7",
    "eastbay": "3603c102852623fc5c207e2b07c32afd49654b7c729f4e0d97cc0433f0a82a9d",
    "capitol": "fdc34c62dc28b48f97e3cf361c1072750ce389bb78a62d5b3a4428e989c25baf",
}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


class FAQ(HTMLParser):
    """Read only the three agencies' question/answer structures. Ignore navigation and rating controls."""
    def __init__(self, source):
        super().__init__()
        self.source = source
        self.open_tag = None
        self.question = ""
        self.items = []
        self.space_id = None
        self.suppressed = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if self.open_tag:
            if self.suppressed:
                if tag == self.suppressed:
                    self.ignored += 1
                return
            if (tag in {"svg", "script", "style", "noscript"} or values.get("aria-hidden") == "true"
                    or "not-prose" in values.get("class", "").split()):
                self.suppressed, self.ignored = tag, 1
                return
            if tag == self.open_tag:
                self.depth += 1
            if tag in {"p", "div", "li", "br", "tr", "td"}:
                self.parts.append(" ")
            return
        header = answer = False
        if self.source == "space":
            link = values.get("aria-controls", "")
            if tag == "button" and re.fullmatch(r"answer-\d+", link):
                self.space_id = link
                header = True
            answer = tag == "div" and self.space_id and values.get("id") == self.space_id
        if self.source == "eastbay":
            header = tag == "h2"
            answer = tag == "div" and values.get("data-widget_type") == "text-editor.default" and self.question
        if self.source == "capitol":
            header = "data-accordion-trigger" in values
            answer = "data-accordion-body" in values
        if header or answer:
            self.open_tag, self.depth, self.header, self.parts = tag, 1, header, []

    def handle_data(self, data):
        if self.open_tag and not self.suppressed:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if self.suppressed:
            if self.suppressed == tag:
                self.ignored -= 1
                if not self.ignored:
                    self.suppressed = None
            return
        if tag != self.open_tag:
            return
        self.depth -= 1
        if self.depth:
            return
        text = " ".join("".join(self.parts).split())
        if self.header:
            self.question = text
        else:
            if "?" in self.question and text:
                self.items.append((self.question, text))
            self.question = ""
            self.space_id = None
        self.open_tag = None


def extract(source, raw):
    parser = FAQ(source)
    parser.feed(raw.decode("utf-8-sig"))
    parser.close()
    require(not parser.open_tag and len(parser.items) >= 10, "Incomplete page for " + source)
    return parser.items


def load(directory=None):
    rows = {}
    for site, url in SOURCES.items():
        if directory is not None:
            raw = (directory / ("faq78-" + site + ".html")).read_bytes()
        else:
            req = urllib.request.Request(url, headers={"User-Agent": "DetourLoop/1.0 (public FAQ research)"})
            with urllib.request.urlopen(req, timeout=30) as r:
                require(r.geturl() == url and r.headers.get_content_type() == "text/html", "Unexpected FAQ response")
                raw = r.read(2400000)
            require(len(raw) < 2400000, "Page too large")
        rows[site] = extract(site, raw)
    return rows


def inspect(sources):
    # No application import or rule evaluation in the collection step.
    for site, pairs in sources.items():
        print(site, len(pairs), "complete pairs,", len({q for q, a in pairs}), "distinct questions,",
              max(len(a) for q, a in pairs), "maximum answer length,", digest(json.dumps(pairs)))
        for i, (q, a) in enumerate(pairs[:10], 1):
            print(i, digest(q)[:8], len(a))


def check_engine():
    require(digest((ROOT/"evidence_check.py").read_text(encoding="utf-8")) == GUARD, "Frozen check changed")


def score(sources):
    check_engine()
    require({k: digest(json.dumps(v)) for k, v in sources.items()} == TEXT,
            "Source text changed. The original evaluation stays fixed.")
    from evidence_check import assess
    from tools import shift_audit
    normalize = shift_audit.normalized
    known = {normalize(q["query"]) for q in shift_audit.previous() + list(shift_audit.capture.prepare()["questions"].values())}
    rows = []
    for site, pairs in sources.items():
        visited = set()
        # The primary panel wraps at 10. The optional remainder stays separate.
        for panel, start, subset in (("primary", 1, pairs[:10]), ("additional", 11, pairs[10:])):
            for i, (q, a) in enumerate(subset):
                normalized = normalize(q)
                row = dict(site=site, panel=panel, index=start+i, question=digest(q), answer=digest(a),
                           familiar=normalized in known, repeat=normalized in visited)
                visited.add(normalized)
                if len(subset) >= 2:
                    j = (i+1) % len(subset)
                    own = assess(q, {"answer": a}, ["answer"])
                    neighbor = assess(q, {"answer": subset[j][1]}, ["answer"])
                    row.update(replacement=start+j, needs=list(own.cues),
                               original=list(own.missing), adjacent=list(neighbor.missing))
                rows.append(row)
    return dict(guard=GUARD, sources=SOURCES, rows=rows)


def summarize(record):
    check_engine()
    require(record["guard"] == GUARD and record["sources"] == SOURCES, "Scope changed")
    for site, count in zip(SOURCES, (279, 11, 25)):
        items = [r for r in record["rows"] if r["site"] == site]
        require([r["index"] for r in items] == list(range(1, count+1)), "Source coverage changed")
        for r in items:
            i = r["index"]
            require(r["panel"] == ("primary" if i <= 10 else "additional"), "Changed group")
            if count == 11 and i == 11:
                require("replacement" not in r, "Singleton must stay unpaired")
                continue
            expected = 1 if i == 10 else 11 if i == count else i+1
            require(r["replacement"] == expected and set(r["original"] + r["adjacent"]) <= set(r["needs"]),
                    "Wrong adjacency or warning")
    for group in ("primary", "additional"):
        rows = [r for r in record["rows"] if r["panel"] == group]
        print(group, len(rows), "pairs. Previous questions", sum(r["familiar"] for r in rows),
              "Repeated within source", sum(r["repeat"] for r in rows))
        for site in [*SOURCES, "all"]:
            subset = [r for r in rows if site in ("all", r["site"]) and "replacement" in r]
            if group == "primary":
                require(len(subset) == (30 if site == "all" else 10), "Wrong primary count")
            transitions = Counter((bool(r["original"]), bool(r["adjacent"])) for r in subset)
            print(site, len(subset), "recognized", sum(bool(r["needs"]) for r in subset),
                  "warnings own/adjacent", sum(bool(r["original"]) for r in subset),
                  sum(bool(r["adjacent"]) for r in subset), "new", transitions[False, True],
                  "cleared", transitions[True, False], "both", transitions[True, True])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path, help="Local snapshots only")
    source.add_argument("--online", action="store_true", help="Compare the three public FAQ pages without saving any text")
    cli.add_argument("--inspect", action="store_true", help="Extraction checks alone")
    cli.add_argument("--record", action="store_true", help="Create the first result from pinned local captures only")
    args = cli.parse_args()
    if args.inspect or args.record:
        require(args.local is not None, "Use a local source directory")
    if args.local or args.online:
        sources = load(args.local)
        if args.inspect:
            inspect(sources)
            sys.exit(0)
        record = score(sources)
        if args.record:
            with RESULT.open("x", encoding="utf-8", newline="\n") as f:
                header = {k: v for k, v in record.items() if k != "rows"}
                f.write(json.dumps(header)[:-1] + ', "rows":[\n')
                f.write(",\n".join(json.dumps(r, separators=(",", ":")) for r in record["rows"]))
                f.write("\n]}\n")
        require(record == json.loads(RESULT.read_bytes()), "FAQ text or results changed. Keep the original result.")
        print("Matched the extracted questions, answers and warnings.")
    summarize(json.loads(RESULT.read_bytes()))
