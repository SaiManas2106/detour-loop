"""Audit both prospective tests, including wrong decisions and unrecognized compound questions."""
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import coverage_eval as first, policy_eval as second
from tools.wording_panel import require

PINS = {
    "data/coverage-scores.json": "0a2ee8007d8c1c528998eac2df335f0be61010b9f21549568834b6e2e1559038",
    "data/policy-scores.json": "37e46c66be885f84d5d565507975527b9303ec0e0a58803fd7d1ad31d1081997",
    "tools/coverage_eval.py": "3238029914161ca50cfcb5e1f278488377834aa60afa40eedc1519be44e2d9e4",
    "tools/policy_eval.py": "6935d18ef849f265f5171a226c62748df8a4dcd327d5f21243076a1a536e26ee"
}


def audit_first(data, pages, key):
    groups = first.grade(data, pages, key)
    stress = groups["stress"]["single"]
    require((stress["D"], stress["I"]+stress["U"], stress["answerable"], stress["lost"],
             stress["found"], stress["indirect"]) == (60, 18, 90, 1, 5, 12), "Check standalone trial")
    losses = []
    for site, batch in data["primary"].items():
        for i, row in enumerate(batch):
            for context in first.CONTEXTS:
                old, _, new = row[context][:3]
                if old[0] is not None and new[0] is None and key["triples"][site][i][old[0]] == "D":
                    losses.append((site, i+1, context))
    require(sorted(losses) == [("gulf", 1, "pair"), ("gulf", 1, "three")], "Lost suggestion changed")
    n = sum(item["recognized"] for batch in data["joint"].values() for item in batch)
    require(n == 27 and sum(map(len, data["joint"].values())) == 30, "Check split denominator")
    joint = first.joined_metrics(data, key)
    for context, expected in (("both", (40, 42, 56, 16, 26)), ("withdrawn", (8, 8, 57, 0, 1))):
        counts = joint[context]["parts"]
        require(tuple(counts[x] for x in ("useful", "proposed", "available", "covered", "complete")) == expected,
                "Part counts changed")
    lost, gained = 0, 0
    for site, batch in data["joint"].items():
        for item, cross in zip(batch, key["cross"][site], strict=True):
            a, b = item["pair"]
            labels = [key["triples"][site][a][0]+cross[0], cross[1]+key["triples"][site][b][0]]
            old, _, trial = item["results"][0]
            for label, earlier, current in zip(labels, old, trial, strict=True):
                prior = earlier is not None and label[earlier] == "D"
                new = current is not None and label[current] == "D"
                lost += int(prior and not new)
                gained += int(new and not prior)
    require((lost, gained) == (3, 28), "Compound retention changed")
    print("Both replies present, correct parts", joint["both"]["old"]["useful"], "to",
          joint["both"]["parts"]["useful"], "gained", gained, "lost", lost)
    print("First trial", first.last.metrics(stress), "lost cases", losses)


def audit_second(data, pages, key):
    groups, _ = first.control.grade(data, pages, key)
    for site, batch in data.items():
        for row in batch:
            for c in first.CONTEXTS:
                prior, _, trial = row[c][:3]
                require(prior == trial or prior[1] == "abstain" and trial[1] == "inspect",
                        "Follow-up displaced a previous decision")
    t = groups["stress"]["judge"]
    require(not (t["lost"] or t["lost_requests"]), "Lost decision")
    require((t["D"], t["I"]+t["U"], t["answerable"], t["found"], t["indirect"]) ==
            (41, 23, 61, 2, 6), "Check follow-up totals")
    print("Follow-up", first.last.metrics(t))


def audit(folder=None):
    first.main.pinned(PINS)
    for study, check in ((first, audit_first), (second, audit_second)):
        pages, key = study.locked()
        data = json.loads(study.RECORD.read_bytes())
        check(data, pages, key)
        if folder:
            inputs = study.select(pages, folder)
            require(data == study.calculate(inputs, saved=data), "Record drift")
            print("Matched archived inputs, scores, both orders and decisions", len(inputs), "sites")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    audit(parser.parse_args().local)
