"""Inspect a fictional example offline or compare an unpublished question with your own draft."""
import argparse
from dataclasses import replace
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
FARE_DEMO = "cab2f16f791ac48810bb2fb1688588e1fd7c854580ad63437826869235bb52cb"
DETAIL_DEMO = "06bfbb1294894d4f3c26bff5837ae4404ffab06ba12a1c7e9f416d2d38261488"
BOOKING_DEMO = "e83bc9a9b57dd17426d2310a6b25b09481b1301d062ce28b1b6fcd70f9b80533"
BOOKING_EXAMPLES = ("need", "limit", "open")
DETAIL_EXAMPLES = ("locate", "redeem", "price", "payment")
FARE_EXAMPLES = ("discount", "amount", "proof", "inclusion", "booking")
DEMO = "3ecf4f19c15789420cf5ee3baba15e8de5f57a0fe6fd42d47239219e42d57dcb"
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


def describe_unresolved_code(query, lines, advice):
    """Explain a generic fare cue without changing the decision, detail IDs or visible sources."""
    if advice.request.kinds or advice.checks.missing != ("price or fee",):
        return advice
    from detail_review import CODE, FIND, REDEEM, SPLIT, WINDOW, WHY, normal, supported, words
    q = normal(query)
    if (not words(CODE, q) or not words(r"where|how", q) or words(WINDOW, q) or WHY.search(q)
            or len([v for v in SPLIT.split(q) if v.strip()]) > 1):
        return advice
    locate, redeem = words(FIND, q), words(REDEEM, q)
    if locate == redeem:
        return advice
    kind = "code location" if locate else "code redemption"
    request = replace(advice.request, form=kind, kinds=(kind,))
    matches = {k: (kind,) if supported(query, lines[k], set(advice.checks.missing)) == kind else ()
               for k in advice.visible}
    return replace(advice, request=request, matches=matches)


def describe_booking_window(query, lines, scores, advice):
    """Explain a generic procedure label only if a visible line has usable timing evidence."""
    if advice.request.kinds != ("procedure",) or advice.scoped.prompts or advice.scoped.preferred is not None:
        return advice
    from booking_review import NOTICE, resolve
    window = "booking window"
    matches = {k: (window,) if resolve(query, lines[k], (NOTICE,), scores[k]) == window else ()
               for k in advice.visible}
    if not any(matches.values()):
        return advice
    return replace(advice, request=replace(advice.request, form=window, kinds=(window,)), matches=matches)


GENERIC_CONDITION = "the conditions in the question"


def condition_label(query, finding):
    """Keep an inferred topic out of the explanation unless its noun appears in the question."""
    prefix = "a condition covering "
    if not finding.startswith(prefix):
        return finding
    noun = finding[len(prefix):]
    singular = "child" if noun == "children" else noun.removesuffix("s")
    if any(re.search(r"\b" + re.escape(form) + r"\b", query.casefold()) for form in (noun, singular)):
        return finding
    return GENERIC_CONDITION


def intent_view(query, lines, chosen, scores, *, fares=False, booking=False, coverage=False):
    """Keep earlier context visible even if the answer form changes the prompt."""
    booking = booking or coverage
    if booking and fares:
        raise ValueError("Compare the booking and fare checks separately")
    if booking:
        from booking_review import review
    elif fares:
        from fare_guard import review
    else:
        from detail_review import review
    advice = review(query, lines, chosen, scores)
    if not fares:
        advice = describe_unresolved_code(query, lines, advice)
    if booking:
        advice = describe_booking_window(query, lines, scores, advice)
    if coverage and not advice.paired:
        # Only the additive half passed on unfamiliar wording. Never silence
        # a booking prompt or substitute an unverified evidence label here.
        from response_review import expand
        candidate = expand(advice, query, lines, scores)
        if candidate.paired:
            advice = candidate
            # Only change the explanation of the new warning. Never use a topic inferred
            # from an ambiguous word as an asserted fact about the passenger.
            check = candidate.checks
            if len(check.missing) == 1:
                reason, = check.missing
                label = condition_label(query, reason)
                if label != reason:
                    cues = {label if k == reason else k: v for k, v in check.cues.items()}
                    advice = replace(candidate, checks=replace(check, cues=cues, missing=(label,)))
    prior = advice.scoped.original
    check = advice.checks
    expanded = tuple(dict.fromkeys(k for label in check.outside for k in check.cues[label]))
    context = tuple(k for k in advice.visible if k not in prior.selected + expanded and k != advice.compare)
    visible = replace(advice.scoped, visible=advice.visible, compare=advice.compare, contextual=context)
    return advice, visible, expanded


