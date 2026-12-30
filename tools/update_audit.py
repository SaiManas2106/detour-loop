"""Recount revised MBTA passages, separate from the new-operator target."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import identity_audit as audit, update_wording as selection

nv = audit.validation
lamp = selection.lamp
LABELS = lamp.g.DATA / "relations" / "update-labels.json"
RESULTS = LABELS.with_name("update-readings.json")
LOCK = "9514375b42ecc475159f5d4a8e1cfae1d692d8d49980f5d09e3bc83683bcc786"
RESULT_LOCK = "a512e3218bab6ab572366e43b42f2d6c5b49d550426a84179f818f53cacc36f5"
STATES = set(audit.DRAFTS) | {"direction_hold", "over_limit"}


def checked(path, expected):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Check committed evidence in {path.name}")
    return json.loads(data)


def inputs(labels, folder):
    records = json.loads((folder / selection.FILE).read_bytes())
    texts = []
    for row, (alert, modified, _, heading, body) in zip(labels, records, strict=True):
        text = heading + "\n" + body
        if ((alert, modified) != (row["id"], row["modified"]) or lamp.digest(text) != row["digest"]
                or nv.field.p.template(text) != row["pattern"]
                or any(n not in text for n in row["expected"] + row["affected"])):
            raise ValueError("Check original alert, revision or label")
        texts.append(text)
    return texts


def check_history(labels, folder):
    """Verify overlap flags against the same 1,609 passages available at the lock."""
    previous = nv.field.study.archive(folder)
    # Keep the archive as of the lock even if new operator packets are added later.
    for name in ("relations-field-20261230.json", "frozen-sources-20261230.json", "lamp-wording.json",
                 "cabins-20261230.json", "street-20261230.json", "scope-20261230.json", "valencia-20261230.json"):
        for record in json.loads((folder / name).read_bytes()):
            text = record["text"]
            previous[lamp.digest(text)] = text
    whole = (folder / "genoawhole-20261230.txt").read_text(encoding="utf-8")
    previous[lamp.digest(whole)] = whole
    if len(previous) != 1609 or lamp.digest(whole) != nv.scope.FULL:
        raise ValueError("Check prior source archive")
    patterns = {nv.field.p.template(t) for t in previous.values()}
    stripped = {nv.field.w.plain(t) for t in previous.values()}
    earlier = json.loads(nv.panel.lamp.LABELS.read_bytes())
    alerts = {ref["id"] for ref in earlier}
    for ref, text in zip(labels, inputs(labels, folder), strict=True):
        body = nv.field.w.plain(text.split("\n", 1)[1])
        flags = []
        if ref["id"] in alerts:
            flags.append("repeat-alert")
        if nv.field.w.plain(text) in stripped:
            flags.append("same-text")
        if body in stripped:
            flags.append("same-body")
        if ref["pattern"] in patterns:
            flags.append("old-pattern")
        if any(body in t for t in stripped):
            flags.append("body-in-prior")
        if flags != ref["flags"]:
            raise ValueError("Check exposure flags")


def read(text, fn, weights):
    output = fn(text, weights)
    parts = nv.field.w.extract(text, output)
    return dict(passenger=parts["passenger"], affected=parts["affected"],
                conflicts=sorted({x["id"] for x in output["conflicts"]}))


def compare(text, code):
    if len(text) > 1600:
        return "over_limit"
    state, direction = audit.draft_result(text, code)
    return "direction_hold" if direction else state


def replay(labels, folder):
    weights = nv.field.p.reader.load()
    result = []
    for ref, text in zip(labels, inputs(labels, folder), strict=True):
        ids = sorted(set(ref["expected"] + ref["affected"]))
        versions = {key: read(text, fn, weights) for key, fn in nv.panel.operators.VERSIONS.items()}
        result.append(dict(digest=ref["digest"], length=len(text), **versions,
                           drafts={code: compare(text, code) for code in ids}))
    return result


def validate(labels, readings):
    seen = set()
    rows = list(zip(labels, readings, strict=True))
    for ref, out in rows:
        digest = out["digest"]
        if digest in seen or digest != ref["digest"]:
            raise ValueError("Reordered, duplicate or unmatched revision")
        seen.add(digest)
        if type(out["length"]) is not int or out["length"] <= 0:
            raise ValueError("Invalid source length")
        for version in ("before", "current"):
            data = out[version]
            for key in ("passenger", "affected", "conflicts"):
                ids = data[key]
                if ids != sorted(set(ids)) or not all(isinstance(s, str) and s for s in ids):
                    raise ValueError("Expected distinct string IDs")
            if not set(data["conflicts"]) <= set(data["passenger"]) & set(data["affected"]):
                raise ValueError("Conflict without both roles")
        if out["drafts"].keys() != set(ref["expected"] + ref["affected"]):
            raise ValueError("Keep one comparison per distinct reference ID")
        for code, state in out["drafts"].items():
            if state not in STATES or (state == "over_limit") != (out["length"] > 1600):
                raise ValueError("Check draft coverage")
            if state == "blocked" and code not in out["current"]["affected"]:
                raise ValueError("Warning without the affected ID")
    return rows


def first(rows, *keys):
    seen = {key: set() for key in keys}
    chosen = []
    for ref, out in rows:
        if any(ref[key] in seen[key] for key in keys):
            continue
        for key in keys:
            seen[key].add(ref[key])
        chosen.append((ref, out))
    return chosen


def subsets(rows):
    return {"all revisions": rows,
            "first per alert": first(rows, "id"),
            "first per pattern": first(rows, "pattern"),
            "strict": first([pair for pair in rows if not pair[0]["flags"]], "id", "pattern")}


def roles(rows):
    return nv.field.study.statistics([
        [[ref["expected"], ref["affected"]]] +
        [[out[name]["passenger"], out[name]["affected"]] for name in ("before", "current")]
        for ref, out in rows])


def diagnostic(rows):
    counts = {name: Counter() for name in ("closed only", "both", "passenger only")}
    misses = Counter()
    for ref, out in rows:
        for code, state in out["drafts"].items():
            kind = ("passenger only" if code not in ref["affected"] else
                    "both" if code in ref["expected"] else "closed only")
            counts[kind][state] += 1
        misses[ref["id"]] += len(set(ref["affected"]) - set(out["current"]["affected"]))
    return counts, +misses


def continuity(rows, key):
    """Changes between consecutive retained revisions, not a count of all source edits."""
    if key not in ("expected", "affected"):
        raise ValueError("Check reference role")
    role = "passenger" if key == "expected" else key
    last, counts, lost = {}, Counter(), []
    for ref, out in rows:
        alert = ref["id"]
        if alert in last:
            old, before = last[alert]
            if ref["modified"] <= old["modified"]:
                raise ValueError("Expected strictly ordered updates to each alert")
            counts["pairs"] += 1
            old_set, new_set = set(old[key]), set(ref[key])
            counts["added"] += len(new_set - old_set)
            counts["removed"] += len(old_set - new_set)
            for code in sorted(old_set & new_set):
                start = code in before["current"][role]
                end = code in out["current"][role]
                counts["retained" if start and end else "lost" if start else
                       "recovered" if end else "missed_both"] += 1
                if start and not end:
                    lost.append((alert, old["modified"], ref["modified"], code))
        last[alert] = ref, out
    return counts, lost


def conflicts(rows):
    expected = {(ref["digest"], n) for ref, _ in rows for n in set(ref["affected"]) & set(ref["expected"])}
    found = {(ref["digest"], n) for ref, out in rows for n in out["current"]["conflicts"]}
    return len(expected & found), len(found - expected), len(expected - found)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path, help="directory with the private output of update_wording.py")
    cli.add_argument("--history", action="store_true", help="also check exposure flags with the full private archive")
    args = cli.parse_args()
    if args.history and not args.captures:
        cli.error("--history needs --captures")
    if nv.reader_digest() != nv.READER:
        raise ValueError("Check frozen c55d8b2 reader")
    labels = checked(LABELS, LOCK)
    readings = checked(RESULTS, RESULT_LOCK)
    rows = validate(labels, readings)
    if args.history:
        check_history(labels, args.captures)
    if args.captures and readings != replay(labels, args.captures):
        raise ValueError("Different first readings or draft checks")

    print("Boston revisions only, excluded from the new-operator target. Correct/extra/missed.")
    for name, group in subsets(rows).items():
        for role, counts in roles(group).items():
            print(name, len(group), role, nv.line(counts, "before"), "->", nv.line(counts, "current"),
                  "lost", counts["lost"], "gained", counts["gained"])
    for key in ("expected", "affected"):
        changes, lost = continuity(rows, key)
        print("Revision continuity", key, dict(changes), "losses", lost)
    print("Conflict IDs", conflicts(rows))
    print("Source over short-editor limit", sum(out["length"] > 1600 for _, out in rows))
    counts, misses = diagnostic(rows)
    print("Missed affected IDs by alert", dict(misses))
    for kind, by_state in counts.items():
        print(kind, dict(by_state))


if __name__ == "__main__":
    main()
