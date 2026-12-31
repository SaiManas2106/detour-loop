"""Replay local scores on the exact fictional questions and surviving station lines only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from semantic_review import Verifier, evaluate, pair

RECORD = ROOT / "data/semantic-practice.json"
PIN = "f460ffb193182b2de169229e20021e4d27c506a11406f745ad8cd9d69d94149c"


def fingerprint(text):
    return sha256(text.encode("utf-8")).hexdigest()


def choices(verifier, query, lines, truth):
    """Diagnostic only. Try every possible single-line selection once per question."""
    from collections import Counter
    counts = Counter()
    scores = verifier.scores(query, lines)
    for k in lines:
        decision = evaluate(query, lines, [k], scores)
        initial = set(decision.selected + decision.expanded)
        state = "absent" if not truth else "complete" if truth <= initial else "partial"
        counts[state] += 1
        if decision.compare is not None:
            counts[state + "_hint"] += 1
            if decision.action == "ask":
                counts[state + "_held"] += 1
            if decision.compare in truth:
                counts["needed_line"] += 1
            if truth and truth <= set(decision.visible):
                counts["now_complete"] += 1
    counts["questions_helped"] = int(counts["needed_line"] > 0)
    return counts


class Recorded:
    def __init__(self):
        raw = RECORD.read_bytes().replace(b"\r\n", b"\n")
        if sha256(raw).hexdigest() != PIN:
            raise ValueError("Changed practice scores")
        self.rows = json.loads(raw)

    def scores(self, question, active):
        known = self.rows.get(fingerprint(question), {})
        scores = {}
        for k, text in active.items():
            if k not in known or fingerprint(text) != known[k][0]:
                raise ValueError("No matching practice score")
            scores[k] = pair(known[k][1:])
        return scores

    def check(self, question, active, selected):
        return evaluate(question, active, selected, self.scores(question, active))


def audit(verifier, compare=False):
    """The desk uses the hybrid first read including ties. Repeat the old meaning-only check too."""
    from collections import Counter
    from citation_search import rank
    from evidence_check import assess
    from tools import citation_audit, shift_audit
    recorded = Recorded() if compare else verifier
    older = citation_audit.material()
    shift, labels = shift_audit.locked()
    newer = (shift["pools"], shift["questions"], json.loads(shift_audit.RESULT.read_bytes())["collect"], labels)
    totals = {}
    seen = set()
    for pools, questions, hits, key in (older[:4], newer):
        counts = {name: Counter() for name in ("meaning", "desk", "selections")}
        for qid, row in questions.items():
            docs = pools[row["station"]][0]
            text = {k: v["text"] for k, v in docs.items()}
            query = row["query"]
            seen.add(fingerprint(query))
            order = rank(hits[qid], docs)
            truth = set(key[qid])
            counts["selections"].update(choices(verifier, query, text, truth))
            for name, ids in (("meaning", order.meaning[:2]), ("desk", order.first_read)):
                check = assess(query, text, ids)
                old = tuple(ids) + tuple(dict.fromkeys(i for d in check.outside for i in check.cues[d]))
                new = verifier.check(query, text, ids)
                if compare and new != recorded.check(query, text, ids):
                    raise ValueError("Changed recommendation on " + qid)
                if (new.action != check.action or new.missing != check.missing
                        or new.visible[:len(old)] != old or len(new.visible) != len(set(new.visible))):
                    raise ValueError("Lost a guard or a source on " + qid)
                stats = counts[name]
                stats.update(rows=1, old_lines=len(old), extra=int(new.compare is not None),
                             useful=int(new.compare in truth), holds=int(new.action == "ask"),
                             answerable=int(bool(truth)), before=int(bool(truth) and truth <= set(old)),
                             after=int(bool(truth) and truth <= set(new.visible)))
        totals[len(questions)] = counts
    if seen != recorded.rows.keys() or len(seen) != 145:
        raise ValueError("Missing or repeated question in the practice run")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, help="Recompute each decision locally instead of replaying")
    args = parser.parse_args()
    verifier = Verifier.open(args.models) if args.models else Recorded()
    print(json.dumps(audit(verifier, compare=bool(args.models)), indent=2))
