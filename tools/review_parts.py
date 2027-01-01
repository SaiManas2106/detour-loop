"""Private multi-part review. All scoring is offline. No source or saved review is modified."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from question_parts import combine, scope
from single_passage import inspect
from policy_evidence import supplement
from evidence_chain import trace, separate, recognize
from answer_form import evaluate as check_form
from fact_conflict import compare as compare_facts
from fact_evidence import examine
from sufficiency import compare as compare_support
from replacement_check import withdraw as check_withdrawal
from tools import review_question as editor


EXAMPLES = ["N01", "N04", "N09", "N16", "N28", "N30", "N31", "N35", "N37", "N39", "N49", "N51", "N53", "N54", "N56", "N60"]
DIGEST = "754a5562d66c75ef52af82562bdc97d640ea3bde5ed39a04e277a31c1454dd82"


def example(name):
    from hashlib import sha256
    from tools import single_search as replay
    raw = (ROOT / "data" / "coverage-examples.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected example results")
    scores = json.loads(raw)
    q, lines = replay.searches()[0][name]
    sets = replay.stored("single-search.json"), replay.stored("single-parts.json")
    if replay.parts(q) != scope(q).parts:
        raise ValueError("Question changed")
    by_text = {}
    for i, t in enumerate([q, *scope(q).parts]):
        code = f"{name}.{i}"
        raw = sets[1][code] if i else sets[0][name]
        by_text[t] = [{k: row[j] for k, row in raw.items()} for j in range(3)]+[scores[code]]

    def read(text, passages):
        if lines != passages:
            raise ValueError("Unrecorded passages")
        return by_text[text]
    return q, lines, list(lines), read


def fact_view(question, lines, selected, read):
    """Report source positions only, even when selected passages have no model suggestion."""
    split = separate(question)

    def check(text):
        signals = read(text, lines)
        old = check_form(text, lines, *signals)
        decision, finding = compare_facts(text, lines, signals)
        refs = {k: vars(finding if k == old.line else examine(text, lines[k]))
                for k in dict.fromkeys([*selected, old.line]) if k in lines}
        return dict(previous=old.line, candidate=decision.line, status=decision.status,
                    reason=decision.basis, sources=refs)

    return dict(whole=check(question), parts=[check(text) for text in split.parts],
                shared_context=split.linked, manual_review_required=True)


EXPLANATIONS = {
    "subject_missing": "Check the subject. This line may describe a different service or rider.",
    "fact_missing": "I couldn’t locate that detail. Check the original line.",
    "access_unverified": "The facility is mentioned but access still needs checking.",
    "referral_only": "A referral alone may leave the question open.",
    "different_fact_subject": "The value appears to belong to another subject.",
    "review_context": "Read the entire passage. No specific sentence was isolated.",
    "candidate_sentence": "Inspect this passage in context."
}


def show_facts(q, lines, report):
    """Called only for public fixtures. The private command does not print draft text."""
    print("Advisory only. Check the full passage. No automatic changes.")
    for name in ("current", "after"):
        if name not in report:
            continue
        view = report[name]["facts"]
        print("All lines" if name == "current" else "After removing " + report["removed"])
        parts = separate(q).parts
        for text, part in zip(parts or [q], view["parts"] or [view["whole"]], strict=True):
            print(text, "· previous comparison", part["previous"] or "none",
                  "· experimental filter", part["candidate"] or part["status"])
            for k, item in part["sources"].items():
                print(" ", k, "·", item["kind"], "·", EXPLANATIONS[item["state"]])
                if item["span"]:
                    print("   ", lines[k][slice(*item["span"])])
        if view["shared_context"]:
            print("Review shared conditions across the original question.")


def support_view(question, lines, read):
    """Keep these experimental actions separate from the editor and its citation history."""
    split = separate(question)

    def check(text):
        old, candidate, checks = compare_support(text, lines, read(text, lines))
        return dict(previous=vars(old), candidate=vars(candidate),
                    weak=[k for k, item in checks.items() if item.weak])

    return dict(whole=check(question), parts=[check(text) for text in split.parts],
                shared_context=split.linked, manual_review_required=True)


def show_support(report):
    def action(d):
        if d["line"] is not None:
            return "inspect " + d["line"]
        return "ask for evidence" if d["status"] == "ask" else "no suggestion"

    print("Experimental comparison · review the full text before using any line")
    for key in ("current", "after"):
        if key not in report:
            continue
        print("With all lines" if key == "current" else "After removing " + report["removed"])
        view = report[key]["sufficiency"]
        for i, row in enumerate([view["whole"], *view["parts"]]):
            old, new = row["previous"], row["candidate"]
            print("Whole question" if not i else f"Part {i}", "· previous", action(old),
                  "· with evidence check", action(new))
            if old != new:
                print("  All remaining passages scored very low." if new["status"] == "ask"
                      else "  Weak support for the requested fact. Check the original line.")
        if view["shared_context"]:
            print("Read the parts together to check shared conditions.")


def replacement_view(question, lines, read, removed):
    """Return no withdrawn citation in either surviving choice."""
    split = separate(question)

    def check(text):
        prior, current, proposed = check_withdrawal(text, lines, read(text, lines), removed)
        return dict(cited_before=prior.line == removed, previous=vars(current),
                    candidate=vars(proposed), changed=current != proposed)

    return dict(whole=check(question), parts=[check(text) for text in split.parts],
                shared_context=split.linked, manual_review_required=True)


def show_replacement(view):
    print("Experimental replacement check · verify every source manually")
    for i, row in enumerate([view["whole"], *view["parts"]]):
        label = "Whole question" if not i else f"Part {i}"
        if not row["cited_before"]:
            print(label, "· the removed line was not suggested here")
        elif row["changed"]:
            action = ("ask for evidence" if row["candidate"]["status"] == "ask"
                      else "check the remaining sources manually")
            print(label, "· weak replacement", row["previous"]["line"], "·", action)
        else:
            line = row["candidate"]["line"]
            status = "ask for evidence" if row["candidate"]["status"] == "ask" else "no replacement"
            print(label, "· inspect " + line if line else "· " + status)
    if view["shared_context"]:
        print("Check shared conditions on the full question.")


def review(q, lines, selected, score, withdraw=None, *, compare_policy=False, trace_parts=False,
           compare_form=False, facts=False, sufficiency=False, replacement=False):
    if replacement and withdraw is None:
        raise ValueError("Replacement check requires a withdrawal")
    if withdraw is not None and (withdraw not in lines or len(lines) < 2):
        raise ValueError("Check withdrawal ID")
    # Keep one immutable set of question/passage scores for the two views.
    cache = {}

    def read(text, current):
        if text not in cache:
            cache[text] = score(text, lines)
        return tuple({k: group[k] for k in current} for group in cache[text])

    def compare(current):
        view = combine(q, current, read)
        signals = read(q, current)
        earlier = inspect(q, current, *signals[:3])[0]
        # Neither whole-question experiment met its release criteria.
        # Keep the original result visible and show disagreements only on request.
        view["standalone"] = dict(suggestion=earlier.line, status=earlier.status, basis=earlier.basis)
        if facts:
            view["facts"] = fact_view(q, current, selected, read)
        if sufficiency:
            view["sufficiency"] = support_view(q, current, read)
        if compare_form:
            # Keep each experimental result out of editor choices and the historical citation list.
            def compare_text(text):
                values = read(text, current)
                return {name: dict(suggestion=d.line, status=d.status, basis=d.basis)
                        for name, d in (("previous", recognize(text, current, *values)),
                                        ("candidate", check_form(text, current, *values)))}

            split = separate(q)
            view["form"] = dict(whole=compare_text(q), parts=[compare_text(t) for t in split.parts],
                                shared_context=split.linked, manual_review_required=True)
        if trace_parts and not separate(q).parts:
            trial = recognize(q, current, *signals)
            view["experimental_whole"] = dict(suggestion=trial.line, status=trial.status, basis=trial.basis)
        if compare_policy:
            extra = supplement(q, current, *signals)
        else:
            view["whole"] = view["standalone"]
            if not view["parts"] and not scope(q).linked:
                view["guidance"] = earlier.status
            extra = earlier
        view["additional"] = extra.line if earlier.status == "abstain" else None
        view["cited_ids"] = list(dict.fromkeys(
            k for k in (earlier.line, extra.line, view["whole"]["suggestion"],
                        *(d["suggestion"] for d in view["parts"])) if k is not None))
        return view

    baseline = editor.decision(q, lines, selected, read(q, lines)[0], coverage=True)
    report = dict(review=baseline, experimental=True, manual_review_required=True, status="unavailable")
    try:
        current = compare(lines)
        changes = {}
        if withdraw is not None:
            remaining = {k: v for k, v in lines.items() if k != withdraw}
            after = compare(remaining)
            if replacement:
                after["replacement"] = replacement_view(q, lines, read, withdraw)
            lost = [i for i, d in enumerate(current["parts"], 1) if d["suggestion"] == withdraw]
            # Show surviving references even when a fresh comparison now abstains.
            # They are historical context only, separate from the newly scored result.
            history = [{"part": i, "id": d["suggestion"]} for i, d in enumerate(current["parts"], 1)
                       if d["suggestion"] in remaining]
            changes = dict(removed=withdraw, recheck=lost, prior_references=history, after=after)
        if trace_parts:
            changes["trace"] = trace(q, lines, read, withdraw)
    except (ValueError, KeyError, TypeError, ArithmeticError, RuntimeError):
        return report
    return dict(report, status="compared", current=current, **changes)


def show_trace(q, comparison):
    """Public practice questions only. The private input path emits IDs and statuses."""
    print("Experimental citation check · every part needs review")
    if comparison is None:
        print("No reliable split. Check the original question manually.")
        return
    for key in ("current", "after"):
        if key not in comparison:
            continue
        if key == "after":
            print("After removing", comparison["removed"])
        else:
            print("With all lines")
        for i, (part, row) in enumerate(zip(separate(q).parts, comparison[key]["parts"], strict=True), 1):
            identifier = row["suggestion"]
            if identifier is None:
                status = "ask for evidence" if row["status"] == "ask" else "no supported line selected"
            elif i in comparison[key]["retained"]:
                status = "earlier reference " + identifier + " · verify again"
            else:
                status = "inspect " + identifier
            if key == "after" and i in comparison["recheck"]:
                status = "source removed · " + status
            print(i, part, "·", status)
    if comparison["shared_context"]:
        print("Check shared conditions against the entire question.")


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--stdin", action="store_true", help="Private JSON, output contains IDs only")
    source.add_argument("--example", choices=EXAMPLES)
    parser.add_argument("--withdraw", help="Preview removal of one ID from current evidence")
    parser.add_argument("--models", type=Path)
    parser.add_argument("--facts", action="store_true", help="Find requested details in the original passages")
    parser.add_argument("--sufficiency", action="store_true", help="Compare the local evidence check on each part")
    parser.add_argument("--replacement", action="store_true", help="Check the substitute for a withdrawn citation")
    parser.add_argument("--trace", action="store_true", help="Compare experimental citations and unresolved parts")
    parser.add_argument("--compare-form", action="store_true", help="Check equivalent terms and requested facts")
    parser.add_argument("--compare-policy", action="store_true", help="Include two rejected whole-question experiments")
    args = parser.parse_args()
    if args.replacement and not args.withdraw:
        parser.error("--replacement requires --withdraw")
    try:
        if args.example:
            q, lines, selected, read = example(args.example)
        else:
            q, lines, selected = editor.private(sys.stdin.buffer)
            if args.models is None:
                raise ValueError("Missing models")
        if args.models is not None:
            from tools.coverage_eval import Cpu
            read = Cpu(args.models)
        result = review(q, lines, selected, read, args.withdraw,
                        compare_policy=args.compare_policy, trace_parts=args.trace,
                        compare_form=args.compare_form, facts=args.facts, sufficiency=args.sufficiency,
                        replacement=args.replacement)
    except Exception:
        parser.exit(2, "Check input, withdrawal ID and installed models. Review manually.\n")
    if args.stdin:
        print(json.dumps(result))
    elif result["status"] == "compared":
        print("Fictional practice ·", q)
        for k, value in lines.items():
            print(k, value)
        if args.facts:
            show_facts(q, lines, result)
        if args.sufficiency:
            show_support(result)
        if args.replacement:
            show_replacement(result["after"]["replacement"])
        if args.trace:
            show_trace(q, result["trace"])
        if args.compare_form:
            for name in ("current", "after"):
                if name not in result:
                    continue
                form = result[name]["form"]
                print("Experimental comparison ·", "all lines" if name == "current" else "after withdrawal")
                for i, row in enumerate([form["whole"], *form["parts"]]):
                    old, new = row["previous"], row["candidate"]
                    print("Whole" if not i else f"Part {i}", "· earlier", old["suggestion"] or old["status"],
                          "· candidate", new["suggestion"] or new["status"], "·", new["basis"].replace("_", " "))
                if form["shared_context"]:
                    print("Review shared conditions across the original question.")
        detail_only = (args.facts or args.trace or args.sufficiency or args.replacement) and not args.compare_policy
        for key in ([] if detail_only else ["current", "after"]):
            if key not in result:
                continue
            if key == "after":
                print("After removing", args.withdraw)
                if result["recheck"]:
                    print("Recheck parts", ", ".join(map(str, result["recheck"])))
                else:
                    print("No part cited that ID. Check unresolved parts manually.")
                for ref in result["prior_references"]:
                    print("Earlier reference still visible for part", ref["part"], "·", ref["id"], "· Verify again")
            view = result[key]
            print("Whole question ·", view["standalone"]["suggestion"] or "no suggestion")
            if view["additional"] is not None:
                print("Additional evidence to inspect ·", view["additional"])
            if args.compare_policy:
                print("First experiment ·", view["whole"]["suggestion"] or "no suggestion")
            for i, (part, d) in enumerate(zip(scope(q).parts, view["parts"], strict=True), 1):
                print(i, part, "·", d["suggestion"] or "no suggestion")
            if view["guidance"] == "check_shared_context":
                print("Check shared conditions and references against the full question.")
        print("Review every part before using any line. Nothing was saved.")
    if result["status"] != "compared":
        parser.exit(2, "Comparison unavailable. Review manually.\n")


if __name__ == "__main__":
    run()
