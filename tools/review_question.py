"""Inspect a fictional example offline or compare an unpublished question with your own draft."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from semantic_review import LIMIT, Verifier, evaluate
from tools.wide_eval import bm25

DRAFTS = "d945585a9c570b40dda5245aee6cf81294ff4da12a639aa736dff1c1456773d6"
SCORES = "64c7791377eabe5805cfa2ccf63ee5226a690140a3433b64fab961388703ee93"


def locked(name, pin):
    raw = (ROOT / "data" / ("semantic-" + name + ".json")).read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != pin:
        raise ValueError("Changed scenario records")
    return json.loads(raw)


def examples():
    # Keep the key out of the editor. Only the audit reads it.
    return {key: (query, station["lines"]) for station in locked("scenarios", DRAFTS).values()
            for key, query in station["questions"].items()}


def lexical(query, lines):
    return [r["id"] for r in bm25(query, {k: {"text": v} for k, v in lines.items()})]


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate field")
    return dict(pairs)


def private(stream):
    raw = stream.read(524289)
    if len(raw) > 524288:
        raise ValueError("Draft too large")
    obj = json.loads(raw, object_pairs_hook=unique)
    if (not isinstance(obj, dict) or set(obj) not in ({"question", "lines"}, {"question", "lines", "selected"})
            or not isinstance(obj["question"], str) or not 1 <= len(obj["question"].strip()) <= 2048
            or not isinstance(obj["lines"], dict) or not 1 <= len(obj["lines"]) <= LIMIT
            or any(not re.fullmatch(r"[a-zA-Z0-9._-]{1,48}", k)
                   or not isinstance(v, str) or not 1 <= len(v.strip()) <= 8192 for k, v in obj["lines"].items())):
        raise ValueError("Invalid draft")
    lines = obj["lines"]
    chosen = obj.get("selected", lexical(obj["question"], lines)[:2])
    if (not isinstance(chosen, list) or not chosen or not all(isinstance(k, str) and k in lines for k in chosen)
            or len(set(chosen)) != len(chosen)):
        raise ValueError("Select distinct current sources")
    return obj["question"], lines, chosen


def decision(query, lines, chosen, scores, conditions=False):
    result = evaluate(query, lines, chosen, scores)
    outcome = dict(selected=result.selected, missing=result.missing, extra_for_detail=result.expanded,
                   compare=result.compare, visible=result.visible, manual_review_required=True)
    if conditions:
        from condition_review import review
        scoped = review(query, lines, result)
        outcome.update(visible=scoped.visible, compare=scoped.compare, context_only=scoped.contextual,
                       check_conditions=scoped.prompts, differences=scoped.differences, inspect_first=scoped.preferred)
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--case", choices=tuple(examples()), help="Read one fictional case with recorded scores")
    source.add_argument("--stdin", action="store_true", help="Read one local JSON draft, output IDs only")
    parser.add_argument("--models", type=Path, help="Local model directory, required for new text")
    parser.add_argument("--conditions", action="store_true", help="Explain conflicting trip conditions")
    parser.add_argument("--select", nargs="+", help="Compare these line IDs in the fictional case")
    args = parser.parse_args()
    if args.stdin and (not args.models or args.select):
        parser.error("Use --models with --stdin. Supply any selection inside the JSON.")
    try:
        if args.stdin:
            query, lines, chosen = private(sys.stdin.buffer)
        else:
            query, lines = examples()[args.case]
            chosen = args.select or lexical(query, lines)[:2]
        scores = (Verifier.open(args.models).scores(query, lines) if args.models
                  else locked("scenario-scores", SCORES)[args.case])
        outcome = decision(query, lines, chosen, scores, conditions=args.conditions)
    except Exception:
        parser.exit(2, "Comparison unavailable. Check the input and model files. Review the draft manually.\n")
    if args.stdin:
        print(json.dumps(outcome))
        return
    print("Fictional practice draft ·", "Local CPU" if args.models else "Recorded scores")
    print(query)
    for k in outcome["visible"]:
        reason = "Selected" if k in chosen else ("Compare" if k == outcome["compare"] else "Detail check")
        if k in outcome.get("context_only", ()):
            reason = "Context only"
        print(f"{reason} · {k}  {lines[k]}")
        if k in outcome.get("differences", {}):
            print("  Check", ", ".join(outcome["differences"][k]), "against the question.")
    if outcome.get("inspect_first") is not None:
        print("Inspect", outcome["inspect_first"], "first for the matching condition.")
    if outcome["missing"]:
        print("Ask the operator about", ", ".join(outcome["missing"]))
    if outcome["compare"] is None and outcome.get("inspect_first") is None:
        print("No clear preference for another line.")
    print("Check the wording and conditions yourself. Nothing was approved or saved.")


if __name__ == "__main__":
    main()
