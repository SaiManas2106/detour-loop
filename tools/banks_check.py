"""Audit first readings of lift groups separately from access and replacement directions."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import works_check as w

p = w.p
VERSIONS = (("before", p.reader.predict_dated), ("current", p.reader.predict_banks))
PROMPTS = dict.fromkeys(w.PROMPTS, w.norwegian_actions.cue)


def reference(rows, size=21):
    for field in ("agency", "pattern", "sha256", "normalized", "id", "family"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError("Check issuer and wording")
    if len(rows) != size or not all(p.unseen(r) and r["src"] == "direct" for r in rows):
        raise ValueError("Check provenance")
    for row in rows:
        transit = row["section"] == "new"
        if transit != (row["mode"] == "transit") or transit != (row["group"] == "operator-outage"):
            raise ValueError("Check the direct operator denominator")


def by_notice(rows, packet):
    for version, observations in packet["scores"].items():
        full = partial = missed = units = extra = 0
        for r, obs in zip(rows, observations, strict=True):
            expected, warned = set(r["affected"]), set(obs["warned"])
            extra += len(warned - expected)
            if expected:
                units += len(expected & warned)
                full += expected == warned
                partial += bool(expected & warned) and expected != warned
                missed += not (expected & warned)
            tag = "hold" if obs["conditions"] and obs["held"] else "check" if packet["prompts"][version][r["id"]] else "-"
            print(version, r["id"], tag, "warned", obs["warned"], "suggested", list(obs["recommendations"]),
                  "operating", [v["id"] for v in obs["available"]], "goods", [v["id"] for v in obs["goods"]])
        print("Closure notices", version, dict(exact=full, partial=partial, missed=missed,
                                                units=units, extra_units=extra))


def run(folder=None, record=False):
    rows = p.check.fresh(banks=True)
    reference(rows)
    packet = p.preserved(rows, folder, record, p.BANKS, "assistance-banks-results",
                         versions=VERSIONS, prompts=PROMPTS, validate=p.measure)
    w.print_results(rows, packet)
    by_notice(rows, packet)
    for name, predicate in [
            ("Japanese without ambiguous service", lambda r: r["lang"] == "ja" and r["id"] != "asahikawa"),
            ("Japanese without longest list", lambda r: r["lang"] == "ja" and r["id"] != "medicalcenter"),
            ("Norwegian without Telemark", lambda r: r["lang"] == "no" and r["id"] not in ("farte", "canalboats"))]:
        subset, data = p.select(rows, packet, predicate)
        print(name, json.dumps(w.summary(subset, data), sort_keys=True))
    direct, data = p.select(rows, packet, lambda r: r["section"] == "new")
    if direct:
        print("New operator cases", len(direct), "with explicit replacement", sum(bool(r["expected"]) for r in direct))
        if not any(r["expected"] for r in direct):
            print("No positive cases. Numbered replacement performance is unestablished.")
    return rows, packet


def known_replacements(folder, versions=VERSIONS):
    """Regression sentinels. An older issuer can never join the new-operator group."""
    rows, passages = [], {}
    for batch, filename in [("arrival", "arrival-field-20261229.json"),
                            ("handoff", "handoff-field-20261229.json"), ("contexts", "contexts29.json")]:
        cases = p.audit.read("assistance-" + batch)
        texts = dict(p.check.captured(folder, filename, cases))
        for r in cases:
            if r["group"] == "operator-outage" and r["expected"]:
                rows.append(r)
                passages[r["id"]] = texts[r["id"]]
    if len(rows) != 3:
        raise ValueError("Check the earlier replacement references")
    packet = p.observations(rows, passages, versions, PROMPTS)
    print("Previously seen operators", json.dumps(w.summary(rows, packet), sort_keys=True))
    if w.changes(rows, packet)["lost"]:
        raise ValueError("Lost a correct earlier replacement decision")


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
        known_replacements(args.captures)
        w.development(args.captures, VERSIONS, PROMPTS, ("works", "dated"))
        w.archive(args.captures, VERSIONS)
