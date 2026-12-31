"""Reproduce the two development panels. All evidence checks finish before scoring."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_search import rank
from evidence_check import assess
from tools import citation_audit, faq_probe, shift_audit

FAQ_RECEIPT = "a23d8d0cb3cd6c855015735711db56e9580b45d75c0bd21ceeebe883a4c7aaa0"


def evaluate(pools, questions, hits):
    """Project the station membership and two unmodified semantic hits onto the local detail check."""
    predictions = {}
    for key, q in questions.items():
        docs = pools[q["station"]][0]
        if set(q) != {"query", "station", "id"} or any(d["station"] != q["station"] for d in docs.values()):
            raise ValueError("Check question and station membership")
        shown = list(rank(hits[key], docs).meaning[:2])
        text = {k: v["text"] for k, v in docs.items()}
        result = assess(q["query"], text, shown)
        extra = list(dict.fromkeys(i for detail in result.outside for i in result.cues[detail]))
        predictions[key] = dict(shown=shown, more=extra, action=result.action, missing=list(result.missing),
                                outside=list(result.outside), checked=list(result.cues))
    return predictions


def measure(predictions, labels):
    if predictions.keys() != labels.keys():
        raise ValueError("Missing or repeated question")
    stats = Counter()
    cases = {"unflagged": [], "false_alarm": [], "expanded": [], "recovered": [], "still_incomplete": []}
    for key, row in predictions.items():
        truth = set(labels[key])
        first = set(row["shown"])
        total = first | set(row["more"])
        warn = row["action"] == "ask"
        stats.update(questions=1, checked=int(bool(row["checked"])), shown=len(first), extra=len(total-first))
        if row["more"]:
            cases["expanded"].append(key)
        if not truth:
            stats.update(unsupported=1, flagged=int(warn))
            if not warn:
                cases["unflagged"].append(key)
            continue
        stats.update(supported=1, before=int(truth <= first), after=int(truth <= total))
        if warn:
            cases["false_alarm"].append(key)
        if not truth <= first and truth <= total:
            cases["recovered"].append(key)
        if not truth <= total:
            cases["still_incomplete"].append(key)
    return {**stats, **{k: sorted(v) for k, v in cases.items()}}


def shift():
    faq_probe.check_engine()
    packet = shift_audit.capture.prepare()
    raw = json.loads(shift_audit.RESULT.read_bytes())
    return evaluate(packet["pools"], packet["questions"], raw["collect"])


def faq_receipt():
    raw = faq_probe.RESULT.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != FAQ_RECEIPT:
        raise ValueError("Public FAQ record changed")
    return json.loads(raw)


if __name__ == "__main__":
    predictions = shift()
    _, key = shift_audit.locked()
    print("60 development questions", json.dumps(measure(predictions, key)))
    pools, questions, hits, labels, _ = citation_audit.material()
    print("85 development questions", json.dumps(measure(evaluate(pools, questions, hits), labels)))
    faq_probe.summarize(faq_receipt())