def intent_notes(kinds, matches, explained, show):
    if not kinds:
        return
    show("Likely request · " + " and ".join(kinds))
    for k, cues in matches.items():
        if cues:
            show(k + " · Possible evidence for " + ", ".join(cues) + ". Check the wording.")
    if explained:
        show("No separate prompt for " + ", ".join(explained) + ". Check the selection against the request.")


def missing_note(kinds, missing):
    if tuple(missing) == (GENERIC_CONDITION,):
        return "Check whether the selected line covers the situation in the question."
    if len(missing) == 1 and missing[0].startswith(("a condition covering ", "matching ")):
        return "Check for " + missing[0] + ". The selected line may concern another situation."
    if tuple(missing) == ("price or fee",):
        if tuple(kinds) == ("code location",):
            return "Check where the code appears. Instructions for entering it alone are insufficient."
        if tuple(kinds) == ("code redemption",):
            return "Check how to apply the code. Its location alone is insufficient."
    return "No matching detail for " + ", ".join(missing) + ". Ask the operator if unresolved."


def intent_result(advice, scoped, extra):
    return dict(selected=scoped.original.selected, missing=advice.checks.missing, extra_for_detail=extra,
                compare=scoped.compare, visible=scoped.visible, context_only=scoped.contextual,
                check_conditions=scoped.prompts, differences=scoped.differences, inspect_first=scoped.preferred,
                requested=advice.request.kinds, outside=advice.checks.outside,
                evidence_types={k: advice.matches.get(k, ()) for k in scoped.visible},
                explained=advice.explained, manual_review_required=True)


def decision(query, lines, chosen, scores, conditions=False, intent=False, *, fares=False, booking=False, coverage=False):
    booking = booking or coverage
    if intent or fares or booking:
        if booking and fares:
            raise ValueError("Compare the booking and fare checks separately")
        base = intent_view(query, lines, chosen, scores, booking=booking, coverage=coverage)
        outcome = intent_result(*base)
        if fares:
            # Leave every editor-facing field intact, including prompts that the trial would drop.
            from answer_roles import review as reference
            trial = intent_view(query, lines, chosen, scores, fares=True)
            # The frozen fare study still uses its own historical reference. Show the live comparison separately.
            prior = reference(query, lines, chosen, scores)
            outcome["fare_trial"] = dict(intent_result(*trial), prior_prompt=prior.paired,
                                         editor_prompt=base[0].paired, proposed_prompt=trial[0].paired)
        return outcome
    result = evaluate(query, lines, chosen, scores)
    outcome = dict(selected=result.selected, missing=result.missing, extra_for_detail=result.expanded,
                   compare=result.compare, visible=result.visible, manual_review_required=True)
    if conditions:
        from condition_review import review
        scoped = review(query, lines, result)
        outcome.update(visible=scoped.visible, compare=scoped.compare, context_only=scoped.contextual,
                       check_conditions=scoped.prompts, differences=scoped.differences, inspect_first=scoped.preferred)
    return outcome


