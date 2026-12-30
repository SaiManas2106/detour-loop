"""Separate later publishers from the development replay of the preceding lift lists."""
import argparse
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import banks_check as b

p, w = b.p, b.w
VERSIONS = (("before", p.reader.predict_banks), ("current", p.reader.predict))


def run(folder=None, record=False):
    rows = p.check.fresh(sections=True)
    b.reference(rows, size=22)
    packet = p.preserved(rows, folder, record, p.SECTIONS, "assistance-sections-results",
                         versions=VERSIONS, prompts=b.PROMPTS, validate=p.measure)
    w.print_results(rows, packet)
    b.by_notice(rows, packet)
    direct = [r for r in rows if r["section"] == "new"]
    print("New operators", len(direct), "with explicit replacements", sum(bool(r["expected"]) for r in direct))
    for role, result in packet["scores"].items():
        print("Goods IDs", role, p.check.measure(rows, result)["goods"])
    return rows, packet


def development(folder):
    earlier = p.check.fresh(banks=True)
    texts = dict(p.check.captured(folder, p.BANKS, earlier))
    pair = p.observations(earlier, texts, VERSIONS, b.PROMPTS)
    frozen = p.audit.read("assistance-banks-results")
    if any(pair[k]["before"] != frozen[k]["current"] for k in ("scores", "prompts")):
        raise ValueError("Frozen endpoint changed")
    for language in ("ja", "no"):
        part, data = p.select(earlier, pair, lambda r: r["lang"] == language)
        print("Development", language, json.dumps(w.summary(part, data), sort_keys=True))
    b.known_replacements(folder, VERSIONS)
    w.development(folder, VERSIONS, b.PROMPTS, ("works", "dated", "banks"))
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
