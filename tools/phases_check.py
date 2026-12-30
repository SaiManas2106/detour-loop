"""Audit staggered lift closures and access restrictions with frozen comparison endpoints."""
import argparse
from itertools import permutations, product
import json
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import banks_check as b

p, w = b.p, b.w
VERSIONS = (("before", p.reader.predict_assignments), ("current", p.reader.predict_phases))


def swaps(predict=p.reader.predict_phases):
    """Generated checks expose date permutations that a set of IDs cannot detect."""
    weights = p.reader.load()
    tested = 0
    for first, second in permutations(("０１", "2", "④", "⑮", "09", "２２"), 2):
        for sep, join in product(("～", "から"), ("、", "。期間中は")):
            def line(a, z, start, end):
                return (f"駅エレベーター{a}号機は１０月{start}日{sep}{end}日運転停止"
                        f"{join}{z}号機をご利用ください。")
            source = line(first, second, 1, 7) + line(second, first, 8, 15)
            draft = line(second, first, 1, 7) + line(first, second, 8, 15)
            a, z = (predict(t, weights) for t in (source, draft))
            ids = tuple(unicodedata.normalize("NFKC", x) for x in (first, second))
            phases = [(v["closed"], v["use"]) for v in a.get("work_windows", [])]
            verdict = p.reader.compare_draft(source, draft, a, z)
            if (phases != [ids, ids[::-1]] or a["model"] != z["model"]
                    or not verdict["hold"] or verdict.get("phase_check") !=
                    dict(changed=True, missing=2, added=2, undated=False)):
                raise ValueError(f"Check swap {source!r}")
            tested += 1
    print("Fictional date swaps checked", tested)


def pairings(rows, folder, record):
    """Preserve even an incorrect date link without publishing source wording."""
    name = "assistance-phases-pairs"
    if folder:
        weights = p.reader.load()
        proof = {}
        for key, text in p.check.captured(folder, p.PHASES, rows):
            proof[key] = p.reader.predict_phases(text, weights).get("work_windows", [])
        if record:
            with (ROOT / "data" / (name + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(proof, out, indent=2)
                out.write("\n")
        if proof != p.audit.read(name):
            raise ValueError("Check phase-level observations")
    proof = p.audit.read(name)
    if list(proof) != [r["id"] for r in rows]:
        raise ValueError("Check phase observation coverage")
    print("Explicit substitution pairs expected 0. Extra pairs", sum(map(len, proof.values())))


def run(folder=None, record=False):
    rows = p.check.fresh(phases=True)
    fresh = [r for r in rows if p.unseen(r)]
    b.reference(fresh, size=9)
    related = [r["id"] for r in rows if r["section"] == r["mode"] == "related"]
    if related != ["shintetsu", "kqroof"] or len(rows) != len(fresh) + 2:
        raise ValueError("Check related publishers")
    packet = p.preserved(rows, folder, record, p.PHASES, "assistance-phases-results",
                         versions=VERSIONS, prompts=b.PROMPTS, validate=p.measure)
    pairings(rows, folder, record)
    other, comparison = p.select(rows, packet, lambda r: not p.unseen(r))
    print("Related publisher only", json.dumps(w.summary(other, comparison), sort_keys=True))
    b.by_notice(other, comparison)
    rows, packet = p.select(rows, packet, p.unseen)
    print("All new", json.dumps(w.summary(rows, packet), sort_keys=True))
    w.print_results(rows, packet)
    b.by_notice(rows, packet)
    # Recount from raw warnings. Preserved label-dependent misses must not change.
    for version, observations in packet["scores"].items():
        hits = total = 0
        for r, obs in zip(rows, observations, strict=True):
            restricted = set(r["affected"]) | ({"3"} if r["id"] == "narimasu" else set())
            hits += len(restricted.intersection(obs["warned"]))
            total += len(restricted)
        print("Including bicycle access", version, hits, "of", total)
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
    earlier = p.check.fresh(assignments=True)
    texts = dict(p.check.captured(folder, p.ASSIGNMENTS, earlier))
    data = p.observations(earlier, texts, VERSIONS, b.PROMPTS)
    frozen = p.audit.read("assistance-assignments-results")
    if any(data[k]["before"] != frozen[k]["current"] for k in ("scores", "prompts")):
        raise ValueError("Frozen endpoint changed")
    part, packet = p.select(earlier, data, lambda r: p.unseen(r) and r["src"] == "direct" and r["lang"] == "ja")
    print("Development Japanese direct", json.dumps(w.summary(part, packet), sort_keys=True))
    for key, text in texts.items():
        phases = p.reader.predict_phases(text, p.reader.load()).get("work_windows", [])
        if phases:
            print("Earlier pairs", key, [(v["closed"], v["use"], len(v["date_spans"])) for v in phases])
    b.known_replacements(folder, VERSIONS)
    w.development(folder, VERSIONS, b.PROMPTS, ("works", "dated", "banks", "sections", "ranges", "assignments"))
    w.archive(folder, VERSIONS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    if (args.record or args.development) and not args.captures:
        parser.error("Provide the original private captures")
    swaps()
    run(args.captures, args.record)
    if args.development:
        development(args.captures)
