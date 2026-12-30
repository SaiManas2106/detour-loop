"""Score passenger instructions independently of non-passenger uses and places."""
import argparse
from collections import Counter
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import access_check as bench, passenger_cases
from tools.access_check import audit, reader, operator_gate, regional, archived, captured
from tools.omission_check import boston

VERSIONS = (("before", reader.predict_before_purpose), ("current", reader.predict_scoped))


def fresh(*, followup=False, groups=False, layout=False, roles=False, clauses=False, handoff=False,
          arrival=False, paragraphs=False, scope=False, conditions=False, multilingual=False, linked=False,
          assistance=False, advice=False, cues=False, nordic=False, priority=False, detours=False,
          travel=False, works=False, dated=False, banks=False, sections=False, ranges=False, assignments=False,
          phases=False, staggered=False):
    phases = phases or staggered
    assignments = assignments or phases
    ranges = ranges or assignments
    sections = sections or ranges
    banks = banks or sections
    dated = dated or banks
    works = works or dated
    travel = travel or works
    detours = detours or travel
    priority = priority or detours
    nordic = nordic or priority
    cues = cues or nordic
    advice = advice or cues
    assistance = assistance or advice
    linked = linked or assistance
    multilingual = multilingual or linked
    conditions = conditions or multilingual
    scope = scope or conditions
    paragraphs = paragraphs or scope
    arrival = arrival or paragraphs
    handoff = handoff or arrival
    clauses = clauses or handoff
    roles = roles or clauses
    layout = layout or roles
    known, _ = audit.audit()
    for batch in ("sources", "transfer", "dsb", "regions", "boundaries", "translation",
                  "passages", "confirmation", "entrances", "windows", "revision", "qualification", "access"):
        operator_gate.screen_batch(known, audit.read("assistance-" + batch))
    rows = audit.read("assistance-passenger")
    if followup or groups or layout:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-contexts")
    if groups or layout:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-groups")
    if layout:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-layout")
    if roles:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-roles")
    if clauses:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-clauses")
    if handoff:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-handoff")
    if arrival:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-arrival")
    if paragraphs:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-paragraphs")
    if scope:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-scope")
    if conditions:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-conditions")
    if multilingual:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-multilingual")
    if linked:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-linked")
    if assistance:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-actions")
    if advice:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-advice")
    if cues:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-cues")
    if nordic:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-nordic")
    if priority:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-priority")
    if detours:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-detours")
    if travel:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-travel")
    if works:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-works")
    if dated:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-dated")
    if banks:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-banks")
    if sections:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-sections")
    if ranges:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-ranges")
    if assignments:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-assignments")
    if phases:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-phases")
    if staggered:
        operator_gate.screen_batch(known, rows)
        rows = audit.read("assistance-staggered")
    for label, check in zip(rows, operator_gate.screen_batch(known, rows), strict=True):
        if label["review"] != check["review"] or (label["section"] == "new") != (not check["review"]):
            raise ValueError("Check prior exposure for " + label["id"])
    return rows


def earlier():
    rows = bench.fresh()
    for r in rows:
        r.update(goods=["6"] if r["id"] == "freight" else [], staff=[])
    return rows


def observe(row, text, predict, weights):
    data = predict(text, weights)
    out = bench.reading(row, text, lambda *_: data, weights)
    for role in ("goods", "staff"):
        out[role] = data.get(role, [])
        for item in out[role]:
            a, b = item["span"]
            printed = unicodedata.normalize("NFKC", text[a:b]).upper()
            if not (0 <= a < b <= len(text)) or bench.printed_key(printed) != item["id"]:
                raise ValueError("Check exclusion span " + row["id"])
    return out


def evaluate(rows, text, versions=VERSIONS):
    weights = reader.load()
    return {name: [observe(r, text[r["id"]], predict, weights) for r in rows] for name, predict in versions}


