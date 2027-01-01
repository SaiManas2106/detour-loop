"""Audit all frozen comparisons, labels and withdrawal decisions from public numeric records."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import single_eval as study
from tools.wording_panel import require

PINS = {
    "data/single-scores.json": "c4cd6a4cba7bd2f13ab921b21d69747fd2a83bc9aa68f33fbea064741b057f9a",
    "tools/single_eval.py": "eb924ebbd5e7457238612e58b33774283eb48ac973424a1abe6f7f6fcc6df05a",
}


def paired(records, key):
    """List each changed decision. Reject newly promoted passages or hidden useful evidence."""
    counts = study.Counter()
    for site, batch in records.items():
        for i, (row, labels) in enumerate(zip(batch, key["triples"][site], strict=True), 1):
            for context, ids in study.CONTEXTS.items():
                prior, _, trial = row[context][:3]
                if trial == prior:
                    continue
                require(prior[1] != "ask" and trial[0] is None, "Introduced suggestion or lost request")
                if prior[0] is not None:
                    require(row["alone"][prior[0]] == "weak", "Unexpected veto")
                gap = all(labels[j] == "I" for j in ids)
                if trial[1] == "ask":
                    require(all(row["alone"][j] == "weak" for j in ids), "New request without agreement")
                counts[context, prior[1], trial[1], gap] += 1
                print(site, i, context, labels, prior[1], "to", trial[1])
    return counts


def audit(folder=None):
    pages, key = study.locked()
    study.main.pinned(PINS)
    records = json.loads(study.RECORD.read_bytes())
    totals, warnings = study.grade(records, pages, key)
    require(warnings == {"n": 97, "I": 48, "D": 2}, "Prior editorial warning changed")
    require(sum(study.alone(records, key).values()) == 324, "Unexpected passage count")
    changes = paired(records, key)
    require(changes["rivals", "inspect", "abstain", True] == 4 and
            changes["rivals", "inspect", "ask", True] == 2, "Withdrawal changes differ")
    for group, methods in totals.items():
        print(group, "compact", study.metrics(methods["prior"]))
        print(group, "single", study.metrics(methods["single"]))
        require(not methods["single"]["lost"] and not methods["single"]["lost_requests"], "Lost a success")
    expected = {"prior": (74, 29, 1, 48, 55), "four": (75, 26, 1, 54, 63), "single": (74, 23, 1, 53, 62)}
    for method, t in totals["stress"].items():
        require((t["D"], t["I"], t["U"], t["correct"], t["ask"]) == expected[method], "Unexpected totals")
        require((t["n"], t["answerable"], t["empty"]) == (216, 105, 109), "Unexpected denominators")
    require(study.decision(totals) == {"fewer unsupported": True, "all successes kept": True,
            "suggestion precision": False, "request precision": False}, "Decision changed")
    rows = []
    for site in study.SITES:
        groups, _ = study.grade(records, pages, key, omit=site)
        t = groups["stress"]["single"]
        rows.append((t["D"]/(t["D"]+t["I"]+t["U"]), t["correct"]/t["ask"],
                     groups["rivals"]["prior"]["unsupported"]-groups["rivals"]["single"]["unsupported"]))
    for label, series in zip(("suggestion precision", "request precision", "withdrawals avoided"), zip(*rows), strict=True):
        print("Omit one site", label, round(min(series), 4), round(max(series), 4))
    if folder:
        from tools import read_alone as app
        groups = study.select(pages, folder)
        require(study.calculate(groups, saved=records) == records, "Scores or orders changed")
        n = 0
        for site, batch in groups.items():
            for (q, passages), rec in zip(batch, records[site], strict=True):
                for context, ids in study.CONTEXTS.items():
                    lines, scores, spans, checks = ({i: src[i] for i in ids}
                                                    for src in (passages, rec["scores"], rec["margins"], rec["checks"]))
                    d, evidence = app.inspect(q, lines, scores, spans, checks)
                    require([d.line, d.status, d.basis] == rec[context][2], "Mismatch")
                    require(all(evidence[i].status == rec["alone"][i] for i in ids), "Passage dependence")
                    for i in ids:
                        before = app.editor.decision(q, lines, [i], scores, coverage=True)
                        after = app.review(q, lines, [i], scores, lambda *_: (spans, checks), include_parts=False)
                        require(after["candidate"] == app.trial.outcome(d), "Experimental decision changed")
                        require(before == after["review"] and after["status"] == "compared", "Original review changed")
                        n += 1
        require(n == 756, "Missing editorial checks")
        print("Replayed all settings and both ID orders with", n, "editor selections")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Verify archive and replay all comparisons")
    audit(parser.parse_args().local)
