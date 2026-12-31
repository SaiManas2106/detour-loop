"""Connect the 05:05 Boston decision to the later, separate question and reuse trials."""
from hashlib import sha256
import json

from tools import evidence_audit, shift_audit as audit

RECEIPT = "6c8ba71d2004f9b8918a01552755b365fb12b96d43a0e68b244f8233c4866767"


def require(ok, message):
    if not ok:
        raise ValueError("Check the Boston handoff. " + message)


def build(recording):
    raw = audit.RESULT.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == RECEIPT, "The original rankings changed")
    result, state = audit.replay(json.loads(raw))
    bundle, key = audit.locked()
    pools = bundle["pools"]
    texts = {line: row["text"] for pool, _ in pools.values() for line, row in pool.items()}
    snapshot = recording["observations"]["maverick"][1]
    drafts = {r["id"]: r for r in snapshot["drafts"]}
    require(len(texts) == 114 and set(drafts) == set(pools["maverick"][0])
            and all(row["text"] == texts[line] for line, row in drafts.items()),
            "The two recordings use different drafts")
    lead = drafts["m01"]
    require(lead["action"] == "hold" and lead["matched"] == ["966"] and lead["basis"] == "place"
            and any(str(n["id"]) == "695484" and n["lift"] == "966" and n["state"] == "active"
                    and "Lewis Courtyard" in n["header"] for n in snapshot["notices"]),
            "Recheck the original entrance hold")
    questions = {k: dict(station=q["station"], question=q["query"], expected=key[k],
                         order=result["orders"][k]) for k, q in sorted(bundle["questions"].items())}
    example = questions["N49"]
    require(example["station"] == "maverick" and example["expected"] == ["m01", "m06"]
            and example["order"]["text"] == ["m06"]
            and example["order"]["meaning"] == example["order"]["local"] == ["m06", "m01"],
            "Recheck the fare and entrance comparison")
    uses = {k: dict(name=name, lines=lines) for k, (name, lines) in audit.capture.USES.items()}
    require(state["reused"] == 60 and set(state["trials"]) == set(drafts)
            and state["trials"]["m01"]["reopened"] == ["phone", "poster"],
            "Recheck the restart and four saved copies")
    for line, trial in state["trials"].items():
        dependents = sorted(k for k, use in uses.items() if line in use["lines"])
        require(trial["reopened"] == trial["after_restore"] == dependents
                and trial["stale"] == len(dependents), "Check the withdrawal of " + line)
    stats = result["overall"]
    require([stats[m]["complete"] for m in audit.METHODS] == [23, 27, 38, 33, 33]
            and len(stats["meaning"]["won"]) == 15 and not stats["meaning"]["lost"]
            and stats["meaning"]["missed"] == [["N01", "orchard08"], ["N04", "larch12"]]
            and "N36" in stats["meaning"]["won"] and not key["N59"]
            and all(row["order"]["meaning"] for row in questions.values() if not row["expected"]),
            "Recheck the comparison, both misses and the unanswered example")
    checks = evidence_audit.shift()
    counts = evidence_audit.measure(checks, key)
    require(all(v["shown"] == questions[k]["order"]["meaning"] for k, v in checks.items())
            and counts["flagged"] == 18 and counts["false_alarm"] == []
            and counts["unflagged"] == ["N10", "N26"] and counts["extra"] == 3
            and counts["recovered"] == ["N01", "N04"] and counts["after"] == 40
            and checks["N59"]["missing"] == ["size or clearance"], "Recheck the detail warnings")
    return dict(questions=questions, texts=texts, checks=checks, uses=uses, trials=state["trials"],
                reused=state["reused"], totals={k: {m: v[m] for m in (
                    "complete", "one", "pair", "shown", "found", "absent_lines")} for k, v in stats.items()})