def replay(rows, folder, name, versions=VERSIONS):
    return evaluate(rows, dict(captured(folder, name, rows)), versions)


def synthetic(make=passenger_cases.cases, versions=VERSIONS):
    rows = list(make())
    texts = {r["id"]: r["text"] for r in rows}
    if len(set(texts.values())) != len(rows):
        raise ValueError("Duplicate fictional input")
    return rows, evaluate(rows, texts, versions)


def measure(rows, observations):
    results = bench.measure(rows, observations)
    for role in ("goods", "staff"):
        correct = extra = missed = 0
        for row, obs in zip(rows, observations, strict=True):
            if role not in row:
                continue
            want, got = set(row[role]), {v["id"] for v in obs[role]}
            correct += len(want & got)
            extra += len(got - want)
            missed += len(want - got)
        results[role] = [correct, extra, missed]
    return results


def compare(rows, results):
    bench.previous.compare(rows, results["before"], results["current"])
    for row, before, current in zip(rows, results["before"], results["current"], strict=True):
        truth = {audit.digest(bench.normalized(s)) for s in row["locations"]}
        old = {p["digest"] for p in before["locations"]}
        new = {p["digest"] for p in current["locations"]}
        if (truth & old) - new:
            raise ValueError("Lost a correct location " + row["id"])


def report(rows, results, title):
    compare(rows, results)
    for name in results:
        print(title, name, measure(rows, results[name]))


def history(folder):
    files, samples = archived(folder, ("windows29.json", "revision29.json", "qualification29.json", "access29.json"))
    changes = Counter()
    weights = reader.load()
    losses = []
    for t in sorted(samples):
        a, b = [predict(t, weights) for _, predict in VERSIONS]
        if a == b:
            continue
        changes["changed texts"] += 1
        for name, items in (("recommended", lambda d: set(d["model"])),
                            ("affected", lambda d: {m["id"] for m in d["affected"]}),
                            ("conditions", lambda d: set(map(tuple, d["condition_spans"])))):
            old, new = items(a), items(b)
            if old - new:
                losses.append((audit.digest(t), name, sorted(old - new)))
            changes["added " + name] += len(new - old)
            changes["lost " + name] += len(old - new)
    print(files, "files", len(samples), "distinct inputs", dict(changes))
    error = next(r for r in earlier() if r["id"] == "freight")
    if losses != [(error["sha256"], "recommended", error["goods"])]:
        raise ValueError("Review archive differences", losses[:5])


def run(args):
    if args.fresh:
        rows, results = fresh(), audit.read("assistance-passenger-results")
        if args.captures and replay(rows, args.captures, "passenger29.json") != results:
            raise ValueError("Fresh replay differs")
        for group in sorted({r["section"] for r in rows}):
            ix = [i for i, r in enumerate(rows) if r["section"] == group]
            report([rows[i] for i in ix], {k: [v[i] for i in ix] for k, v in results.items()}, group)
        for version, obs in results.items():
            direct = regional.measure([(r, o) for r, o in zip(rows, obs, strict=True) if not r["review"]])
            print("Direct operator disruptions", version, direct["n"], "precision", direct["precision"],
                  "recall", direct["recall"])
        return

    report(*synthetic(), "Invented")
    report(*synthetic(bench.access_cases.cases), "Earlier patterns")
    rows, results = earlier(), audit.read("assistance-passenger-retest")
    report(rows, results, "Earlier real")
    if args.captures:
        if replay(rows, args.captures, "access29.json") != results:
            raise ValueError("Earlier real readings differ")
        previous = bench.earlier()
        report(previous, replay(previous, args.captures, "qualification29.json"), "Previous 12")
    for name, scores in boston(VERSIONS).items():
        print("Boston", name, scores["correct"], "correct", scores["warnings"], "warnings")
    if args.history:
        history(args.history)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fresh", action="store_true")
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", type=Path)
    run(cli.parse_args())
