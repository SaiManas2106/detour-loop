"""Reproduce the later cross-publisher test. Never count work rows as detour positives."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import works_check as w

p = w.p
FIRST = (("before", p.reader.predict_works), ("current", p.reader.predict_work_rows))
RELEASE = (("before", p.reader.predict_routes), ("current", p.reader.predict_dated))
PROMPTS = dict.fromkeys(w.PROMPTS, w.norwegian_actions.cue)


def starting_comparison(rows, packet, folder, record):
    """Secondary analysis against the starting release. Reuse the frozen endpoint."""
    title = "assistance-dated-starting"
    if folder:
        texts = dict(p.check.captured(folder, p.DATED, rows))
        pair = p.observations(rows, texts, RELEASE, w.PROMPTS)
        if any(pair[k]["current"] != packet[k]["current"] for k in ("scores", "prompts")):
            raise ValueError("Release differs from the pre-search candidate")
        observed = {k: v["before"] for k, v in pair.items()}
        if record:
            with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if observed != p.audit.read(title):
            raise ValueError("Starting readings changed")
        print("Release exactly matches the first candidate on these 16 passages.")
    start = p.audit.read(title)
    combined = {k: dict(before=start[k], current=packet[k]["current"]) for k in ("scores", "prompts")}
    for language in ("ja", "no"):
        subset, payload = p.select(rows, combined, lambda r: r["lang"] == language)
        stats = w.summary(subset, payload)
        changes = []
        for i in range(len(subset)):
            kept, data = p.select(subset, payload, lambda r: r["id"] != subset[i]["id"])
            queue = p.measure(kept, data)
            changes.append(queue["before"]["extra"] - queue["current"]["extra"])
        stats["unnecessary_avoided_without_one"] = [min(changes), max(changes)]
        print("Starting release", language, json.dumps(stats, sort_keys=True))


def run(folder=None, record=False, record_start=False):
    rows = p.check.fresh(dated=True)
    for field in ("agency", "pattern", "sha256", "id", "family"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError("Check issuer and wording")
    if len(rows) != 16 or not all(p.unseen(r) and r["src"] == "direct" and not r["expected"] for r in rows):
        raise ValueError("Check exposure and eligibility")
    packet = p.preserved(rows, folder, record, p.DATED, "assistance-dated-results",
                         versions=FIRST, prompts=PROMPTS, validate=p.measure)
    w.print_results(rows, packet)
    independent, results = p.select(rows, packet, lambda r: r["lang"] == "ja" and r["mode"] != "managed")
    print("Japanese without city overlap", json.dumps(w.summary(independent, results), sort_keys=True))
    for k in ("before", "current"):
        for r, obs in zip(rows, packet["scores"][k], strict=True):
            tag = "hold" if obs["conditions"] and obs["held"] else "check" if packet["prompts"][k][r["id"]] else "-"
            print(k, r["id"], tag, "warned", obs["warned"], "suggested", list(obs["recommendations"]))
    starting_comparison(rows, packet, folder, record_start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--record-start", action="store_true")
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    if (args.record or args.record_start or args.development) and not args.captures:
        parser.error("Provide the original private captures")
    run(args.captures, args.record, args.record_start)
    if args.development:
        w.development(args.captures, RELEASE, w.PROMPTS, ("works",))
        w.archive(args.captures, RELEASE)
