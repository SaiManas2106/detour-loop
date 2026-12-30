"""Audit first readings after adding rotation and service limits. Preserve each review decision."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.phases_check import b, p, w, swaps

VERSIONS = (("before", p.reader.predict_phases), ("current", p.reader.predict_rotation))


def run(folder=None, record=False):
    rows = p.check.fresh(staggered=True)
    b.reference(rows, size=14)
    packet = p.preserved(rows, folder, record, p.ROTATION, "assistance-staggered-results",
                         versions=VERSIONS, prompts=b.PROMPTS, validate=p.measure)
    print("All new", json.dumps(w.summary(rows, packet), sort_keys=True))
    b.by_notice(rows, packet)
    w.print_results(rows, packet)
    basic = {"kumawash", "nihonmatsu", "shoenso", "tomakomai"}
    if not basic.issubset({r["id"] for r in rows if r["condition"]}):
        raise ValueError("Check capacity sensitivity group")
    reduced, obs = p.select(rows, packet, lambda r: r["id"] not in basic)
    print("Without basic counts", json.dumps(p.measure(reduced, obs), sort_keys=True))
    strict = [dict(r, condition=False) if r["id"] in basic else r for r in rows]
    print("Treat counts as descriptions", json.dumps(p.measure(strict, packet), sort_keys=True))
    for name, modes in [("Transport and terminals", {"transit", "infrastructure", "airport", "transport"}),
                        ("Direct operators", {"transit"})]:
        part, readings = p.select(rows, packet, lambda r: r["mode"] in modes)
        print(name, len(part), json.dumps(w.summary(part, readings), sort_keys=True))
    print("New transport operators", len(part), "with explicit replacements", sum(bool(r["expected"]) for r in part))
    if not any(r["expected"] for r in part):
        print("Numbered operator replacement precision and recall remain unestablished.")
    if folder:
        weights = p.reader.load()
        for key, text in p.check.captured(folder, p.ROTATION, rows):
            before, current = [predict(text, weights) for _, predict in VERSIONS]
            for field in ("model", "goods", "staff", "work_windows", "availability"):
                if before.get(field) != current.get(field):
                    raise ValueError(f"Check {field} in {key}")
            if current.get("work_windows"):
                print("Unexpected pair", key)
    return rows, packet


def development(folder):
    earlier = p.check.fresh(phases=True)
    texts = dict(p.check.captured(folder, p.PHASES, earlier))
    data = p.observations(earlier, texts, VERSIONS, b.PROMPTS)
    frozen = p.audit.read("assistance-phases-results")
    if any(data[k]["before"] != frozen[k]["current"] for k in ("scores", "prompts")):
        raise ValueError("Frozen endpoint changed")
    rows, packet = p.select(earlier, data, p.unseen)
    print("Earlier primary", json.dumps(w.summary(rows, packet), sort_keys=True))
    b.by_notice(earlier, data)
    b.known_replacements(folder, VERSIONS)
    w.development(folder, VERSIONS, b.PROMPTS, ("works", "dated", "banks", "sections", "ranges",
                                               "assignments", "phases"))
    w.archive(folder, VERSIONS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    if (args.record or args.development) and not args.captures:
        parser.error("Provide the original private captures")
    swaps(p.reader.predict_rotation)
    run(args.captures, args.record)
    if args.development:
        development(args.captures)
