"""Read one outage notice from standard input with a standalone model."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import assistance_review
from norwegian_actions import cue as passenger_cue
import entry_review
import location_reader
import context_reader
import notice_reader
import map_reader
import bulletin_reader
import transit_reader
import layout_reader
import group_reader
import structured_reader
import mention_model
import mention_llama
from outage_mentions import mentions
import lift_classifier as fit
import local_reader as local
import outage_reader as role
from outage_tokens import EXPANDED

READERS = {"copy": assistance_review, "location": location_reader, "context": context_reader, "notice": notice_reader, "map": map_reader, "bulletin": bulletin_reader, "transit": transit_reader,
           "layout": layout_reader, "groups": group_reader, "structured": structured_reader}


def read(text, method):
    if not text.strip() or len(text) > 16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    started = time.monotonic()
    evidence = {}
    extractors = {k: v.contextualize for k, v in READERS.items()}
    extractors.update({"mention-llama": mentions, "mention-linear": mentions})
    if method in extractors:
        groups = list(extractors[method](text))
        for m in groups:
            for code, start, end in m.codes:
                evidence.setdefault(code, []).append([start, end])
    else:
        for code, (start, end), _ in fit.events(text, EXPANDED):
            evidence.setdefault(code, []).append([start, end])
    if method in READERS:
        reader = READERS[method]
        result = reader.predict(text, reader.load())
        detail, failed = result["scores"], False
    elif method == "mention-linear":
        result = mention_model.predict(text, mention_model.load())
        detail, failed = result["scores"], False
    elif method == "mention-llama":
        local.identity()
        result = mention_llama.infer(text)
        detail, failed = {}, result["failure"]
        for m, vote in zip(groups, result["votes"], strict=True):
            for code, _, _ in m.codes:
                detail.setdefault(code, []).append(vote)
    elif method == "llama":
        local.identity()
        result = role.infer(text, EXPANDED)
        detail = result["votes"]
        failed = result["failure"]
    elif method == "linear":
        saved = json.loads(fit.WEIGHTS.read_bytes())
        if saved["threshold"] != fit.THRESHOLD:
            raise ValueError("Check fitted classifier version.")
        result = fit.predict(text, saved["weights"], EXPANDED)
        detail = result["scores"]
        failed = False
    else:
        raise ValueError("Unknown method")
    report = dict(method=method, recommended_ids=result["model"], failed=failed,
                  candidates=detail, source_spans=evidence,
                  offsets="Unicode code points, zero based, end exclusive",
                  elapsed_ms=round((time.monotonic() - started) * 1000),
                  review="Check the original notice. No output confirms a working lift or an accessible route.")
    if method in ("copy","location", "context", "notice", "map", "bulletin", "transit", "layout", "groups"):
        report["source_forms"] = {key: text[a:b] for key, (a, b) in result["evidence"].items()}
        report["range_warning"] = "Read grouped labels in context. No individual members inferred."
    if method in ("copy","location","context"):
        report["description_spans"] = result["description_spans"]
        report["descriptive_review"] = [text[a:b] for a, b in result["description_spans"]]
        if report["description_spans"]:
            report["review"] = "Read the marked location directions. Never infer a lift ID from the location."
    if method in ("copy","location", "context", "notice"):
        report["warnings"] = result["warnings"]
    if method == "copy":
        report["affected"]=result["affected"]
        # Candidate evidence can contain several mentions of the same ID.
        # Keep the actual passenger occurrence distinct from a work instruction.
        report["recommendation_spans"] = {k: result["evidence"][k] for k in result["model"]}
        for field in ("partial_service", "status_limits", "availability", "lift_ranges", "range_conflicts"):
            if result.get(field):
                report[field] = result[field]
        for field in ("staff", "qualified", "purpose_limits", "access_points", "approaches"):
            report[field] = result.get(field, [])
        if result.get("work_windows"):
            report["work_windows"] = result["work_windows"]
            report["overlapping_lifts"] = result.get("overlapping_lifts", [])
        if result.get("explicit_forms"):
            report["explicit_forms"] = result["explicit_forms"]
            report["review"] = "Verify each indicated letter, direction and service period in the original."
        if result.get("projected"):
            report["noun_first_scores"] = result["projected"]
        if result.get("grouped"):
            report["shared_instruction_anchor"] = result["grouped"]
            report["range_warning"] = "Printed list members share a verb. No numeric ranges expanded."
        for key in ("paths","assisted","condition_spans"):
            report[key]=result[key]
        for key,span in result["evidence"].items():
            if span not in evidence.setdefault(key,[]):
                evidence[key].append(span)
        if result["paths"] or result["condition_spans"]:
            report["review"]="Hold for verification. Keep each direction separate and check the access conditions."
        report["goods"]=result["goods"]
        report["steps"]=result["steps"]
        if result["steps"]:
            report["review"]="Check each lift movement in one direction at a time. Platform references cannot identify a lift."
        if result["goods"]:
            report["review"]="Keep goods instructions separate. Verify passenger wording against the source."
        report["maintenance"]=result["maintenance"]
        if result["maintenance"]:
            report["review"]="Check the equipment named in the work notice and verify any replacement separately."
        report["spacing_repaired"]=result["spacing_repaired"]
        report["track_leads"]=result["track_leads"]
        report["support"]=result["support"]
        if report["track_leads"]:
            report["review"]="Check the track and lift references together. A shared location cannot confirm the lift."
    if method in ("copy","location"):
        for key in ("map_leads","update_spans","excluded","places"):
            report[key] = result[key]
        if result["update_spans"]:
            report["review"] = "Check the restoration wording before reusing any earlier instruction."
    if method in ("copy","location", "context", "map", "notice"):
        report["mention_groups"] = [dict(ids=[k for k, _, _ in m.codes], spans=[[a, b] for _, a, b in m.codes])
                                    for m in groups]
    if method in ("copy","location", "context", "notice", "map", "bulletin"):
        report["conflicts"] = result["conflicts"]
        if result.get("work_windows"):
            report["review"] = "Hold for verification. Read each dated instruction separately and check for revised dates."
        if result["conflicts"]:
            report["review"] = ("Hold for review. The same ID appears in an affected field and a recommendation. "
                                "Check both source positions. Do not rely on this as travel guidance.")
    if method == "copy":
        report["entry_review"] = entry_review.unresolved(text, result)
        if cue := passenger_cue(text, result):
            report["passenger_cue"] = cue
            report["review"] += " Passenger wording found. Check for assistance instructions in the original."
        if result.get("advice"):
            report["advice"] = result["advice"]
            report["review"] += " Keep the passenger group and the service instructions together."
        if result.get("lift_ranges"):
            report["review"] += " Hold for review. Keep the range intact and verify any intervening unit in the draft."
        if result.get("partial_service"):
            report["review"] += " Check the work period for each lift. Some service remains in this group."
        if result.get("substitute_check"):
            report["substitute_check"] = result["substitute_check"]
            report["review"] += " Hold the proposed substitute. Verify passenger authorization and limits."
        if report["entry_review"]:
            report["review"] += " Hold for review. Match each starting point to the original lift instruction by hand."
        restricted = {r["id"] for r in report["staff"] + report["goods"]}
        report["shared_purpose_ids"] = sorted(restricted.intersection(report["recommended_ids"]))
        if report["shared_purpose_ids"]:
            report["review"] += (" Hold for review. The same lift appears in passenger and work directions."
                                 " Check which occurrence applies to the draft.")
        elif report["staff"]:
            report["review"] += " Keep staff instructions separate from passenger directions."
        report["review_only"] = result.get("review_only", [])
        if report["review_only"]:
            report["review"] += (" Hold for review. Check the flagged sign, work or delivery wording."
                                 " Check passenger use and dates with the operator before copying it.")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["linear", "llama", "mention-linear", "mention-llama", *READERS],
                        required=True, help="Use copy for the latest offline text reader.")
    args = parser.parse_args()
    try:
        text = sys.stdin.buffer.read(64004).decode("utf-8-sig")
        report = read(text, args.model)
    except (ValueError, local.LocalError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(report, indent=2))
    if report["failed"]:
        raise SystemExit(1)
