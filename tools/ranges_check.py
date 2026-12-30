"""Audit first readings of printed ranges, circled ID roles and indirect passenger actions."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import banks_check as b

p, w = b.p, b.w
VERSIONS = (("before", p.reader.predict_sections), ("current", p.reader.predict_ranges))


def run(folder=None, record=False):
    rows = p.check.fresh(ranges=True)
    fresh = [r for r in rows if p.unseen(r)]
    b.reference(fresh, size=26)
    related = [r["id"] for r in rows if r["section"] == r["mode"] == "related"]
    if related != ["minato"] or len(rows) != len(fresh) + 1:
        raise ValueError("Check related publishers")
    packet = p.preserved(rows, folder, record, p.RANGES, "assistance-ranges-results",
                         versions=VERSIONS, prompts=b.PROMPTS, validate=p.measure)
    other, comparison = p.select(rows, packet, lambda r: not p.unseen(r))
    print("Related publisher only", json.dumps(w.summary(other, comparison), sort_keys=True))
    b.by_notice(other, comparison)
    rows, packet = p.select(rows, packet, p.unseen)
    print("All new", json.dumps(w.summary(rows, packet), sort_keys=True))
    w.print_results(rows, packet)
    b.by_notice(rows, packet)
    direct, selection = p.select(rows, packet, lambda r: r["section"] == "new")
    positive = sum(bool(r["expected"]) for r in direct)
    print("New operators", len(direct), "with explicit replacements", positive)
    if positive:
        print("Operator outages", json.dumps(w.summary(direct, selection), sort_keys=True))
    else:
        print("No direct numbered substitute in the new operator set. Precision and recall unestablished.")
    for version, obs in packet["scores"].items():
        print(version, "goods", p.check.measure(rows, obs)["goods"])
    return rows, packet


def development(folder):
    earlier = p.check.fresh(sections=True)
    texts = dict(p.check.captured(folder, p.SECTIONS, earlier))
    data = p.observations(earlier, texts, VERSIONS, b.PROMPTS)
    frozen = p.audit.read("assistance-sections-results")
    if any(data[k]["before"] != frozen[k]["current"] for k in ("scores", "prompts")):
        raise ValueError("Frozen endpoint changed")
    for language in ("ja", "no"):
        part, packet = p.select(earlier, data, lambda r: r["lang"] == language)
        print("Development", language, json.dumps(w.summary(part, packet), sort_keys=True))
    b.known_replacements(folder, VERSIONS)
    w.development(folder, VERSIONS, b.PROMPTS, ("works", "dated", "banks", "sections"))
    w.archive(folder, VERSIONS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    if (args.record or args.development) and not args.captures:
        parser.error("Provide the original private captures")
    run(args.captures, args.record)
    if args.development:
        development(args.captures)
