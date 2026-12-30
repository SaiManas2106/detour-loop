"""Check the frozen follow-up using distinct publishers and separate reprint outcomes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.context_replay import b, p, w, VERSIONS, inspect_groups


def run(folder=None, record=False):
    rows = p.check.fresh(assignments=True)
    direct = [r for r in rows if p.unseen(r) and r["src"] == "direct"]
    b.reference(direct, size=14)
    secondary = [r["id"] for r in rows if p.unseen(r) and r["src"] == "reprint"]
    prior = {r["id"] for r in rows if not p.unseen(r)}
    if (len(rows) != 17 or secondary != ["akasaka"] or prior != {"chuo", "osakaclinic"}
            or any(r["section"] == "new" for r in rows)):
        raise ValueError("Check exposure and operator denominators")
    packet = p.preserved(rows, folder, record, p.ASSIGNMENTS, "assistance-assignments-results",
                         versions=VERSIONS, prompts=b.PROMPTS, validate=p.measure)
    for name, predicate in [
            ("Direct", lambda r: r in direct),
            ("Reprint", lambda r: r["id"] in secondary),
            ("Earlier names", lambda r: r["id"] in prior)]:
        part, readings = p.select(rows, packet, predicate)
        if name == "Reprint":
            # One car plays different roles at different times. Never turn
            # those roles into a single contemporaneous route or ID score.
            p.alternating(part, readings["scores"])
            b.by_notice(part, readings)
            continue
        print(name, len(part), json.dumps(w.summary(part, readings), sort_keys=True))
        b.by_notice(part, readings)
        if name == "Direct":
            w.print_results(part, readings)
            for a, z in zip(readings["scores"]["before"], readings["scores"]["current"], strict=True):
                gained = [span for span in z["conditions"] if span not in a["conditions"]]
                lost = [span for span in a["conditions"] if span not in z["conditions"]]
                if gained or lost:
                    print("Evidence change", a["id"], "added", gained, "removed", lost)
            for version, obs in readings["scores"].items():
                print(version, "goods", p.check.measure(part, obs)["goods"])
        if folder:
            inspect_groups(part, readings, dict(p.check.captured(folder, p.ASSIGNMENTS, rows)), strict=False)
    print("No new direct transit outage in the follow-up. No estimate of replacement precision.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.captures:
        parser.error("Provide the original private captures")
    run(args.captures, args.record)
