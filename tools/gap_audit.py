"""Verify the frozen question study and replay draft withdrawals without live inference."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import gap_eval as study, inspect_gaps as app
from tools.wording_panel import require


def match(result, expected):
    require(result["manual_review_required"] and result["status"] == "compared", "Unavailable reader")
    for method, row in zip(("previous", "compact", "full"), expected[:3], strict=True):
        choice, status, basis = row
        require(result["comparisons"][method] == dict(suggestion=choice, status=status, basis=basis),
                "Suggestion changed")


def replay(pages, records, folder):
    groups = study.select(pages, folder)
    require(study.calculate(groups, saved=records) == records, "Scores or decisions drifted")
    totals = Counter()
    for site, batch in groups.items():
        for (q, passages), row in zip(batch, records[site], strict=True):
            lines = dict(enumerate(passages))
            scores = dict(enumerate(row["scores"]))

            def from_record(field):
                return lambda question, view: {k: row[field][k] for k in view}

            readers = from_record("margins"), from_record("checks")
            preview = app.preview(q, lines, [1], scores, *readers, 0)
            match(preview, row["rivals"])
            change = preview["withdrawal"]
            require(change["comparison_available"] and 0 not in preview["review"]["visible"], "Withdrawal failed")
            require(preview["review"]["selected"] == (1,), "Changed selection")
            require(change["before"]["full"]["suggestion"] == row["three"][2][0], "Before changed")
            new = row["rivals"][2][0]
            exposed = new is not None and new != row["three"][2][0]
            require(exposed == ("full" in change["newly_suggested"]), "Changed preview cue")
            totals["exposed"] += exposed
            totals["previews"] += 1
            for context, ids in study.CONTEXTS.items():
                view, raw = ({k: src[k] for k in ids} for src in (lines, scores))
                for k in ids:
                    expected = app.editor.decision(q, view, [k], raw, coverage=True)
                    result = app.inspect(q, view, [k], raw, *readers)
                    require(result["review"] == expected, "Original editorial review changed")
                    match(result, row[context])
                    totals["editor"] += 1
    history = study.archive(folder)
    nearest = max(len(a & b)/len(a | b) for batch in groups.values() for q, _ in batch
                  for a in [study.words(q)] for b in history.bags)
    print("Highest word overlap with available prior questions", f"{nearest:.1%}")
    print("Replayed", dict(totals))
    require(totals["previews"] == 111 and totals["editor"] == 777, "Missing replay")


def changes(records, key, method):
    """Count prevented and newly introduced unsupported suggestions on identical missing pairs."""
    tally = Counter()
    for site, batch in records.items():
        for row, labels in zip(batch, key["triples"][site], strict=True):
            if labels[1:] != "II":
                continue
            old, new = (row["rivals"][k][1] for k in (0, method))
            tally[old, new] += 1
    return tally


def site_ranges(records, pages, key, method):
    rows = []
    for site in study.SITES:
        groups, _ = study.grade(records, pages, key, omit=site)
        t = groups["stress"][method]
        rows.append((t["D"]/(t["D"]+t["I"]+t["U"]), t["D"]/t["answerable"],
                     t["correct"]/t["ask"], t["correct"]/t["empty"]))
    for label, col in zip(("Suggestion P", "Suggestion R", "Request P", "Request R"), zip(*rows), strict=True):
        print(method, "stress excluding one site", label, f"{min(col):.1%} to {max(col):.1%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Check all decisions against the archived pages")
    args = parser.parse_args()
    pages, key = study.locked()
    study.main.pinned(PINS)
    records = json.loads(study.RECORD.read_bytes())
    for name in app.practice.CASES:
        for omit in (True, False):
            require(app.recorded(name, omit)["status"] == "compared", "Practice comparison unavailable")
    recount(records, pages, key)
    for method in ('compact', 'judge'):
        site_ranges(records, pages, key, method)
    if args.local:
        replay(pages, records, args.local)


PINS = {
    "data/gap-scores.json": "607fd235a3ea5a1c386a3ccb8eb4db7e19c950c31991fe113e8feb535416860a",
    "tools/gap_eval.py": "50dd57ae903633741226a1b5a465a22041fa869d6f9f455695dc05fe6c162232"
}


def recount(records, pages, key):
    groups, warnings = study.grade(records, pages, key)
    require(warnings == {"n": 95, "I": 45, "D": 8}, "Earlier warning counts changed")
    fields = "answerable empty D I U lost gained unsupported ask correct".split()
    expected = {
        "pair": [(101, 7, 71, 7, 3, 0, 0, 4, 5, 0), (101, 7, 71, 7, 3, 0, 0, 4, 8, 0),
                 (101, 7, 67, 7, 3, 4, 0, 4, 9, 0)],
        "rivals": [(7, 103, 3, 33, 1, 0, 0, 32, 25, 24), (7, 103, 3, 33, 1, 0, 0, 32, 38, 37),
                   (7, 103, 3, 33, 1, 0, 0, 32, 37, 36)],
        "three": [(102, 7, 60, 8, 2, 0, 0, 4, 3, 0), (102, 7, 60, 8, 2, 0, 0, 4, 6, 0),
                  (102, 7, 59, 8, 3, 3, 2, 4, 7, 0)],
    }
    for method, name in enumerate(("prior", "compact", "judge")):
        for c, counts in expected.items():
            t = groups[c][name]
            require(t["n"] == 111 and not t["lost_requests"] and
                    tuple(t[k] for k in fields) == counts[method], "Unexpected outcome")
        mixed = groups["stress"][name]
        require(all(mixed[k] == groups["pair"][name][k]+groups["rivals"][name][k] for k in mixed),
                "Missing pair")
        print(name, "stress", study.metrics(mixed))
        print("Changes on missing pairs", dict(changes(records, key, method)))
        conditions = study.grade(records, pages, key, conditional=True)[0]["stress"][name]
        print(name, "conditional", study.metrics(conditions))
    passed = study.decision(groups)
    require([k for k, v in passed.items() if v] == ["detection gain"], "Decision changed")
    print("Release conditions", passed)
    explain(records, key)
    sensitivity(records, pages, key)


def sensitivity(records, pages, key):
    """Descriptive check for names that also occur among earlier domains. No change to release totals."""
    subset = {s: batch for s, batch in records.items() if s not in ("city", "super")}
    view = dict(pages, panel={s: pages["panel"][s] for s in subset})
    result, _ = study.grade(subset, view, key)
    for name in ("prior", "compact", "judge"):
        print("Withheld without two similar names", name, study.metrics(result["rivals"][name]))


def explain(records, key):
    """Diagnostics only. All three original decisions remain in the denominator."""
    tally = Counter()
    for site, batch in records.items():
        for row, labels in zip(batch, key["triples"][site], strict=True):
            ix, _, why = row["rivals"][0]
            if labels[1:] == "II" and ix is not None:
                tally["unsupported"] += 1
                tally["relative lead"] += why == "relative_lead"
                tally["positive span"] += row["margins"][ix] > 0
                tally["negative fourth score"] += row["checks"][ix] < 0
                tally["new after withdrawal"] += ix != row["three"][0][0]
            if ix is not None and ix != row["three"][0][0]:
                tally["all newly suggested"] += 1
                tally["useful and new"] += labels[ix] == "D"
            j, _, basis = row["pair"][0]
            if j is not None and labels[j] == "D":
                tally["useful relative lead"] += basis == "relative_lead"
                tally["useful despite negative fourth score"] += row["checks"][j] < 0
    print("Prior reader diagnostics", dict(tally))


if __name__ == "__main__":
    main()
