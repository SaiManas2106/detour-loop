"""Learn from individual facilities and peer statuses in the same journey leg."""
from dataclasses import replace
import json
from pathlib import Path
import re

import group_reader as group
import mention_model as mm
from language import canonical
from outage_mentions import Mention

WEIGHTS = Path(__file__).resolve().parent / "data/layout-weights.json"
# Split alternatives inside a table cell. The status phrase bounds the
# printed asset name and keeps an address or entrance number out of it.
_UNIT = re.compile(r"\b(?:elevator|lift)\b", re.I)
_STATUS = re.compile(r"\b(?:good service|out[- ]of[- ]service|not working|in service|"
                     r"operational|unavailable|closed|working|open)\b", re.I)
_CODE = re.compile(r"(?<![\w-])([A-Z]{1,5}[ -]?\d{1,5}[A-Z]?|\d{1,5}[ -]?[A-Z]{1,5}|\d{1,5}|[A-Z])$")
_OR = re.compile(r"\s+(?:or\s+|/\s+(?=(?:lift|elevator|ramp|stairlift)\b))", re.I)
_HEADING = re.compile(r"^[A-Za-z][\w /'-]{1,46}:?$")


def cells(text):
    """Emit complete cells with status-bearing alternatives and their source ranges."""
    offset = 0
    before = []
    for line in text.splitlines(keepends=True):
        parts = re.split(r"[\t|]", line.rstrip("\r\n"))
        start = offset
        if len(parts) == 1:
            before.append(line.strip())
            before = before[-4:]
        else:
            for cell in parts:
                ranges = [(0, 0), *((m.start(), m.end()) for m in _OR.finditer(cell)), (len(cell), len(cell))]
                choices = []
                for (_, a), (b, _) in zip(ranges, ranges[1:]):
                    value = cell[a:b]
                    status = _STATUS.search(value)
                    if status:
                        choices.append((start + a, value[:status.start()].rstrip(), status[0]))
                if choices:
                    found = []
                    for i, (base, name, status) in enumerate(choices):
                        noun = _UNIT.search(name)
                        match = _CODE.search(name)
                        if not noun or not match or match.start() < noun.end():
                            continue
                        raw = match[1]
                        code = canonical(raw) or raw.upper()
                        peers = " ".join(v for j, (_, _, v) in enumerate(choices) if j != i)
                        left = " ".join(before)[-280:] + " | " + peers + " |"
                        found.append(Mention(((code, base + match.start(), base + match.end()),),
                                             left, status, "", "", "cell"))
                    if found:
                        yield start, start + len(cell), found
                start += len(cell) + 1
        offset += len(line)


def contextualize(text):
    ordinary = list(group.contextualize(text))
    cells_found = list(cells(text))
    for m in ordinary:
        start, end = m.codes[0][1], m.codes[-1][2]
        if any(a <= start < b for a, b, _ in cells_found):
            continue
        if (m.codes[0][0] == "S" and re.search(r"\b(?:lift|elevator)$", text[:start], re.I)
                and text[start:end] == "S"):
            continue  # plural noun at the end of an uppercase heading
        if not m.left:
            lines = text[:start].splitlines()
            # Attach short headings and list introductions above a bare item.
            context = [line.strip() for line in lines[-5:-1] if
                       (_HEADING.fullmatch(line.strip()) and len(line.strip()) >= 4) or line.rstrip().endswith(":")]
            if context:
                m = replace(m, left=" ".join(context)[-250:])
        yield m
    for _, _, entries in cells_found:
        yield from entries


def features(m):
    if m.style != "cell":
        return mm.features(m)
    # Learn which combinations of notice, neighboring state and target state
    # constitute an alternative. An isolated status is a different observation.
    notice, peers, _ = m.left.rsplit("|", 2)
    f = {"cell": 1.}
    intent = {k for k in ("ride", "choice", "request", "forbidden") if mm.RX[k].search(notice)}
    others = {m[0].lower().replace("-", " ") for m in _STATUS.finditer(peers)}
    own = m.right.lower().replace("-", " ")
    for a in intent | {"*"}:
        for b in others | {"*"}:
            f[f"cell:{a}:{b}:{own}"] = 1.
    return f


def predict(text, weights):
    scores, evidence = {}, {}
    for m in contextualize(text):
        p = round(mm.prob(sum(weights.get(k, 0) * v for k, v in features(m).items())), 8)
        for code, a, b in m.codes:
            if code not in scores or p > scores[code]:
                scores[code], evidence[code] = p, [a, b]
    return dict(model=sorted(k for k, p in scores.items() if p >= mm.THRESHOLD),
                scores=scores, evidence=evidence)


def load():
    saved = json.loads(WEIGHTS.read_bytes())
    if saved["threshold"] != mm.THRESHOLD:
        raise ValueError("Check layout reader version")
    return saved["weights"]
