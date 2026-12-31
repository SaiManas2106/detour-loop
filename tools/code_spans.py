"""Check passenger ID boundaries without changing any prediction or score."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import alert_controls, closure_trace, copy_review, update_audit as update

source = copy_review.source
RESULT = source.INDEX.with_name("code-spans.json")
CHECKSUM = "878ca3c5f8d6e19a6b6f1abc48d0d4fa80254e2a27a13939e5a9e4a7e5a23771"
DASH = "-\u2011\u2013"
LETTER_OR_DIGIT = re.compile("[A-Za-z0-9]")


def touches(side):
    """Look outward from one end of the exact evidence span."""
    if side.startswith(tuple(DASH)):
        side = side[1:]
    return bool(LETTER_OR_DIGIT.match(side))


def status(text, span):
    if (not isinstance(span, (list, tuple)) or len(span) != 2 or
            not all(type(v) is int for v in span) or not (0 <= span[0] < span[1] <= len(text))
            or not text[slice(*span)].strip()):
        return "missing"
    a, b = span
    return "touching" if touches(text[max(0, a-2):a][::-1]) or touches(text[b:b+2]) else "clear"


def groups():
    panel = closure_trace.panel()
    revisions = update.validate(update.checked(update.LABELS, update.LOCK),
                                update.checked(update.RESULTS, update.RESULT_LOCK))
    controls = alert_controls.locked()["cases"]
    earlier = update.checked(alert_controls.RESULT, alert_controls.READING_DIGEST)
    labels = update.checked(source.LABELS, copy_review.REFERENCES)
    saved = update.checked(source.READINGS, copy_review.CHECKSUM)
    return {
        "panel": {r.digest: (r.roles[0][0], r.roles[-1][0]) for r in panel},
        "revisions": {ref["digest"]: (ref["expected"], out["current"]["passenger"])
                      for ref, out in revisions},
        "controls": {r["digest"]: (r["replacement"], earlier[r["digest"]]["current"]["passenger"])
                     for r in controls},
        "supplement": {r["sha256"]: (r["expected"], saved[r["id"]]["readings"]["current"]["passenger"])
                       for r in labels}
    }


def passages(folder):
    panel = update.nv.panel
    archive = []
    for filename in sorted({v["file"] for v in panel.catalog().values()}):
        archive.extend(row["text"] for row in json.loads((folder / filename).read_bytes()))
    archive.extend(text for _, text in source.rouen.previous.sources(folder))
    archive.extend(text for _, text in source.rouen.inputs(folder))
    yield "panel", archive
    yield "revisions", update.inputs(update.checked(update.LABELS, update.LOCK), folder)
    manifest, texts = source.previous.audit(folder)
    if manifest != alert_controls.locked():
        raise ValueError("Check prior controls")
    yield "controls", list(texts.values())
    feeds, toronto = source.audit(folder)
    cases, inputs = source.supplements(folder, toronto)
    if (feeds != update.checked(source.INDEX, copy_review.FEEDS)
            or cases != update.checked(source.LABELS, copy_review.REFERENCES)):
        raise ValueError("Changed supplemental inputs")
    yield "supplement", [text for _, text in inputs]


def replay(folder, expected):
    weights = source.field.p.reader.load()
    observed = {}
    for group, texts in passages(folder):
        inputs = {source.field.p.audit.digest(s): s for s in texts}
        if len(inputs) != len(texts) or inputs.keys() != expected[group].keys():
            raise ValueError("Check group membership and original bytes")
        observed[group] = {}
        for digest, text in inputs.items():
            output = source.field.p.reader.predict(text, weights)
            predicted = source.field.w.extract(text, output)["passenger"]
            if predicted != list(expected[group][digest][1]):
                raise ValueError("Passenger predictions changed")
            if predicted:
                observed[group][digest] = {code: status(text, output.get("evidence", {}).get(code))
                                           for code in predicted}
    return observed


def summary(expected, observed):
    if expected.keys() != observed.keys():
        raise ValueError("Check group names")
    report = {}
    for group, rows in expected.items():
        marks = observed[group]
        if {d for d, (_, links) in rows.items() if links} != marks.keys():
            raise ValueError("Incomplete coverage")
        totals = Counter(passages=len(rows))
        for digest, (truth, predicted) in rows.items():
            if set(predicted) != marks.get(digest, {}).keys():
                raise ValueError("Changed link coverage")
            for code in predicted:
                flag = marks[digest][code]
                if flag not in ("clear", "touching", "missing"):
                    raise ValueError("Unknown observation")
                totals[("correct_" if code in truth else "extra_") + flag] += 1
        report[group] = dict(totals)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and (not args.captures or RESULT.exists()):
        parser.error("Recording requires original captures and no prior results")
    closure_trace.frozen()
    expected = groups()
    if args.captures:
        new = replay(args.captures, expected)
        if args.record:
            summary(expected, new)
            with RESULT.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(new, out, indent=2, sort_keys=True)
                out.write("\n")
        if new != json.loads(RESULT.read_bytes()):
            raise ValueError("Span checks differ from the first observations")
    for group, counts in summary(expected, update.checked(RESULT, CHECKSUM)).items():
        print(group, counts)


if __name__ == "__main__":
    main()
