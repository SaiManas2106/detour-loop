"""Read a Korean elevator detour *field*. Never infer current lift status."""
from collections import defaultdict
from dataclasses import dataclass
import re

import engine


UNIT = re.compile(r"(?<![0-9A-Za-z\-~～])(?P<unit>[0-9]{1,3})[ \t]*호기[ \t]*"
                  r"(?:를[ \t]*)?(?:이용|사용|탑승)(?:하세요|하십시오)?(?=$|[\s(,./])")
JOURNEY = re.compile(r"열차|하차|승차|회차|역무원|직원|도움|문의|안내 필요|계단|버스|택시")
EXCLUDE = re.compile(r"불가|중지|중단|금지|고장|없음|마세요|말고|직원용|화물|점검|공사|정지|전용|대신|[?？]")
WIDE = str.maketrans("０１２３４５６７８９", "0123456789")


def read_steps(text):
    """The input is one split-out route, never an alert, heading or status field."""
    value = text.translate(WIDE)
    hits = list(UNIT.finditer(value))
    mentions = [{"id": hit["unit"], "span": list(hit.span("unit"))} for hit in hits]
    review = bool(hits) and not (EXCLUDE.search(value) or JOURNEY.search(value))
    # A queue label can encompass lists or wheelchair devices. An edge
    # requires one complete, unqualified direction for a single lift.
    single = review and len(hits) == 1 and hits[0][0] == value.strip().rstrip(".")
    return dict(mentions=mentions, elevator_review=review,
                direct=hits[0]["unit"] if single else None)


@dataclass(frozen=True)
class Step:
    row: int
    line: str
    station: str
    name: str
    failed: str
    equipment: str
    journey: tuple
    steps: str

    @property
    def location(self):
        return self.line, self.station, self.name

    @property
    def leg(self):
        return self.location, self.journey


def dependencies(records):
    """Require an unambiguous source and target matching the exact ordered leg."""
    inventory = defaultdict(set)
    per_leg = defaultdict(list)
    for r in records:
        inventory[r.location, r.failed].add(r.equipment)
        per_leg[r.leg, r.failed].append(r)
    edges = {}
    rejected = []
    for r in records:
        to = read_steps(r.steps)["direct"]
        if to is None:
            continue
        candidates = per_leg[r.leg, to]
        target = candidates[0] if len(candidates) == 1 else None
        if (not target or "99" in (to, r.failed) or to == r.failed or not r.equipment
                or not all((*r.location, *r.journey))
                or not target.equipment or target.equipment == r.equipment
                or len(per_leg[r.leg, r.failed]) != 1
                or any(len(inventory[r.location, k]) != 1 for k in (r.failed, to))):
            rejected.append(r.row)
            continue
        edges[r.row] = target.row
    by_id = {r.row: r for r in records}
    if len(by_id) != len(records):
        raise ValueError("Duplicate record number")
    pairs = defaultdict(list)
    for src, dst in sorted(edges.items()):
        if src >= dst or edges.get(dst) != src:
            continue
        a, b = by_id[src], by_id[dst]
        if a.equipment > b.equipment:
            a, b = b, a
        if not engine.has_cycle([(a.equipment, b.equipment), (b.equipment, a.equipment)]):
            raise ValueError("Expected a dependency in both directions")
        pairs[a.equipment, b.equipment].append((a, b))
    return edges, rejected, dict(pairs)


def check_pair(left, right, unavailable):
    """A single scenario, with evidence of a conflict only when both sides fail."""
    if not left or not right or left == right or set(unavailable) - {left, right}:
        raise ValueError("Check equipment identities")
    directed = [(a, b) for a, b in ((left, right), (right, left)) if a in unavailable]
    return {"instructions": directed, "cycle": engine.has_cycle(directed),
            "hold": [a for a, b in directed if b in unavailable]}


def scenario(report):
    """Keep the editor example independent of the full text or live services."""
    pairs = []
    for pair in report["pairs"]:
        a, b = pair["equipment"]
        outcomes = [check_pair(a, b, down) for down in ([a], [a, b], [b])]
        pairs.append(dict(pair, outcomes=outcomes))
    rows = sum(report["scores"][part]["rows"] for part in ("development", "test"))
    return dict(pairs=pairs, rows=rows, stations=report["station_names"],
                unresolved=len(report["rejected"]), resolved=report["resolved"])
