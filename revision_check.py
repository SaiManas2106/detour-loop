"""Review successive readings. Prior evidence can create a question, never a current fact."""
from hashlib import sha256
from functools import lru_cache
from difflib import SequenceMatcher
import re

ROLES = ("affected", "passenger")
LIMIT = 1600
MAX_INPUTS = 6


def _ids(values):
    if not isinstance(values, list) or not all(isinstance(s, str) and s.strip() for s in values):
        raise ValueError("Check equipment IDs")
    return set(values)


def timeline(frames):
    """Call with one ordered stream. Scope is (operator, station, alert, facility)."""
    last, seen, output = None, {role: {} for role in ROLES}, []
    for index, frame in enumerate(frames):
        scope, stamp = frame["scope"], frame["modified"]
        if (not isinstance(scope, tuple) or len(scope) != 4
                or not all(isinstance(value, str) and value.strip() for value in scope)
                or type(stamp) is not int or stamp < 0 or (last and stamp <= last["modified"])):
            raise ValueError("Expected distinct, chronological versions with complete identities")
        reset = last is not None and last["scope"] != scope
        if reset:
            seen = {role: {} for role in ROLES}
        current = {role: _ids(frame[role]) for role in ROLES}
        previous = {role: _ids(last[role]) if last and not reset else set() for role in ROLES}
        both = current["affected"] & current["passenger"]
        # Questions are kept separate from current assertions. The last supporting
        # version survives a run of empty readings, but never a change of identity.
        changes = {}
        for role in ROLES:
            ids = current[role]
            questions = {code: origin for code, origin in sorted(seen[role].items()) if code not in ids}
            changes[role] = dict(current=sorted(ids), added=sorted(ids - previous[role]),
                                 dropped=sorted(previous[role] - ids), check=questions)
            seen[role].update({code: index for code in ids})
        if reset:
            reason = "identity"
        elif both:
            reason = "conflict"
        elif any(v["check"] for v in changes.values()):
            reason = "question"
        elif not last:
            reason = "initial"
        elif any(v["added"] for v in changes.values()):
            reason = "added"
        elif not any(current.values()):
            reason = "unresolved"
        else:
            reason = "compare"
        output.append(dict(modified=stamp, reason=reason, reset=reset, conflicts=sorted(both), **changes))
        last = frame
    return output


@lru_cache(maxsize=1)
def _weights():
    import assistance_review
    return assistance_review.load()


def extract(text):
    """Use the unmodified reader. Retain source offsets for display, never for prediction."""
    import assistance_review
    data = assistance_review.predict(text, _weights())
    spans = []
    for role, records in (("affected", [(x["id"], x["span"]) for x in data["affected"]]),
                          ("passenger", [(n, data["evidence"][n]) for n in data["model"]])):
        for code, (a, b) in records:
            if not (0 <= a < b <= len(text)):
                raise ValueError("Invalid source position")
            spans.append(dict(role=role, code=code, start=a, end=b))
    return dict(passenger=sorted(set(data["model"])), affected=sorted({x["id"] for x in data["affected"]}),
                spans=spans, digest=sha256(text.encode("utf-8")).hexdigest())


def _field(text, maximum):
    if (not isinstance(text, str) or not text.strip() or len(text) > maximum or "\x00" in text
            or any(0xD800 <= ord(c) <= 0xDFFF for c in text)):
        raise ValueError("Expected bounded nonempty text")
    return text


def wording_changes(before, after):
    """Word, punctuation and whitespace offsets, independent of model decisions."""
    def pieces(text):
        found = list(re.finditer(r"\d+|[^\W\d_]+|\s+|.", text))
        return [m[0] for m in found], [m.start() for m in found] + [len(text)]

    left, a = pieces(before)
    right, b = pieces(after)
    prior, current = [], []
    for kind, i, j, k, end in SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if kind != "equal":
            if i < j:
                prior.append([a[i], a[j]])
            if k < end:
                current.append([b[k], b[end]])
    return dict(prior=prior, current=current)


def review(payload):
    """Stateless loopback request. Never read or write the desk, feed or search cache."""
    if not isinstance(payload, dict) or set(payload) != {"operator", "station", "alert", "versions"}:
        raise ValueError("Expected one series")
    key = tuple(_field(payload[k], 100).strip() for k in ("operator", "station", "alert"))
    versions = payload["versions"]
    if not isinstance(versions, list) or not 2 <= len(versions) <= MAX_INPUTS:
        raise ValueError("Expected two to six versions")
    frames = []
    for version in versions:
        if not isinstance(version, dict) or set(version) != {"modified", "facility", "text"}:
            raise ValueError("Unexpected revision fields")
        facility = _field(version["facility"], 106).strip()
        modified = version["modified"]
        if (type(modified) is not int or not 0 <= modified <= 253402300799
                or frames and modified <= frames[-1]["modified"]):
            raise ValueError("Check update time")
        frames.append(dict(scope=key + (facility,), modified=modified, text=_field(version["text"], LIMIT)))
    readings = {}
    for frame in frames:
        text = frame.pop("text")
        if text not in readings:
            readings[text] = extract(text)
        frame.update(readings[text])
    result = timeline(frames)
    for frame, row in zip(frames, result, strict=True):
        row.update(spans=frame["spans"], digest=frame["digest"])
    for i in range(1, len(versions)):
        result[i]["edits"] = wording_changes(versions[i-1]["text"], versions[i]["text"])
    return result
