"""Recount both frozen trials offline. Optionally compare the local experiment against archived sources."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import fare_eval, request_eval, subject_eval as second, support_eval as first, try_support
from tools.condition_eval import target

require = second.require
PINS = {
    "data/subject-scores.json": "d59e8b6aa01fccb08d1ddd79e30fbadfca50b54bc2ee07c701899456e706926b",
    "tools/subject_eval.py": "dee834051db97381d964d959ad7904c0f9e0edf7bb0b28e68f64716aaa4197e5",
}


def summarize(study):
    pages, key = study.locked()
    rows = json.loads(study.RECORD.read_bytes())
    groups, totals, changes, _ = study.grade(rows, pages, key)
    c = groups["all"]
    _, raw, _, _ = study.grade(rows, pages, key, method=1)
    require(not study.release(groups, totals) and not target(c), "Release status changed")
    require(all(v["lost"] == 0 for v in totals.values()), "Earlier warnings changed")
    require(all(not v["uncertain"] for v in totals.values()), "An uncertain case changed")
    print("All", request_eval.rates(c))
    for name in ("focus", "control"):
        print(name, request_eval.rates(groups[name]))
    for name in ("neither", "both"):
        counts = totals[name]
        print(name, counts["I"], "selections, prior / three signs / subject",
              counts["old_I"], raw[name]["new_I"], counts["new_I"])
    print("New false prompts", [(s, i, name, j) for s, i, name, j, event in changes if event == "added"])
    for ctx, t in totals.items():
        if ctx in ("both", "neither"):
            continue
        require(t["new_I"] == t["old_I"] + t["gained"] and t["new_D"] == t["old_D"] + t["added"],
                "Unexpected subtraction")
    return rows, groups, totals, changes


def check_trials():
    fare_eval.pinned(PINS)
    domains = [urlsplit(u).hostname.removeprefix("www.") for s in (first, second) for u in s.SITES.values()]
    require(len(set(domains)) == len(domains) == 20, "Repeated website")
    print("First trial")
    _, prior, initial, _ = summarize(first)
    require(prior["all"]["n"] == 99 and initial["neither"]["gained"] == 14 and
            prior["all"]["added_false"] == 1, "Changed initial trial")

    print("Follow-up against the original editor")
    rows, groups, totals, changes = summarize(second)
    c = groups["all"]
    require((c["n"], c["excluded"], c["old_hits"], c["hits"], c["old_false"], c["false"]) ==
            (93, 22, 45, 51, 14, 15), "Clear pairs changed")
    require((totals["neither"]["I"], totals["neither"]["old_I"], totals["neither"]["new_I"],
             totals["both"]["old_I"], totals["both"]["new_I"]) == (200, 52, 78, 15, 22),
            "No-answer outcomes changed")
    require([x for x in changes if x[-1] == "added"] ==
            [("black", 1, "pair", 1, "added"), ("black", 1, "three", 1, "added")], "Changed false prompt")
    sources = Counter(s for s, _, name, _, event in changes if name == "rivals" and event == "gained")
    require(sum(sources.values()) == totals["neither"]["gained"] and len(sources) == 8,
            "Missing-answer gains changed")
    print("Missing-answer gains by site", dict(sources))
    print("Existing false prompts by topic", {k: groups[k]["old_false"] for k in fare_eval.TOPICS.values()})
    print(f"Precision ceiling if all original prompts stay, even at full recall "
          f"{c['n']/(c['n']+c['old_false']):.1%}")
    # 100h >= 95(h+f) gives f <= floor(h/19). Show both denominators.
    for hits in (c["hits"], c["n"]):
        print(f"At {hits} useful warnings, at most {hits//19} false would permit 95% precision.")
    for site in second.SITES:
        rest = c-groups[site]
        require(rest["hits"]*rest["old_false"] >= rest["old_hits"]*rest["false"] and rest["gained"] > 0,
                "Dependence on one website")
        print("Omit", site, request_eval.rates(rest))
    return rows


def replay(folder, rows):
    pages, key = second.locked()
    current, batches = second.select(folder)
    require(current == pages, "Page drift")
    count, misses = 0, Counter()
    for site, batch in batches.items():
        for i, (q, passages) in enumerate(batch):
            record = rows[site][i]
            for name, ids in second.CONTEXTS.items():
                lines = {str(j): passages[j] for j in ids}
                scores = {str(j): record["scores"][j] for j in ids}
                read = try_support.recorded(q, lines, {str(j): record["margins"][j] for j in ids})
                selections = [([str(j)], flags) for j, flags in zip(ids, record[name], strict=True)]
                if name == "rivals":
                    selections.append((list(lines), record["both"]))
                for selected, flags in selections:
                    base, trial = try_support.compare(q, lines, selected, scores, read)
                    require(trial["available"] and base["selected"] == tuple(selected) and
                            base["manual_review_required"] and trial["editor_warning"] == flags[0] and
                            trial["trial_warning"] == flags[2], "Comparison drift at "+site)
                    count += 1
                    if name == "pair" and key["triples"][site][i][:2] == "DI" and selected == ["0"] and flags[0]:
                        misses["comparison" if base["compare"] else "detail"] += 1
    require(count == 920 and misses == {"comparison": 4, "detail": 10}, "Changed original failures")
    print("Local comparisons", count, "original false prompts", dict(misses))


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Recheck the comparison path with archived follow-up FAQ pages")
    args = parser.parse_args()
    rows = check_trials()
    if args.local:
        replay(args.local, rows)
    for case in try_support.CASES:
        q, lines, ids, scores, margins = try_support.example(case)
        read = try_support.recorded(q, lines, margins)
        for chosen in (ids, list(lines)):
            base, trial = try_support.compare(q, lines, chosen, scores, read)
            require(trial["available"] and bool(trial["added"]) == (case == "bicycle")
                    and base["manual_review_required"], "Changed example")
    print("238 questions across two trials. Both candidates remain experimental. Default editor unchanged.")


if __name__ == "__main__":
    run()
