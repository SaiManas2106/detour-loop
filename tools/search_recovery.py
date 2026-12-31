"""Interrupt the recorded searches locally. Never contact a provider or the writable desk."""
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import desk
from tools import confirm_sprite

REPORT = ROOT / "docs" / "search-recovery.md"
FAULTS = ("unavailable", "empty")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def recording(trace):
    # Reconstruct the original versions first. Two later review prompts
    # affect the current desk version but never overwrite the recorded trace.
    original = confirm_sprite.replay.observations(trace)
    public = json.loads(json.dumps(original))
    projected = confirm_sprite.project(trace)
    for row in projected:
        step = desk.engine.CASES[row["station"]]["times"].index(row["at"])
        state = original[row["station"]][step]
        state.pop("recorded")
        state.pop("recordedOn")
        state["version"] = row["version"]
    return public, [state for group in original.values() for state in group]


def check_failure(state, expected, fault):
    require(fault in FAULTS and state["connector"] == fault, "Wrong failure state")
    require(state["version"] and state["version"] != expected["version"], "Reused a ranked review")
    # Change only fields that depend on the absent ranking. Check all remaining
    # fields including source text, evidence, holds, rechecks, ordering and dates.
    local = deepcopy(expected)
    local.update(version=state["version"], method="", connector=fault, additional_review=[])
    for line in local["drafts"]:
        line["retrieval"] = None
        if line["action"] == "candidate":
            line["action"] = "unchanged"
    require(state == local, "Search loss changed the local decision or retained a ranking")


def exercise(path, expected, fault=None, retry=False):
    runtime = desk.Desk(path)
    counts, results = Counter(), []
    with patch.object(desk.gateway, "search") as lookup:
        for ref in expected:
            station, step = ref["station"], ref["step"]
            query = desk.engine.query_for(ref)
            cold = ref["connector"] == "connected"
            # During sustained loss even a normally reused query must try again.
            interrupt = cold if retry else bool(query)
            failing = fault if interrupt else None
            hits = sorted((d["retrieval"] for d in ref["drafts"] if d["retrieval"]),
                          key=lambda hit: hit["position"])
            lookup.reset_mock()
            lookup.side_effect = desk.gateway.GatewayError("test outage") if failing == "unavailable" else None
            lookup.return_value = [] if failing else deepcopy(hits)
            state = runtime.run(station, step)
            if failing or cold:
                lookup.assert_called_once_with(query, station)
                counts["calls"] += 1
            else:
                lookup.assert_not_called()
            if failing:
                check_failure(state, ref, fault)
                counts["failed"] += 1
            if failing and retry:
                local_version = state["version"]
                runtime = desk.Desk(path)
                lookup.reset_mock()
                lookup.side_effect = None
                lookup.return_value = deepcopy(hits)
                state = runtime.run(station, step)
                lookup.assert_called_once_with(query, station)
                require(state == ref, "First retry did not restore the full reading")
                counts["restored"] += 1
                lookup.reset_mock()
                try:
                    runtime.run(station, step, decision={"version": local_version, "checked": True})
                except ValueError as exc:
                    require("source has changed" in str(exc), "Unexpected decision error")
                    counts["rejected"] += 1
                else:
                    raise ValueError("A stale decision was accepted")
                cached = desk.Desk(path).run(station, step)
                lookup.assert_not_called()
                require(cached == dict(ref, connector="cached"), "Restored cache or review changed")
                counts["cached_again"] += 1
            if not failing or retry:
                require(state == ref, "Desk differs from the original projection")
            results.append(state)
    return results, counts


def summarize(rows, impact):
    actions = Counter()
    seen, missed, strict_misses = set(), [], []
    cases = {(c["station"], c["at"]): c for c in impact["cases"]}
    for state in rows:
        lines = state["drafts"]
        actions.update(d["action"] for d in lines)
        actions["additional"] += len(state["additional_review"])
        key = state["station"], state["at"]
        if key not in cases:
            continue
        require(key not in seen, "Repeated comparison")
        seen.add(key)
        case = cases[key]
        require(state["conflicts"] and sorted(d["id"] for d in lines) == sorted(case["methods"]["all"]),
                "Different conflict or draft")
        shortlist = {d["id"] for d in lines if d["action"] != "unchanged"}
        shortlist.update(d["id"] for d in state["additional_review"])
        method = "previous" if state["connector"] in FAULTS else "revised"
        require(sorted(shortlist) == sorted(case["methods"][method]), "Changed conflict shortlist")
        expected = set(case["expected"])
        lost = expected - shortlist
        missed.extend(lost)
        strict_misses.extend(lost - set(impact["ambiguous"]))
        actions["shortlist"] += len(shortlist)
        actions["strict"] += len((shortlist & expected) - set(impact["ambiguous"]))
        actions["all_lines"] += len(lines)
    require(seen == set(cases) and len(seen) == len(impact["cases"]), "Incomplete conflict sample")
    return dict(actions=actions, missed=sorted(missed), strict_misses=sorted(strict_misses))