def present(outcome, chosen, lines):
    for k in outcome["visible"]:
        reason = "Selected" if k in chosen else ("Compare" if k == outcome["compare"] else "Detail check")
        if k in outcome.get("context_only", ()):
            reason = "Related line" if outcome.get("evidence_types", {}).get(k) else "Context only"
        print(f"{reason} · {k}  {lines[k]}")
        if k in outcome.get("differences", {}):
            print("  Check", ", ".join(outcome["differences"][k]), "against the question.")
    if "requested" in outcome:
        intent_notes(outcome["requested"], outcome["evidence_types"], outcome["explained"], print)
    if outcome.get("inspect_first") is not None:
        print("Inspect", outcome["inspect_first"], "first for the matching condition.")
    if outcome.get("outside"):
        print("Check the additional lines for", ", ".join(outcome["outside"]))
    if outcome["missing"]:
        if "requested" in outcome:
            print(missing_note(outcome["requested"], outcome["missing"]))
        else:
            print("Ask the operator about", ", ".join(outcome["missing"]))
    if (outcome["compare"] is None and outcome.get("inspect_first") is None
            and not outcome.get("outside") and not (outcome.get("missing") and "requested" in outcome)):
        print("No clear preference for another line.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--case", choices=tuple(examples()), help="Read one fictional case with recorded scores")
    source.add_argument("--example", choices=("reason", "requirements", "cost", *FARE_EXAMPLES, *DETAIL_EXAMPLES,
                                            *BOOKING_EXAMPLES),
                        help="Compare questions about the fictional bike and ticket drafts")
    source.add_argument("--stdin", action="store_true", help="Read one local JSON draft, output IDs only")
    parser.add_argument("--models", type=Path, help="Local model directory, required for new text")
    parser.add_argument("--intent", action="store_true", help="Inspect the requested fact and trip conditions")
    parser.add_argument("--coverage", action="store_true", help="Include booking and missing condition checks")
    parser.add_argument("--booking", action="store_true", help="Check reservation details and booking instructions")
    parser.add_argument("--fares", action="store_true", help="Compare experimental fare checks alongside --intent")
    parser.add_argument("--conditions", action="store_true", help="Explain conflicting trip conditions")
    parser.add_argument("--select", nargs="+", help="Compare these line IDs in the fictional case")
    args = parser.parse_args()
    booking = args.booking or args.coverage or args.example in BOOKING_EXAMPLES
    if booking and (args.fares or args.example in FARE_EXAMPLES):
        parser.error("Use --booking or --coverage separately from the fare experiment.")
    if args.stdin and (not args.models or args.select):
        parser.error("Use --models with --stdin. Supply any selection inside the JSON.")
    try:
        if args.example:
            if args.example in BOOKING_EXAMPLES:
                demo = locked("booking-demo", BOOKING_DEMO)
            elif args.example in DETAIL_EXAMPLES:
                demo = locked("detail-demo", DETAIL_DEMO)
            elif args.example in FARE_EXAMPLES:
                demo = locked("fare-demo", FARE_DEMO)
            else:
                demo = locked("role-demo", DEMO)
            query, default = demo["questions"][args.example]
            chosen = args.select or [default]
            lines = demo["lines"]
        elif args.stdin:
            query, lines, chosen = private(sys.stdin.buffer)
        else:
            query, lines = examples()[args.case]
            chosen = args.select or lexical(query, lines)[:2]
        scores = (Verifier.open(args.models).scores(query, lines) if args.models
                  else demo["scores"][args.example] if args.example
                  else locked("scenario-scores", SCORES)[args.case])
        outcome = decision(query, lines, chosen, scores, conditions=args.conditions, intent=args.intent or bool(args.example),
                           fares=args.fares or args.example in FARE_EXAMPLES, booking=booking, coverage=args.coverage)
    except Exception:
        parser.exit(2, "Comparison unavailable. Check the input and model files. Review the draft manually.\n")
    if args.stdin:
        print(json.dumps(outcome))
        return
    print("Fictional practice draft ·", "Local CPU" if args.models else "Recorded scores")
    print(query)
    if args.example in BOOKING_EXAMPLES:
        earlier = decision(query, lines, chosen, scores, intent=True)
        if earlier["outside"] and not outcome["outside"]:
            print("Earlier check · Asked for a separate line about " + ", ".join(earlier["outside"]) + ".")
        if args.example == "limit" and "advance notice" in outcome["outside"]:
            print("Being allowed to board today does not say how early reservations open.")
    if args.example in DETAIL_EXAMPLES:
        from answer_roles import review as reference
        old = reference(query, lines, chosen, scores)
        retired = [k for k in old.checks.missing + old.checks.outside if k in outcome["explained"]]
        if retired:
            print("Earlier check · Asked about " + ", ".join(retired) + ".")
            print("Both models favor the selection and the requested detail appears there.")
        elif outcome["missing"] or outcome["outside"]:
            print("The detail is still unresolved. Keep the warning.")
    if "fare_trial" in outcome:
        print("Current editor")
    present(outcome, chosen, lines)
    if "fare_trial" in outcome:
        trial = outcome["fare_trial"]
        print("\nExperimental fare check · Review both suggestions")
        if trial["editor_prompt"] and not trial["proposed_prompt"]:
            print("This would remove a warning. Keep the original in view until you have checked it.")
        elif trial["proposed_prompt"] and not trial["editor_prompt"]:
            print("This would add a warning. Check the original selection before changing it.")
        present(trial, chosen, lines)
    print("Check the wording and conditions yourself. Nothing was approved or saved.")


if __name__ == "__main__":
    main()
