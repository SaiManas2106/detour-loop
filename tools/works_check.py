"""Audit first readings separately by task, with paired ID and prompt comparisons."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import norwegian_actions
from tools import priority_check as p

VERSIONS = (("before", p.reader.predict_routes), ("current", p.reader.predict_works))
PROMPTS = {"before": p.passenger_priority.cue, "current": norwegian_actions.cue}


def found(row, obs):
    for name in set(row["expected"]) & set(obs["recommendations"]):
        yield ("use", name)
    for name in set(row["affected"]) & set(obs["warned"]):
        yield ("warning", name)
    for name in set(row.get("available", [])) & {i["id"] for i in obs["available"]}:
        yield ("available", name)
    if row["condition"] and obs["conditions"] and obs["held"]:
        yield ("hold", "")


def changes(rows, packet):
    """Count swapped correct items as gains AND losses, even when totals match."""
    gains, losses, differences = Counter(), Counter(), []
    for row, a, b in zip(rows, *[packet["scores"][k] for k in PROMPTS], strict=True):
        if not row["id"] == a["id"] == b["id"]:
            raise ValueError("Check passage pairing")
        old, new = (set(found(row, obs)) for obs in (a, b))
        gains.update(role for role, _ in new-old)
        losses.update(role for role, _ in old-new)
        differences.append(Counter(k for k, _ in new))
        differences[-1].subtract(k for k, _ in old)
    bounds = {}
    if len(rows) > 1:
        for role in gains.keys() | losses.keys():
            delta = gains[role] - losses[role]
            remaining = [delta - d[role] for d in differences]
            bounds[role] = [min(remaining), max(remaining)]
    return dict(gained=gains, lost=losses, change_without_one=bounds)


def summary(rows, packet):
    report = p.measure(rows, packet)
    for version, observations in packet["scores"].items():
        counts = p.check.measure(rows, observations)
        report[version].update({k: counts[k] for k in
            ("correct", "extra_affected", "warnings", "unflagged", "available")})
        report[version].update(missed_ids=counts["missed"], extra_ids=counts["extra"])
    report["paired"] = changes(rows, packet)
    return report


def print_results(rows, packet):
    for mode in sorted({r["mode"] for r in rows}):
        selected, data = p.select(rows, packet, lambda r: r["mode"] == mode)
        print(mode, len(selected), json.dumps(summary(selected, data), sort_keys=True))
    for language in sorted({r["lang"] for r in rows}):
        selected, data = p.select(rows, packet, lambda r: r["lang"] == language)
        print(language, len(selected), json.dumps(summary(selected, data), sort_keys=True))


def development(folder, versions=VERSIONS, prompts=PROMPTS, additional=()):
    totals = Counter()
    for batch in (*p.EARLIER, "priority", "detours", "travel", *additional):
        rows = p.audit.read("assistance-" + batch)
        filename = {"works": p.WORKS, "dated": p.DATED, "banks": p.BANKS,
                    "sections": p.SECTIONS, "ranges": p.RANGES,
                    "assignments": p.ASSIGNMENTS, "phases": p.PHASES}.get(batch, batch + "-field-20261229.json")
        texts = dict(p.check.captured(folder, filename, rows))
        packet = p.observations(rows, texts, versions, prompts)
        metrics = p.measure(rows, packet)
        delta = changes(rows, packet)
        if metrics["lost"] or delta["lost"]:
            raise ValueError("Lost a previously correct decision in " + batch)
        totals.update(passages=len(rows), gained=metrics["gained"], lost=metrics["lost"])
        for name in prompts:
            totals.update({name + "_" + k: v for k, v in metrics[name].items()})
        print(batch, len(rows), json.dumps(delta, sort_keys=True))
        if batch in ("priority", "travel", "works", "dated"):
            for lang in ("ja", "no"):
                part, pair = p.select(rows, packet, lambda r: p.unseen(r) and r["lang"] == lang)
                if part:
                    print(batch, lang, json.dumps(summary(part, pair), sort_keys=True))
    print("Development only", json.dumps(totals, sort_keys=True))


def archive(folder, versions=VERSIONS):
    """An unlabelled stability check, never an accuracy denominator."""
    _, texts = p.advice_check.previous(folder)
    weights = p.reader.load()
    changes = Counter()
    for text in sorted(texts):
        a, b = [predict(text, weights) for _, predict in versions]
        for field in ("model", "affected", "availability", "condition_spans", "goods", "staff"):
            def values(result):
                return {v["id"] if isinstance(v, dict) else tuple(v) if isinstance(v, list) else v
                        for v in result.get(field, [])}
            old, new = values(a), values(b)
            if old != new:
                changes[field + "_removed"] += len(old - new)
                changes[field + "_added"] += len(new - old)
                print("Changed", field, p.audit.digest(text)[:12], sorted(old-new), sorted(new-old))
    print("Earlier texts", len(texts), json.dumps(changes, sort_keys=True))


def run(folder=None, record=False):
    rows = p.check.fresh(works=True)
    for field in ("agency", "pattern", "sha256", "id", "family"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError("Repeated issuer, family or wording")
    if len(rows) != 19 or not all(p.unseen(r) for r in rows):
        raise ValueError("Check earlier exposure")
    packet = p.preserved(rows, folder, record, p.WORKS, "assistance-works-results",
                         versions=VERSIONS, prompts=PROMPTS, validate=p.measure)
    print_results(rows, packet)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--development", action="store_true")
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    if (args.record or args.development or args.archive) and not args.captures:
        parser.error("Provide the original private captures")
    run(args.captures, args.record)
    if args.development:
        development(args.captures)
    if args.archive:
        archive(args.captures)
