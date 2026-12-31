"""Reproduce the loss of source evidence when a heading and body travel separately."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import update_audit as original

RESULT = original.LABELS.with_name("field-loss.json")
CHECKSUM = "5a5264f9989a9a0af93617df62cca8c8ff3de50342fe6415b886588f151a3499"
VERSIONS = original.nv.panel.operators.VERSIONS
COPIES = ("same_line", "heading", "body")
ROLES = {"passenger": "expected", "affected": "affected"}


def variants(heading, body):
    if not heading.strip() or not body.strip():
        raise ValueError("Both original fields are required")
    return dict(same_line=heading + " " + body, heading=heading, body=body)


def absent(text, ids):
    if not all(code.isdecimal() for code in ids):
        raise ValueError("This audit expects numeric references")
    tokens = set(re.findall(r"\d+", text))
    return sorted(set(ids) - tokens)


def read(ref, text, weights):
    ids = sorted(set(ref["expected"] + ref["affected"]))
    return dict(digest=ref["digest"], input=original.lamp.digest(text), length=len(text),
                absent=absent(text, ids),
                **{name: original.read(text, reader, weights) for name, reader in VERSIONS.items()},
                drafts={code: original.compare(text, code) for code in ids})


def replay(labels, saved, folder):
    if original.replay(labels, folder) != saved:
        raise ValueError("Original passage or original decision changed")
    fields = json.loads((folder / original.selection.FILE).read_bytes())
    weights = original.nv.field.p.reader.load()
    return [{name: read(ref, text, weights) for name, text in variants(head, body).items()}
            for ref, (_, _, _, head, body) in zip(labels, fields, strict=True)]


def validate(labels, saved, observations):
    originals = original.validate(labels, saved)
    for (ref, full), item in zip(originals, observations, strict=True):
        if set(item) != set(COPIES):
            raise ValueError("Incomplete set of copies")
        if (item["heading"]["length"] + 1 + item["body"]["length"] != full["length"]
                or item["same_line"]["length"] != full["length"]):
            raise ValueError("Field lengths do not reconstruct original")
        for record in item.values():
            if not re.fullmatch(r"[a-f0-9]{64}", record["input"]):
                raise ValueError("Missing rendering digest")
            missing = record["absent"]
            if missing != sorted(set(missing)) or set(missing) - full["drafts"].keys():
                raise ValueError("Unknown ID in token check")
        # A newline or a space both separate numeric tokens.
        if set(item["same_line"]["absent"]) != set(item["heading"]["absent"]) & set(item["body"]["absent"]):
            raise ValueError("Presence of source IDs differs between fields")
    for copy in COPIES:
        original.validate(labels, [record[copy] for record in observations])
    return [(ref, {"original": full, **item})
            for (ref, full), item in zip(originals, observations, strict=True)]


def counts(rows, name, version):
    """Match exact (revision, equipment, role) links before pooling them."""
    totals = {role: Counter() for role in ROLES}
    warnings = Counter()
    for ref, item in rows:
        full, test = item["original"], item[name]
        for role, key in ROLES.items():
            reference = set(ref[key])
            base, trial = set(full[version][role]), set(test[version][role])
            lost = (reference & base) - trial
            absent_ids = set(test.get("absent", []))
            totals[role].update(correct=len(trial & reference), extra=len(trial - reference),
                                missed=len(reference - trial), lost=len(lost),
                                number_gone=len(lost & absent_ids),
                                number_present=len(lost - absent_ids),
                                gained=len((reference & trial) - base))
        closed_only = set(ref["affected"]) - set(ref["expected"])
        extra = (set(test[version]["passenger"]) - set(full[version]["passenger"])) & closed_only
        totals["passenger"]["new_closed_as_passenger"] += len(extra)
        totals["passenger"]["revisions_with_new_confusion"] += int(bool(extra))
        for code, result in test["drafts"].items():
            before = full["drafts"][code] == "blocked"
            after = result == "blocked"
            warnings.update([result])
            warnings["lost"] += int(before and not after)
            warnings["new"] += int(after and not before)
            warnings["against_passenger_only"] += int(after and code not in ref["affected"])
    return {**totals, "desk": warnings}


def report(rows):
    for group, subset in [("all", rows), ("first per alert", original.first(rows, "id"))]:
        print(group, len(subset))
        for name in ("original", *COPIES):
            for version in VERSIONS:
                result = counts(subset, name, version)
                for role in ROLES:
                    print(name, version, role, dict(result[role]))
            print(name, "frozen desk", dict(result["desk"]))


def saved_rows():
    return validate(original.checked(original.LABELS, original.LOCK),
                    original.checked(original.RESULTS, original.RESULT_LOCK),
                    original.checked(RESULT, CHECKSUM))


def facts():
    rows = saved_rows()
    full, joined, partial = [counts(rows, name, "current") for name in ("original", "same_line", "body")]
    if (full != joined or any(item["original"][key] != item["same_line"][key]
                              for _, item in rows for key in ("current", "drafts"))):
        raise ValueError("Check layout sensitivity before publishing")
    if partial["passenger"] != full["passenger"] or partial["desk"]["new"]:
        raise ValueError("Recheck lost and newly issued warnings")
    return dict(copy_revisions=len(rows), full_warnings=full["desk"]["blocked"],
                body_warnings=partial["desk"]["blocked"], lost_warnings=partial["desk"]["lost"],
                retained_links=partial["passenger"]["correct"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and (not args.captures or RESULT.exists()):
        parser.error("Recording requires local source fields and no prior result")
    if original.nv.reader_digest() != original.nv.READER:
        raise ValueError("Reader changed since c55d8b2")
    labels = original.checked(original.LABELS, original.LOCK)
    saved = original.checked(original.RESULTS, original.RESULT_LOCK)
    if args.captures:
        new = replay(labels, saved, args.captures)
        if args.record:
            validate(labels, saved, new)
            with RESULT.open("x", encoding="utf-8", newline="\n") as out:
                out.write("[\n" + ",\n".join("  " + json.dumps(row) for row in new) + "\n]\n")
        if new != json.loads(RESULT.read_bytes()):
            raise ValueError("Replayed inputs or decisions differ")
    report(validate(labels, saved, original.checked(RESULT, CHECKSUM)))


if __name__ == "__main__":
    main()
