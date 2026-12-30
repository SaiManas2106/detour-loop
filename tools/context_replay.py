"""Development replay after the first range comparison. Never overwrite first readings."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.ranges_check import b, p, w

VERSIONS = (("before", p.reader.predict_ranges), ("current", p.reader.predict_assignments))
START = (("before", p.reader.predict_sections), VERSIONS[1])


def inspect_groups(rows, packet, texts, *, strict=True):
    """Report grouped evidence separately from flat recommendations.

    A correct number withdrawn as a standalone suggestion must survive as
    an explicit endpoint of a passenger instruction to pass the safety check.
    This does not turn a group into individual suggested cars.
    """
    weights = p.reader.load()
    changes = w.changes(rows, packet)
    if strict and (set(changes["lost"]) - {"use"} or p.measure(rows, packet)["lost"]):
        raise ValueError("Check lost warnings, instructions or referrals")
    for row, a, z in zip(rows, *packet["scores"].values(), strict=True):
        text = texts[row["id"]]
        result = p.reader.predict_assignments(text, weights)
        if set(z["recommendations"]) != set(result["model"]):
            raise ValueError("Check passenger evidence")
        roles = []
        use = set()
        for group in result.get("lift_ranges", []):
            i, j = group["span"]
            c, d = group["context"]
            if not (0 <= c <= i < j <= d <= len(text) and len(group["endpoints"]) == 2):
                raise ValueError("Check source offsets")
            roles.append((group["role"], group["endpoints"]))
            if group["role"] == "use":
                use.update(group["endpoints"])
                if not p.reader.compare(result, group["endpoints"])["hold"]:
                    raise ValueError("Group needs manual review")
        expected = set(row["expected"])
        flat = set(z["recommendations"])
        withdrawn = (expected & set(a["recommendations"])) - flat
        if strict and withdrawn - use:
            raise ValueError("Lost a correct direction in " + row["id"])
        if roles or withdrawn:
            print("Group", row["id"], roles, "withdrawn singletons", sorted(withdrawn),
                  "unmatched endpoints", sorted(expected - use - flat),
                  "unexpected endpoints", sorted(use - expected))


def run(folder):
    rows = p.check.fresh(ranges=True)
    p.screen(folder, rows, p.RANGES)
    texts = dict(p.check.captured(folder, p.RANGES, rows))
    pair = p.observations(rows, texts, VERSIONS, b.PROMPTS)
    frozen = p.audit.read("assistance-ranges-results")
    if any(pair[k]["before"] != frozen[k]["current"] for k in ("scores", "prompts")):
        raise ValueError("First observations changed")
    for label, predicate in (("New in prior round", p.unseen), ("Related", lambda r: not p.unseen(r))):
        part, packet = p.select(rows, pair, predicate)
        print(label, "now development only", json.dumps(w.summary(part, packet), sort_keys=True))
        inspect_groups(part, packet, texts)
        b.by_notice(part, packet)
        for version, obs in packet["scores"].items():
            print(version, "goods", p.check.measure(part, obs)["goods"])
        for lang in sorted({r["lang"] for r in part}):
            subset, values = p.select(part, packet, lambda r: r["lang"] == lang)
            print(lang, json.dumps(w.summary(subset, values), sort_keys=True))
    b.known_replacements(folder, START)
    w.development(folder, START, b.PROMPTS, ("works", "dated", "banks", "sections"))
    w.archive(folder, START)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, required=True)
    run(parser.parse_args().captures)
