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
    def __init__(self):
        super().__init__()
        self.fields = []
        self.tag = None
        self.buffer = []

    def handle_starttag(self,tag,attrs):
        if tag in {"h1","h2","h3","h4","th"}:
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


def expected(station):
    return {entry["id"] for entry in station["assets"] if entry["type"]=="lift"}


def reconcile(stations, readings, method="grouped"):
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
            states = direct | indexed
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
                                indexed=next(iter(indexed)) if len(indexed)==1 else ("mixed" if indexed else None),
                                reason=reason,matched=key in linked,
                                scope="section" if key in linked else "whole guide"))
    return actions
