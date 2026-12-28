"""Offline reconciliation of captured station guides with two status readings."""
from collections import defaultdict
from html.parser import HTMLParser
import re

# The source is in Czech. Only use IDs printed in equipment sections.
PREFIX = re.compile(r"\bOsV\s*(?:č\.?\s*)?(\d{3,4})\b",re.I)
ASSET = r"\d{3,4}\b"
MARKER = r"(?:\bOsV\b\s*(?:č\.?)?|\bvýtah\w*\s+č\.)\s*"
GROUP = re.compile(MARKER+r"("+ASSET+r"(?:\s*(?:\ba\b|,|/)\s*(?:OsV\s*|č\.\s*)?"+ASSET+r")*)",re.I)
NUMBER = re.compile(r"\b\d{3,4}\b")


class Sections(HTMLParser):
    """No image interpretation or network access. Retain the heading order."""
    def __init__(self, tags=("h1","h2","h3","h4","th")):
        super().__init__()
        self.tags = tags
        self.fields = []
        self.tag = None
        self.buffer = []

    def handle_starttag(self,tag,attrs):
        if tag in self.tags:
            self.tag = tag
            self.buffer = []
        elif tag == "br" and self.tag:
            self.buffer.append(" ")

    def handle_data(self,data):
        if self.tag:
            self.buffer.append(data)

    def handle_endtag(self,tag):
        if tag == self.tag:
            self.fields.append((tag," ".join("".join(self.buffer).split())))
            self.tag = None


def read_guide(html):
    parser = Sections()
    parser.feed(html)
    parser.close()
    if not any(t=="h1" and line for t,line in parser.fields):
        raise ValueError("No station heading in capture")
    literal, grouped = set(),set()
    evidence = []
    for tag,line in parser.fields:
        if tag == "h1":
            continue
        literal.update(PREFIX.findall(line))
        ids = sorted({code for m in GROUP.finditer(line) for code in NUMBER.findall(m[1])})
        if ids:
            grouped.update(ids)
            evidence.append(dict(section=tag,ids=ids))
    shape = ",".join(x["section"]+str(len(x["ids"])) for x in evidence) or "no-match"
    return dict(literal=sorted(literal),grouped=sorted(grouped),sections=evidence,shape=shape)


# Expanded reader. A short equipment name needs the lift noun in the same phrase.
# Preserve the original parser above so its first results can be regenerated.
LABEL = r"(?:číslo|(?:ev\.\s*)?č\.)"
EQUIPMENT = r"(?:\bOsV\b\s*(?:"+LABEL+r")?|\bvýtah\w*\s+(?:"+LABEL+r"|\(?(?-i:NVD|V)\b))"
LIST = re.compile(EQUIPMENT+r"\s*(\d{3,4}\b(?!-\d)(?:\s*(?:\ba\b|,|/)\s*(?:(?:OsV|"+
                  LABEL+r")\s*)?\d{3,4}\b(?!-\d))*)", re.I)


def references(html):
    """Keep guide evidence even if it is absent from the status inventory."""
    parser = Sections(("h1","h2","h3","h4","th","p","td"))
    parser.feed(html)
    parser.close()
    if not any(t=="h1" and line for t,line in parser.fields):
        raise ValueError("No station heading in capture")
    return section_references(parser.fields)


def section_references(fields):
    sections = []
    for pos,(tag,line) in enumerate(fields):
        if tag=="h1":
            continue
        ids = sorted({key for m in LIST.finditer(line) for key in NUMBER.findall(m[1])})
        if ids:
            sections.append(dict(section=tag,position=pos,ids=ids))
    return dict(grouped=sorted({i for r in sections for i in r["ids"]}),sections=sections)


def expected(station):
    return {entry["id"] for entry in station["assets"] if entry["type"]=="lift"}


def reconcile(stations, readings, method="grouped", *, compare=True):
    """Never infer event order from retrieval order. Unknowns stay in the queue."""
    actions = []
    for station in stations:
        by_id = defaultdict(list)
        for row in station["assets"]:
            if row["type"]=="lift":
                by_id[row["id"]].append(row)
        guide = readings.get(station["slug"],{})
        linked = set(guide.get(method,[]))
        for key in sorted(set(by_id) | linked):
            rows = by_id[key]
            direct = {r.get("direct") for r in rows}
            indexed = {r.get("indexed") for r in rows}
            states = direct | indexed if compare else direct
            if states == {"listed"}:
                continue
            if not rows:
                reason = "unlisted"
            elif not states <= {"out","listed"}:
                reason = "incomplete"
            elif states == {"out"}:
                reason = "unavailable"
            else:
                reason = "disagree"
            actions.append(dict(station=station["name"],slug=station["slug"],id=key,
                                direct=next(iter(direct)) if len(direct)==1 else ("mixed" if direct else None),
                                indexed=(next(iter(indexed)) if len(indexed)==1 else ("mixed" if indexed else None)) if compare else None,
                                reason=reason,matched=key in linked,
                                scope="section" if key in linked else "whole guide"))
    return actions


def overview(stations, readings):
    """Build the same review queue for the local server and the portable replay."""
    paths = {s["slug"]:s["path"] for s in stations}
    def view(compare):
        rows = reconcile(stations, readings, compare=compare)
        flags = [r for r in rows if r["reason"]!="unlisted"]
        for r in flags:
            r["path"] = paths[r["slug"]]
        gaps = []
        for s in stations:
            slug = s["slug"]
            ids = [r["id"] for r in rows if r["slug"]==slug and r["reason"]=="unlisted"]
            if ids:
                gaps.append(dict(station=s["name"], path=s["path"], ids=ids,
                                 inventory=sorted(expected(s))))
        return dict(flags=flags, gaps=gaps, pages=len({r["slug"] for r in rows}))
    return dict(guides=len(stations), lifts=sum(len(expected(s)) for s in stations),
                single=view(False), comparison=view(True))
