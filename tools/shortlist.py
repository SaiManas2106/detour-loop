"""Reconstruct five first reading lists from the same five conflict snapshots. No live calls."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import ALIASES

KEYWORD = re.compile(r"\b(?:lift|elevator)s?\b", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(key):
    return json.loads((ROOT / "data" / (key + ".json")).read_bytes())


def tally(chosen, clear):
    return {"opened": len(chosen), "found": len(chosen & clear), "other": len(chosen - clear),
            "missed": sorted(clear - chosen)}


def calculate(recording=None):
    """Literal ID/word search is independent of the curated place list and recorded rankings."""
    labels = read("retrieval")
    impact = read("impact")
    trace = read("sprite-trace")
    alerts = read("advisories")
    drafts = read("bulletins")
    ambiguous = set(impact["ambiguous"])
    require(ambiguous == set(labels["ambiguous_review"]), "Ambiguous references changed")
    if recording is not None:
        require(recording["research"]["impact"] == impact, "Demo and review lists differ")
    stations, clear, inventory = {}, set(), set()
    selected = {k: set() for k in ("number", "keyword", "place", "revised", "simple")}
    for case in impact["cases"]:
        key, at = case["station"], case["at"]
        view = labels["stations"][key]
        runs = [r for r in trace if r["station"] == key]
        require(key not in stations and len(runs) == 4, "Expected four observations per draft")
        run = runs[1]
        require(at == view["at"] == run["at"] and run["connector"] == "connected" and
                run["version"] == case["version"], "Wrong search observation")
        latest = {}
        for notice in sorted(alerts, key=lambda a: a["modified"]):
            if notice["station"] == key and notice["modified"] <= at:
                latest[notice["id"]] = notice
        require(len(latest) == 2 and all(r["closed"] is None and r["start"] <= at < r["end"]
                                        for r in latest.values()), "Expected two active notices")
        units = {r["lift"]: r for r in latest.values()}
        pool = {r["id"]: r["text"] for r in drafts if r["station"] == key}
        hits = {hit["id"]: hit for hit in run["hits"]}
        require(len(pool) == len(hits) == view["total"] and set(pool) == set(hits) and
                not inventory.intersection(pool), "Wrong search pool")
        inventory.update(pool)
        expected = set(view["expected"])
        require(expected <= set(pool) and expected == set(case["expected"]), "Wrong station labels")
        clear.update(expected - ambiguous)

        current = {k: set() for k in selected}
        # Map a literal place back to the notice header only when the match is unique.
        # A local alias such as "garage lift" can point to more than one unit.
        places = {}
        for line, text in pool.items():
            printed = set(re.findall(r"\b\d+\b", text))
            if printed & units.keys():
                current["number"].add(line)
            if KEYWORD.search(text):
                current["keyword"].add(line)
            if line in current["number"]:
                continue
            aliases = {lift: term for lift, terms in ALIASES.get(key, {}).items() if lift in units
                       for term in terms if re.search(r"\b" + re.escape(term) + r"\b", text, re.I)}
            if aliases:
                words = set(aliases.values())
                require(len(words) == 1, "Different aliases in the same example")
                term = words.pop()
                if line not in ambiguous:
                    require(len(aliases) == 1 and term in units[next(iter(aliases))]["header"].lower(),
                            "Clear place lacks a unique source heading")
                places[line] = {"term": term, "lifts": sorted(aliases)}
        current["place"] = current["number"] | set(places)
        current["simple"] = current["place"] | {
            line for line in current["keyword"] if not re.search(r"\d", pool[line])}
        base = set(run["held"] + run["recheck"] + run["suggestions"])
        require(base == current["place"] and set(run["held"]) == expected - ambiguous,
                "Recheck which clear matches were held")
        changes = [r for r in impact["changes"] if r["station"] == key and r["step"] == 1]
        leads = {r["id"] for r in changes}
        require(leads <= ambiguous and not leads & base and
                all(hits[r["id"]]["position"] == r["rank"] == 3 for r in changes),
                "A ranked lead is missing or became a hold")
        current["revised"] = base | leads
        for method, lines in current.items():
            if method != "keyword":
                require(lines == set(case["methods"][method]), "Changed shortlist for " + method)
            selected[method].update(lines)
        if recording is not None:
            snap = recording["observations"][key][1]
            require(all(snap[k] == run[k] for k in ("at", "version", "connector", "status")),
                    "Mismatched snapshot")
            require(len(snap["notices"]) == len(latest) and {n["id"] for n in snap["notices"]} == set(latest)
                    and all(all(n[k] == latest[n["id"]][k] for k in
                                ("header", "lift", "modified", "start", "end")) for n in snap["notices"]),
                    "A notice heading or date differs from the original")
            require(len(snap["drafts"]) == len(pool) and {d["id"]: d["text"] for d in snap["drafts"]} == pool,
                    "A draft changed")
            for d in snap["drafts"]:
                line = d["id"]
                require(d["retrieval"] == hits[line], "Saved ranks and demo differ")
                if line in places:
                    require(d["basis"] == "place" and sorted(d["matched"]) == places[line]["lifts"],
                            "Place points to the wrong lift")
                action = "hold" if line in run["held"] else "review" if line in run["recheck"] else "unchanged"
                require(d["action"] == action, "Editor action changed")
            require(snap["additional_review"] == [{k: r[k] for k in ("id", "rank", "reason")} for r in changes],
                    "Ranked lead drift")
        stations[key] = {"places": places, "keywords": sorted(current["keyword"])}
    require(len(stations) == 5 and len(inventory) == len(drafts) == 22 and len(clear) == 9 and
            selected["revised"] == clear | ambiguous == selected["simple"], "Reconcile the five examples")
    totals = {k: tally(lines, clear) for k, lines in selected.items()}
    return {"stations": stations, "totals": totals, "clear": len(clear), "lines": len(inventory)}


def check_report(report, text):
    names = {
        "number": "Affected lift numbers", "keyword": "Lift or elevator keywords",
        "place": "Numbers and local places", "revised": "Add recorded Pinecone leads",
        "simple": "Add unnumbered equipment mentions instead",
    }
    for key, name in names.items():
        row = report["totals"][key]
        missed = ", ".join(row["missed"]) or "None"
        line = (f"| {name} | {row['opened']} | {row['found']} of {report['clear']} | "
                f"{row['other']} | {missed} |")
        require(text.splitlines().count(line) == 1, "Check the comparison table for " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="include the per-station matches")
    args = parser.parse_args()
    result = calculate()
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print("Five fictional drafts |", result["lines"], "lines |", result["clear"], "clear labels")
    for method, row in result["totals"].items():
        print(method, "| opened", row["opened"], "| clear", row["found"], "| other", row["other"],
              "| missed", ", ".join(row["missed"]) or "none")
    print("Fixed historical checkpoints. Local place names. No staff-time or unseen-operator estimate.")


if __name__ == "__main__":
    main()
