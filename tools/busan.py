"""Score the Busan contingency table. Opening the test partition is explicit."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import assistance_review as reader
from detour_steps import Step, check_pair, dependencies, read_steps

SHA = "b78fdda382562eab1c616aa3a36ce81952e1ccb2bb1a01549bbfefd9b5249d95"
REPORT = ROOT / "data/busan.json"
LABELS = {"ALT_ELV", "ALT_STN", "ALT_BACK", "ALT_INFO", "ALT_NONE"}


def development(name):
    return name == "다대포해수욕장" or sha256(name.encode()).digest()[0] < 80


def pattern(s):
    return re.sub(r"[\W_]+", "", re.sub(r"\d+", "0", unicodedata.normalize("NFKC", s).casefold()))


def read(path, test):
    if sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("This is not the registered Busan snapshot")
    records, truth, groups = [], {}, [set(), set()]
    with path.open(encoding="cp949", newline="") as stream:
        header, *rows = csv.reader(stream)
    if len(rows) != 932 or header[17] != "단계별 대체 경로" or header[-1] != "대체경로유형":
        raise ValueError("Unexpected columns or size")
    for n, r in enumerate(rows, 1):
        train = development(r[2])
        groups[int(train)].add(r[9])
        if not (test or train):
            continue
        if len(r) != 23 or r[22] not in LABELS or r[18] not in ("Y", "N"):
            raise ValueError("Unknown schema")
        records.append(Step(n, r[0], r[1], r[2], r[8], r[9], tuple(r[10:16]), r[17]))
        truth[n] = (r[18], r[22])
    if groups[0] & groups[1]:
        raise ValueError("A lift occurs in both station groups")
    return records, truth


def exact_reference(text):
    match = re.fullmatch(r"([0-9]+)호기이용", "".join(text.split()))
    return match[1] if match else None


def counts(rows):
    correct = extra = missed = exact = 0
    for target, predicted in rows:
        correct += len(target & predicted)
        extra += len(predicted - target)
        missed += len(target - predicted)
        exact += target == predicted
    return dict(correct=correct, extra=extra, missed=missed, exact=exact,
                precision=round(correct/(correct+extra), 5) if correct+extra else None,
                recall=round(correct/(correct+missed), 5) if correct+missed else None)


def measure(records, truth, raw, majority):
    direct = {k: [] for k in ("untagged", "literal", "typed")}
    mentions = {k: [] for k in ("untagged", "typed")}
    triage = {k: [] for k in ("constant", "literal", "no_train", "typed")}
    errors = []
    classes = Counter()
    for r in records:
        ok, category = truth[r.row]
        classes[category] += 1
        labelled = category == "ALT_ELV"
        printed = set(re.findall(r"([0-9]+)\s*호기", r.steps))
        output = read_steps(r.steps)
        typed = {x["id"] for x in output["mentions"]}
        for hit in output["mentions"]:
            if r.steps[slice(*hit["span"])] != hit["id"]:
                raise ValueError("Check literal equipment evidence")
        single = exact_reference(r.steps)
        if (single and labelled and ok == "Y") or (category == "ALT_NONE" and ok == "N"):
            expected = {single} if single and labelled else set()
            for k, pred in (("typed", {output["direct"]} if output["direct"] else set()),
                            ("untagged", raw[r.steps]), ("literal", printed)):
                direct[k].append((expected, pred))
        for k, pred in (("untagged", raw[r.steps]), ("typed", typed)):
            mentions[k].append((printed, pred))
        for k, flag in (("constant", majority), ("literal", bool(printed)),
                        ("no_train", bool(printed) and "열차" not in r.steps),
                        ("typed", output["elevator_review"])):
            triage[k].append(({"lift"} if labelled else set(), {"lift"} if flag else set()))
        if labelled != output["elevator_review"]:
            errors.append(r.row)
    return dict(rows=len(records), stations=len({r.name for r in records}),
                distinct=len({r.steps for r in records}), patterns=len({pattern(r.steps) for r in records}),
                labels=dict(classes), single_or_none=len(direct["typed"]),
                single_positive=sum(bool(t) for t, _ in direct["typed"]),
                direct={k: counts(v) for k, v in direct.items()},
                literal_mentions={k: counts(v) for k, v in mentions.items()},
                operator_class={k: counts(v) for k, v in triage.items()}, mismatches=errors)


def audit_pairs(records, pairs):
    # Independent exhaustive enumeration within each ordered station leg.
    # This check uses the printed single-unit reference instead of graph edges.
    expected = set()
    for a in records:
        if a.failed == "99" or not exact_reference(a.steps):
            continue
        for b in records:
            if a.row >= b.row or b.leg != a.leg or b.failed == "99" or b.equipment == a.equipment:
                continue
            if (exact_reference(a.steps), exact_reference(b.steps)) != (b.failed, a.failed):
                continue
            if all(len([z for z in records if z.leg == a.leg and z.failed == unit]) == 1
                   and len({z.equipment for z in records if z.location == a.location and z.failed == unit}) == 1
                   for unit in (a.failed, b.failed)):
                expected.add((a.row, b.row))
    actual = {tuple(sorted((a.row, b.row))) for rows in pairs.values() for a, b in rows}
    if expected != actual:
        raise ValueError("Inspect paired record mismatch")


def summarize(records, truth):
    train = [r for r in records if development(r.name)]
    test = [r for r in records if not development(r.name)]
    fit = {pattern(r.steps) for r in train}
    unseen = [r for r in test if pattern(r.steps) not in fit]
    weights = reader.load()
    raw = {s: set(reader.predict_access_notes(s, weights)["model"]) for s in sorted({r.steps for r in records})}
    majority = sum(truth[r.row][1] == "ALT_ELV" for r in train) * 2 >= len(train)
    scores = {name: measure(rows, truth, raw, majority)
              for name, rows in (("development", train), ("test", test), ("different", unseen))}
    edges, rejected, pairs = dependencies(records)
    audit_pairs(records, pairs)
    data = []
    for ids, legs in sorted(pairs.items()):
        a, b = legs[0]
        if any(truth[r.row] != ("Y", "ALT_ELV") for leg in legs for r in leg):
            raise ValueError("Review disagreement with the agency class")
        data.append(dict(line=a.line, station=a.station, name=a.name, equipment=list(ids),
                         units=[a.failed, b.failed], sample="development" if development(a.name) else "test",
                         directions=[dict(rows=[x.row, y.row], leg=list(x.journey))
                                     for x, y in legs]))
    return dict(sha256=SHA, scores=scores, resolved=len(edges), rejected=sorted(rejected),
                pairs=data, station_names=len({p["name"] for p in data}),
                reciprocal_directions=sum(len(v) for v in pairs.values()))


def verify(report):
    if report["sha256"] != SHA:
        raise ValueError("Source changed")
    scores = report["scores"]
    if scores["development"]["rows"] + scores["test"]["rows"] != 932:
        raise ValueError("Missing or repeated source rows")
    observed, rows = set(), set()
    for pair in report["pairs"]:
        a, b = pair["equipment"]
        if a >= b or (a, b) in observed or "99" in pair["units"] or len(set(pair["units"])) != 2:
            raise ValueError("Ambiguous pair")
        observed.add((a, b))
        for d in pair["directions"]:
            if len(d["leg"]) != 6 or len(set(d["rows"])) != 2 or rows.intersection(d["rows"]):
                raise ValueError("Bad evidence")
            rows.update(d["rows"])
        for down in ([], [a], [b], [a, b]):
            result = check_pair(a, b, down)
            if result["cycle"] != (len(down) == 2) or result["hold"] != (down if len(down) == 2 else []):
                raise ValueError("Wrong simulated decision")
    if len(rows) != report["reciprocal_directions"] * 2 or len(rows) > report["resolved"]:
        raise ValueError("Incorrect evidence count")
    for s in scores.values():
        for tag in ("direct", "literal_mentions", "operator_class"):
            for metrics in s[tag].values():
                limit = s["single_or_none"] if tag == "direct" else s["rows"]
                if not 0 <= metrics["exact"] <= limit:
                    raise ValueError("Incorrect list count")
        m = s["operator_class"]["typed"]
        if len(s["mismatches"]) != m["extra"] + m["missed"]:
            raise ValueError("Miscounted triage errors")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--csv", type=Path)
    cli.add_argument("--test", action="store_true", help="Include the reserved station groups")
    cli.add_argument("--record", action="store_true", help="Create the first result once")
    args = cli.parse_args()
    if args.record and not (args.test and args.csv):
        cli.error("--record requires --test and --csv")
    if args.csv:
        report = summarize(*read(args.csv, args.test))
        if args.test:
            verify(report)
            if args.record:
                with REPORT.open("x", encoding="utf-8", newline="\n") as out:
                    json.dump(report, out, ensure_ascii=False, indent=2)
                    out.write("\n")
            if json.loads(REPORT.read_bytes()) != report:
                raise ValueError("Saved first results differ")
    else:
        report = json.loads(REPORT.read_bytes())
        verify(report)
    for name, s in report["scores"].items():
        if s["rows"]:
            print(name, s["rows"], "rows,", s["stations"], "station names,", s["patterns"], "patterns")
            for tag in ("direct", "literal_mentions", "operator_class"):
                print(tag, {k: [m["correct"], m["extra"], m["missed"]] for k, m in s[tag].items()})
    print(len(report["pairs"]), "pairs,", report["station_names"], "stations,",
          report["reciprocal_directions"], "direction matches,", report["resolved"], "links,",
          len(report["rejected"]), "unresolved")
