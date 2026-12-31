"""Bind the one-minute Boston review to the recorded case and a separate local watch."""
from contextlib import closing

from watch import LocalWatch


def require(ok, reason):
    if not ok:
        raise ValueError("Check the one-minute story. " + reason)


def build(recording, timing):
    """Fail closed if any quoted source, role, mark or timestamp changes."""
    _, conflict, later, update = recording["observations"]["maverick"]
    incident = timing["incident"]
    due = incident["due"]
    require(conflict["at"] == incident["both"] < due-1 < due < later["at"] == incident["check"],
            "Review clock or checkpoints changed")
    alerts = {str(r["lift"]): r for r in conflict["notices"]}
    require(len(alerts) == 2 and {k: str(v["id"]) for k, v in alerts.items()} ==
            {"965": "695483", "966": "695484"}, "Different notice pair")
    require(all(r["state"] == "active" and r["end"] == due and r["certainty"] == "ESTIMATED"
                for r in alerts.values()), "Different estimates")
    require("Lewis Courtyard" in alerts["966"]["header"], "Missing location in the original heading")
    arrows = {(r["from"], r["to"]) for r in conflict["links"] if r["use"] == "exit"}
    require(arrows == {("965", "966"), ("966", "965")}, "Exit directions changed")
    drafts = {r["id"]: r for r in conflict["drafts"]}
    excerpt = ["m03", "m01", "m02"]
    baseline = [key for key in excerpt if any(n in drafts[key]["text"] for n in alerts)]
    holds = [key for key in excerpt if drafts[key]["action"] == "hold"]
    require(baseline == ["m03"] and holds == ["m03", "m01"] and
            {k for k, r in drafts.items() if r["action"] == "hold"} == set(holds)
            and drafts["m02"]["action"] == "unchanged" and "Blue Line" in drafts["m02"]["text"],
            "Different draft or holds")
    for key, lift, basis in (("m03", "965", "number"), ("m01", "966", "place")):
        require(drafts[key]["basis"] == basis and drafts[key]["matched"] == [lift],
                "Draft match changed")
    require("Lewis Courtyard" in drafts["m01"]["text"], "Missing location in the draft")
    require([(r["id"], r["rank"]) for r in conflict["additional_review"]] == [("m05", 3)]
            and drafts["m05"]["retrieval"]["position"] == 3 and drafts["m05"]["action"] == "unchanged"
            and "courtyard lift" in drafts["m05"]["text"].lower() and conflict["connector"] == "connected",
            "Recheck the extra lead against the ranked list")

    # The marks at adjacent seconds are local checks. The Sprite observed 05:05 and 08:00.
    with closing(LocalWatch()) as watch:
        mark = watch.check("maverick", conflict["at"])
        require(mark["next_review"]["at"] == due and mark["status"] == "loop", "First review changed")
        watch.check("maverick", mark["at"], dict(version=mark["version"], checked=True))
        boundary = []
        for at, checked, action in ((due-1, True, "hold"), (due, False, "review")):
            s = watch.check("maverick", at)
            ids = {r["id"] for r in s["drafts"] if r["action"] == action}
            require(s["checked"] is checked and s["changed"] is not checked and set(holds) == ids,
                    "Local review no longer changes at expiry")
            require({n["id"]: n["modified"] for n in s["notices"]} ==
                    {n["id"]: n["modified"] for n in conflict["notices"]}, "New publication before expiry")
            boundary.append(dict(at=at, checked=checked, action=action))
    edits = sorted([[r["modified"], str(r["id"])] for r in update["notices"]])
    require([r[1] for r in edits] == ["695483", "695484"] and
            edits[0][0] == incident["update"] and edits[1][0] - edits[0][0] == 14 and
            incident["check"] < edits[0][0] < edits[1][0] <= update["at"] == incident["final"]
            and all("Wood Island" in n["text"] and "shuttle" in n["text"] for n in update["notices"]),
            "Recheck the two shuttle updates")
    require(incident["delay"] == edits[0][0]-due, "Gap disagrees with publications")
    return dict(excerpt=excerpt, baseline=baseline, holds=holds, lead="m05",
                boundary=boundary, edits=edits)