def run(trace, public=None):
    original, expected = recording(trace)
    if public is not None:
        require(public == original, "Demo evidence differs from the 20 recorded checkpoints")
    impact = desk.read("impact.json")
    with tempfile.TemporaryDirectory(prefix="detour-local-") as work, patch.dict(
            os.environ, {"DETOUR_PINECONE": "hybrid"}):
        folder = Path(work)
        normal, calls = exercise(folder / "normal.db", expected)
        cold = calls["calls"]
        results = {"normal": summarize(normal, impact)}
        for fault in FAULTS:
            failed, loss = exercise(folder / (fault + ".db"), expected, fault)
            restored, retry = exercise(folder / (fault + "-retry.db"), expected, fault, retry=True)
            require(restored == normal and cold and all(retry[k] == cold for k in
                    ("failed", "restored", "rejected", "cached_again")), "Incomplete recovery")
            results[fault] = dict(sustained=summarize(failed, impact), attempts=loss["failed"],
                                  recovered=retry["restored"], stale=retry["rejected"], cache=retry["cached_again"])
    require(results["empty"] == results["unavailable"], "Investigate differing loss modes")
    require(len(impact["cases"]) == len(original), "Check the number of conflict snapshots")
    return dict(observations=len(expected), stations=len(original), searches=cold,
                ranked=sum(len(r["hits"]) for r in trace), **results)


def facts(result):
    ok = result["normal"]
    fault = result["unavailable"]
    loss = fault["sustained"]
    actions, left = ok["actions"], loss["actions"]
    require(not ok["missed"] and loss["missed"] == ["a04", "m05"] and not loss["strict_misses"],
            "Recheck the two descriptive prompts and their labels")
    require(all(actions[k] == left[k] for k in ("hold", "review", "strict", "all_lines"))
            and not left["candidate"] and not left["additional"], "Review the effect of lost search")
    return dict(holds=left["hold"], rechecks=left["review"], ranked_prompts=actions["candidate"],
                extra_prompts=actions["additional"], clear_kept=left["strict"],
                with_ranks=actions["shortlist"], without_ranks=left["shortlist"],
                all_lines=left["all_lines"], retries=sum(result[f]["recovered"] for f in FAULTS),
                rejects=sum(result[f]["stale"] for f in FAULTS), attempts=fault["attempts"])


def report(result):
    f = facts(result)
    return f"""# What happens if search goes down?

[Open Maverick and choose 05:05](https://saimanas2106.github.io/detour-loop/demo/#boston) · [Add Pinecone ranks](https://saimanas2106.github.io/detour-loop/demo/#evidence) · [See the original search trace](../data/sprite-trace.json)

**The editor still sees both holds.** One line names a lift. Another names the Lewis Courtyard entrance. A third describes the lift at the east end of the platform without giving its number. Without a ranking, the desk stops suggesting that third line. The line remains in the full draft. Check it manually or retry the search before treating the review list as complete.

## What changes in the first reading list?

At each station's conflict, compare the same {f['all_lines']} fictional lines across {result['stations']} drafts. The desk checks numbers and places locally. A local rule can bring forward an extra description when the first two search results already match.

| Conflict snapshot | Lines to read first | Clear lines included under stricter labels | Originally labeled lines absent from the list |
|---|---:|---:|---|
| Recorded ranking | {f['with_ranks']} | {f['clear_kept']} | None |
| Connector error | {f['without_ranks']} | {f['clear_kept']} | Maverick m05 and Assembly a04 |
| Empty result | {f['without_ranks']} | {f['clear_kept']} | Maverick m05 and Assembly a04 |
| After retry | {f['with_ranks']} | {f['clear_kept']} | None |

Both missing lines describe a lift without identifying it. At Assembly the clue is the paid lobby. The [stricter labels](../data/impact.json) treat both as ambiguous. A simple local rule also surfaced both in the [original comparison](impact.md). The value shown here is a visible extra check and a recoverable review. No staff-time or passenger outcomes were measured.

## What survives across the whole watchlist?

Across {result['observations']} historical checkpoints, the desk kept **{f['holds']} holds and {f['rechecks']} rechecks** in both sustained failures. Each decision counts once per draft line and checkpoint. The same line can recur. Each run lost {f['ranked_prompts']} ordinary candidate prompts and {f['extra_prompts']} supplementary prompts. These totals use all checkpoints, unlike the table above.

* **Normal.** A local substitute returns the recorded response only for the expected station and query. The test compares the full desk result, including all {result['ranked']} ranked appearances, to the reconstruction. It checks which requests hit the cache or skip search.
* **Sustained.** Each fault starts with a fresh SQLite database. The {result['searches']} usual first searches become {f['attempts']} attempts because the desk never caches a failed or empty result. Check all source changes, evidence, holds, rechecks and deadlines against the baseline. Require all ranks and search prompts to disappear.
* **Interrupted.** At each first lookup in two separate sweeps, inject an error or empty result. Reopen the desk on the same database and retry before advancing. **{f['retries']} of {2 * result['searches']} retries** matched the full result. The desk rejected **{f['rejects']} stale review attempts** made with the earlier version. Reopening the desk again reused the restored ranking without a new lookup or an inherited review mark.

Run `python -B tools/search_recovery.py` from the repository root. The [test plan](platform-plan.md#checks) and [code](../tools/search_recovery.py) describe the fault placement. The test uses local files, simulated errors and archived results. It does not measure network uptime, provider recovery speed or live equipment status. See the [private Sprite verification](verification.md) for what ran on Fly.
"""


def verify(trace, public=None):
    results = run(trace, public)
    require(report(results) == REPORT.read_text(encoding="utf-8"), "Reconcile the search recovery report")
    return facts(results)


if __name__ == "__main__":
    print(json.dumps(verify(desk.read("sprite-trace.json")), indent=2))
