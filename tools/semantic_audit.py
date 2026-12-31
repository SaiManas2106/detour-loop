"""Reproduce the external results, original challenge and development comparison separately."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from semantic_review import Verifier, preference, pair
from tools import evidence_audit, review_question as rq, semantic_eval as se

EXTERNAL = "b219875d60e5271c362b5a02c3f20349d5d1001dea7c8ce5d823bf2a931772a6"
KEY = "2e7fad450256467f25082d4f825c8723451252a357903045b8036b7855e771cd"
DEVELOPMENT = "2d6305fe7720722ecc0979b64c9e193def7e0b90ac7bf1f79442f97d53df43ac"


def development():
    scores = rq.locked("development", DEVELOPMENT)
    old = evidence_audit.faq_receipt()["rows"]
    counts = Counter()
    for site, values in scores.items():
        positions = [r["index"] for r in old if r["site"] == site]
        se.require(positions == list(range(1, len(values)+1)), "Changed development order")
        # The next row wraps at the end of each whole site in this development experiment.
        for own, following in values:
            counts[preference(own, following)] += 1
            x, y = pair(own)[1], pair(following)[1]
            counts["mini_first"] += int(x >= 0 >= y and x-y >= 3)
            counts["mini_second"] += int(y >= 0 >= x and y-x >= 3)
    se.require(len(old) == sum(map(len, scores.values())) == 315, "Missing development questions")
    return counts


def external():
    scores = rq.locked("scores", EXTERNAL)
    total, predictions = se.report(scores)
    counts, matches = Counter(), []
    for site, page in se.locked().items():
        for i, row in enumerate(page["rows"]):
            _, _, extra = predictions[site][i]
            a, b = scores[site][i][i], scores[site][i][row["competitor"]]
            counts["disagree"] += int((a[0]-b[0])*(a[1]-b[1]) < 0)
            counts["ties"] += int(a[0] == b[0] or a[1] == b[1])
            initial = row["order"][:2] + row["extras"]
            combined = initial + ([] if extra is None else [extra])
            control = list(initial)
            if extra is not None:
                control.append(next(k for k in row["order"] if k not in initial))
                matches.append((site, i+1, 1+extra, i == extra))
            three = row["order"][:3]
            counts["same_cost"] += int(i in control)
            counts["combined_only"] += int(i in combined and i not in three)
            counts["three_only"] += int(i in three and i not in combined)
            counts["lost"] += int(i in initial and i not in combined)
            counts["recovered"] += int(i not in initial and i in combined)
            se.require(len(control) == len(combined) == len(set(combined)), "Invalid reading budget")
    counts.update(prompts_on_incomplete=total["old_gap"]+total["new_gap"],
                  prompts_on_direct=total["old_false"]+total["new_false"])
    se.require(counts["lost"] == 0 and total["combined_found"] == total["old_found"]+counts["recovered"],
               "Lost a source")
    return dict(counts), matches


def predict(cases, values):
    """No answer key available here. Compare only the eight current lines in the station."""
    se.require(values.keys() == cases.keys() and len(cases) == 18, "Missing scenario")
    out = {}
    for qid, (q, lines) in cases.items():
        order = rq.lexical(q, lines)
        out[qid] = (order, rq.decision(q, lines, order[:2], values[qid]))
    return out


def scenarios(verifier=None):
    cases = rq.examples()
    saved = rq.locked("scenario-scores", rq.SCORES)
    scores = {k: verifier.scores(q, lines) for k, (q, lines) in cases.items()} if verifier else saved
    results = predict(cases, scores)
    recorded = predict(cases, saved)
    se.require(results == recorded, "Changed decision")
    packet = json.loads(se.panel.PANEL.read_bytes())
    seen = set(packet["earlier"]) | {r["normalized"] for obj in packet["panel"].values() for r in obj["rows"]}
    for q, _ in cases.values():
        query = se.panel.digest(se.panel.normalize(q))
        se.require(query not in seen, "Repeated question")
        seen.add(query)
    key = rq.locked("scenario-key", KEY)
    se.require(key.keys() == results.keys(), "Mismatched key")
    counts, detail = Counter(), {}
    for qid, (order, out) in results.items():
        truth = set(key[qid])
        initial = out["selected"] + out["extra_for_detail"]
        visible = out["visible"]
        control = initial
        if out["compare"] is not None:
            control += (next(k for k in order if k not in initial),)
        se.require(truth <= set(order) and visible[:len(initial)] == initial and len(visible) == len(control),
                   "Lost a line or invalid reference")
        counts.update(initial_lines=len(initial), final_lines=len(visible),
                      answerable=int(bool(truth)), unanswered=int(not truth),
                      unwanted_prompt=int(bool(truth) and bool(out["missing"])),
                      missing_flagged=int(not truth and bool(out["missing"])),
                      unsupported_detail_extra=int(not truth and bool(out["extra_for_detail"])),
                      unsupported_semantic_extra=int(not truth and out["compare"] is not None))
        comparison = None
        if truth:
            for name, ids in (("lexical", order[:2]), ("detail", initial), ("combined", visible), ("control", control)):
                counts[name] += int(truth <= set(ids))
        if len(truth) == 1:
            line, = truth
            rival = next(k for k in order if k != line)
            comparison = preference(scores[qid][line], scores[qid][rival])
            se.require(comparison == preference(saved[qid][line], saved[qid][rival]), "Changed pair preference")
            counts[comparison] += 1
        detail[qid] = dict(out, pair_preference=comparison, needed=key[qid])
    return counts, detail


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, help="Recompute all 144 fictional question and line scores")
    parser.add_argument("--cases", action="store_true", help="Show each fictional decision and key")
    args = parser.parse_args()
    print("Development only", dict(development()))
    print("External FAQs and proposed extra lines (one-based)", external())
    stats, rows = scenarios(Verifier.open(args.models) if args.models else None)
    print("New fictional questions only", dict(stats))
    if args.cases:
        print(json.dumps(rows, indent=2))
