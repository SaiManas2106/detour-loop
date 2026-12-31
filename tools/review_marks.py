"""Rehearse an editor's review across versions in an isolated, offline copy of the real desk."""
from collections import Counter
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import search_recovery as recovery

desk = recovery.desk
require = recovery.require
REPORT = ROOT / "docs" / "review-marks.md"


def source(state):
    """What a poller could see in the published notices, before computing their time state."""
    notices = state["notices"]
    fields = {n["id"]: {k: v for k, v in n.items() if k != "state"} for n in notices}
    require(len(fields) == len(notices), "Repeated source ID")
    return fields


def actions(state):
    return {d["id"]: d["action"] for d in state["drafts"]}


def transition(prev, now):
    require(prev["station"] == now["station"] and now["step"] == prev["step"] + 1 and
            prev["at"] < now["at"] and prev["version"] != now["version"], "Check adjacent observations")
    a, b = source(prev), source(now)
    left, right = actions(prev), actions(now)
    require(left.keys() == right.keys(), "Different draft versions")
    if a.keys() != b.keys():
        cause = "alert set"
    elif a != b:
        cause = "publication"
    else:
        previous = {n["id"]: n["state"] for n in prev["notices"]}
        changed = [n for n in now["notices"] if previous[n["id"]] != n["state"]]
        require(changed and all(previous[n["id"]] == "active" and n["state"] == "elapsed"
                                and n["certainty"] == "ESTIMATED" and prev["at"] < n["end"] <= now["at"]
                                for n in changed), "Clock transition needs an observed estimate boundary")
        cause = "clock"
    return dict(station=now["station"], step=now["step"], cause=cause,
                changed=[k for k in left if (left[k], right[k]) == ("hold", "review")],
                retained=[k for k in left if (left[k], right[k]) == ("review", "review")],
                same_status=prev["status"] == now["status"])


def exercise(path, expected):
    # Populate only the recorded hits in this temporary database. No live credentials or calls.
    states, _ = recovery.exercise(path, expected)
    checks = Counter()
    changes = []
    with patch.object(desk.gateway, "search", side_effect=AssertionError("Unexpected search")):
        prior = {}
        for state in states:
            station, i = state["station"], state["step"]
            earlier = prior.setdefault(station, [])
            require(i == len(earlier) and not state["checked"], "Wrong watchlist order")
            restored = dict(state, connector="cached" if state["connector"] == "connected" else state["connector"])
            runtime = desk.Desk(path)
            require(runtime.run(station, i) == restored, "Review inherited from another version")
            if earlier:
                changes.append(transition(earlier[-1], state))
            for old in earlier:
                try:
                    runtime.run(station, i, decision=dict(version=old["version"], checked=True))
                except ValueError as exc:
                    require("source has changed" in str(exc), "Unexpected reason for a rejected mark")
                else:
                    raise ValueError("An older review was applied to the new observation")
                require(runtime.run(station, i) == restored, "A rejected save altered the desk")
                checks["rejected"] += 1
            accepted = runtime.run(station, i, decision=dict(version=state["version"], checked=True))
            require(accepted == dict(restored, checked=True), "Review changed the recommendation")
            require(desk.Desk(path).run(station, i) == accepted, "Reopening lost the matching mark")
            checks["persisted"] += 1
            earlier.append(state)
        # Revisit history after the last update, undo each mark and check earlier marks are independent.
        for state in reversed(states):
            station, i = state["station"], state["step"]
            runtime = desk.Desk(path)
            require(runtime.run(station, i)["checked"], "Later review changed a historical mark")
            runtime.run(station, i, decision=dict(version=state["version"], checked=False))
            require(not desk.Desk(path).run(station, i)["checked"], "Undo did not stick")
            checks["undone"] += 1
    clocks = [r for r in changes if r["cause"] == "clock"]
    stats = dict(checks, changes=len(changes), stations=len(prior), published=len(changes)-len(clocks),
                 clocks=len(clocks), moved=sum(len(r["changed"]) for r in clocks),
                 retained=sum(len(r["retained"]) for r in clocks),
                 same=sum(r["same_status"] for r in changes))
    return dict(stats=stats, transitions=changes)


def verify(trace=None):
    if trace is None:
        trace = desk.read("sprite-trace.json")
    _, expected = recovery.recording(trace)
    with tempfile.TemporaryDirectory(prefix="detour-practice-") as work, patch.dict(
            os.environ, {"DETOUR_PINECONE": "hybrid"}):
        return exercise(Path(work) / "practice.db", expected)


def report(result):
    s = result["stats"]
    lines = ["# Which review marks should carry forward?", "",
             "[Try the Boston replay](https://saimanas2106.github.io/detour-loop/demo/#boston) · [Recorded Sprite results](../data/sprite-trace.json) · [Run the local check](../tools/review_marks.py)", "",
             "At Maverick, an editor checks the two lines held at 05:05. By the 08:00 observation the estimates have expired. Neither alert has been edited. The same two instructions still need verification. The previous mark belongs to 05:05. At 10:15 the notices mention a shuttle and the editor has a new question to check.", "",
             "## What would a watcher that only checks publications miss?", "",
             f"Across {s['stations']} historical Boston examples, {s['changes']} consecutive changes followed the first observation at each station. Watching all published fields including timestamps would flag {s['published']}. The remaining **{s['clocks']} changes came from the clock alone**. In each, at least one estimate had expired. An expiry calls for a fresh check and cannot establish a reopening.", "",
             "| Station | Lines moving from hold to recheck | Lines already under review |",
             "|---|---|---|"]
    for row in result["transitions"]:
        if row["cause"] == "clock":
            lines.append(f"| {row['station'].replace('-', ' ').title()} | {', '.join(row['changed']) or 'None'} | {', '.join(row['retained']) or 'None'} |")
    lines += ["", f"That is **{s['moved']} lines moving from hold to recheck** and {s['retained']} already under review. The hold and recheck labels are editor prompts. Neither publishes anything. Across all transitions, {s['same']} kept the same overall status despite a change in evidence.", "",
              "## Can an old save close a newer review?", "",
              f"* **Same version.** All {s['persisted']} marks survived reopening the local SQLite desk. Marking a version changed no draft recommendation.",
              f"* **Later version.** The desk rejected all {s['rejected']} attempts to save an earlier mark against a later version at the same station. No rejection changed a line or checked the later version.",
              f"* **Return to history.** All {s['undone']} marks could be undone independently, newest first. Historical decisions stay attached to their own version.", "",
              "Run `python -B tools/review_marks.py` from the repository root. The test replays the saved Sprite rankings through the current desk in a temporary database. It tries every earlier-to-later pair within a station. The browser simulates marks in memory and clears them on reload. No browser actions reach the private Sprite.", "",
              "These are deliberately chosen historical examples and fictional bulletin lines. The counts measure observable state changes and software behavior. They cannot establish typical frequency, staff time saved or performance at unfamiliar operators.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    data = verify()
    require(REPORT.read_text(encoding="utf-8") == report(data), "Review the evidence sheet")
    print(json.dumps(data["stats"], sort_keys=True))
