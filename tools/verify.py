"""Reproduce the local tests, frozen scores and portable replay without cloud access."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PYTHON = [sys.executable, "-B"]


def report(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8-sig"))


def summary(task, output):
    if task == "tests":
        count = re.search(r"^Ran (\d+) tests? in ", output, re.MULTILINE)
        skipped = re.search(r"skipped=(\d+)", output)
        n = int(count[1]) if count else 0
        ignored = int(skipped[1]) if skipped else 0
        if n <= ignored or not re.search(r"^OK\b", output, re.MULTILINE):
            raise ValueError("No completed test suite detected")
        return f"{n} discovered, {ignored} skipped"
    if task == "evaluate":
        saved = report("results.json")
        return (f"{saved['cases']} archive cases reproduced, "
                f"{saved['possible_edges']} possible and {saved['confirmed_edges']} bounded references")
    if task == "retrieve":
        saved = report("retrieval.json")
        score = saved["methods"]["id_alias"]
        return (f"{saved['total']} example drafts, number and place rules found "
                f"{score['tp']}/{saved['expected']} labeled lines with {score['fp']} extra")
    if task == "replay":
        trace = report("sprite-trace.json")
        counts = Counter(row["connector"] for row in trace)
        if not (ROOT / "artifacts" / "Detour-Loop.html").stat().st_size:
            raise ValueError("Empty replay")
        return (f"{len(trace)} recorded decisions, {counts['connected']} recorded queries, "
                f"{counts['cached']} cached, {counts['idle']} idle")
    if task in ("editor_search", "editor_search --hard"):
        scores = report("search-challenge.json" if task.endswith("--hard")
                        else "search-transfer.json")["summary"]
        supported, controls = scores["answerable"], scores["control"]
        return (f"Recorded hybrid top two found relevant lines on {supported['hybrid']['top2']}/"
                f"{supported['n']} prompts, suggestions on {controls['hybrid']['any_result']}/"
                f"{controls['n']} unsupported prompts")
    if task == "check_lab":
        rows = [line for line in output.splitlines() if " disagreements " in line]
        if rows:
            return ", ".join(f"{key} disagreements {len(json.loads(details))}"
                             for key, details in (line.split(" disagreements ", 1) for line in rows)) + " | " + output.strip().splitlines()[-1]
    lines = output.strip().splitlines()
    return lines[-1][:180] if lines else "Completed"


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    env = dict(os.environ, DETOUR_PINECONE="", PYTHONDONTWRITEBYTECODE="1",
               PYTHONIOENCODING="utf-8", PYTHONOPTIMIZE="0")
    print("Detour Loop | Offline verification | No live provider checks", flush=True)
    tasks = [
        ("tests", [*PYTHON, "-m", "unittest", "discover", "-s", "tests"]),
        ("evaluate", [*PYTHON, "tools/evaluate.py"]),
        ("retrieve", [*PYTHON, "tools/retrieve.py"]),
        ("forecast", [*PYTHON, "tools/forecast.py"]),
        ("language first", [*PYTHON, "tools/language_eval.py"]),
        ("language second", [*PYTHON, "tools/language_eval.py", "--second"]),
        ("language third", [*PYTHON, "tools/language_eval.py", "--third"]),
        ("language fourth", [*PYTHON, "tools/language_eval.py", "--fourth"]),
        ("language regression", [*PYTHON, "tools/language_eval.py", "--current"]),
        ("December sample", [*PYTHON, "tools/sample_recent.py"]),
        ("real notices", [*PYTHON, "tools/agency_eval.py"]),
        ("real regressions", [*PYTHON, "tools/agency_eval.py", "--current"]),
        ("whole notices", [*PYTHON, "tools/full_notices.py"]),
        ("cross-agency", [*PYTHON, "tools/cross_agency.py"]),
        ("station guide", [*PYTHON, "tools/guide_eval.py"]),
        ("station guide retest", [*PYTHON, "tools/guide_eval.py", "--current"]),
        ("Canadian notices", [*PYTHON, "tools/canada.py"]),
        ("fitted role model", [*PYTHON, "tools/train_lift.py"]),
        ("per-mention training", [*PYTHON, "tools/train_mentions.py"]),
        ("table training", [*PYTHON, "tools/train_structured.py"]),
        ("group training", [*PYTHON, "tools/train_groups.py"]),
        ("agency comparison", [*PYTHON, "tools/agency_transfer.py"]),
        ("tables on new publishers", [*PYTHON, "tools/structured_transfer.py"]),
        ("station map training", [*PYTHON, "tools/train_map.py"]),
        ("station map comparison", [*PYTHON, "tools/map_study.py"]),
        ("bulletin training", [*PYTHON, "tools/train_bulletin.py"]),
        ("bulletin comparison", [*PYTHON, "tools/bulletin_study.py"]),
        ("transit training", [*PYTHON, "tools/train_transit.py"]),
        ("transit comparison", [*PYTHON, "tools/transit_study.py"]),
        ("layout training", [*PYTHON, "tools/train_layout.py"]),
        ("layout transfer", [*PYTHON, "tools/layout_transfer.py"]),
        ("group transfer", [*PYTHON, "tools/group_transfer.py"]),
        ("known outage regression", [*PYTHON, "tools/group_transfer.py", "--retest"]),
        ("outage development", [*PYTHON, "tools/outage_development.py"]),
        ("outage follow-up", [*PYTHON, "tools/outage_followup.py"]),
        ("outage transfer", [*PYTHON, "tools/outage_study.py"]),
        ("local extraction", [*PYTHON, "tools/local_study.py"]),
        ("candidate classification", [*PYTHON, "tools/grounded_study.py"]),
        ("highlighted candidates", [*PYTHON, "tools/grounded_study.py", "--highlight"]),
        ("station route steps", [*PYTHON, "tools/route_study.py"]),
        ("revised station routes", [*PYTHON, "tools/route_study.py", "--revised"]),
        ("input overlap", [*PYTHON, "tools/step_overlap.py"]),
        ("known data and sensitivity", [*PYTHON, "tools/local_audit.py"]),
        ("masked directions", [*PYTHON, "tools/direction_study.py"]),
        ("operator transfer", [*PYTHON, "tools/operator_check.py"]),
        ("operator retest", [*PYTHON, "tools/operator_check.py", "--current"]),
        ("signs first", [*PYTHON, "tools/sign_check.py"]),
        ("signs retest", [*PYTHON, "tools/sign_check.py", "--current"]),
        ("follow-up search", [*PYTHON, "tools/followup.py"]),
        ("initial review depth", [*PYTHON, "tools/review_depth.py"]),
        ("closure copy comparison", [*PYTHON, "tools/closure_edits.py"]),
        ("masked equipment classifier", [*PYTHON, "tools/train_relations.py"]),
        ("equipment role transfer checks", [*PYTHON, "tools/relation_study.py"]),
        ("first readings after model freeze", [*PYTHON, "tools/relation_field.py"]),
        ("document scope and corrections", [*PYTHON, "tools/document_study.py"]),
        ("frozen candidate coverage", [*PYTHON, "tools/reader_coverage.py"]),
        ("municipal elevator cabins", [*PYTHON, "tools/transit_cabins.py"]),
        ("Detroit and Buffalo", [*PYTHON, "tools/street_review.py"]),
        ("frozen passenger precision and recall", [*PYTHON, "tools/numbered_validation.py"]),
        ("Aichi inspection counts and PDF comparisons", [*PYTHON, "tools/aichi_review.py"]),
        ("Platform numbers, assisted access and HTML controls", [*PYTHON, "tools/platform_review.py"]),
        ("public alert sample", [*PYTHON, "tools/shift_feeds.py"]),
        ("quantities and locations", [*PYTHON, "tools/alert_controls.py"]),
        ("frozen closure diagnosis", [*PYTHON, "tools/closure_trace.py"]),
        ("public alert selection and supplementary cases", [*PYTHON, "tools/copy_review.py"]),
        ("heading and body comparisons", [*PYTHON, "tools/field_loss.py"]),
        ("passenger code boundaries", [*PYTHON, "tools/code_spans.py"]),
        ("lift identity and draft warnings", [*PYTHON, "tools/identity_audit.py"]),
        ("report comparison", [*PYTHON, "tools/board_review.py"]),
        ("report comparison freshness", [*PYTHON, "tools/board_review.py", "--check"]),
        ("revised MBTA notices and warning coverage", [*PYTHON, "tools/update_audit.py"]),
        ("revision continuity and overlap", [*PYTHON, "tools/change_audit.py"]),
        ("read-only revision exercise", [*PYTHON, "tools/change_demo.py"]),
        ("revision exercise freshness", [*PYTHON, "tools/change_demo.py", "--check"]),
        ("additional frozen operators", [*PYTHON, "tools/frozen_operators.py"]),
        ("copy error replay", [*PYTHON, "tools/number_edits.py"]),
        ("blind rereading form", [*PYTHON, "tools/operator_panel.py"]),
        ("historical Boston wording", [*PYTHON, "tools/lamp_audit.py"]),
        ("Boston format sensitivity", [*PYTHON, "tools/lamp_formats.py"]),
        ("line wrapping and stable source offsets", [*PYTHON, "tools/reflow_study.py"]),
        ("ferry and location readings", [*PYTHON, "tools/closure_field.py"]),
        ("second location group", [*PYTHON, "tools/wayfinding_confirm.py"]),
        ("first outside locations", [*PYTHON, "tools/wayfinding_check.py"]),
        ("location edits", [*PYTHON, "tools/where_lift.py"]),
        ("authority controls", [*PYTHON, "tools/authority_check.py"]),
        ("third line comparison", [*PYTHON, "tools/second_look.py"]),
        ("staged draft review", [*PYTHON, "tools/staged_review.py"]),
        ("staged review freshness", [*PYTHON, "tools/staged_review.py", "--check"]),
        ("timed review study", [*PYTHON, "tools/timed_review.py"]),
        ("balanced evidence check", [*PYTHON, "tools/evidence_trial.py"]),
        ("station search", [*PYTHON, "tools/wide_eval.py"]),
        ("search release", [*PYTHON, "tools/search_audit.py", "--release"]),
        ("search audit", [*PYTHON, "tools/search_audit.py"]),
        ("editor exercise", [*PYTHON, "tools/editor_trial.py"]),
        ("blind review", [*PYTHON, "tools/human_review.py", "build"]),
        ("frozen volunteer reader", [*PYTHON, "tools/panel.py", "--check"]),
        ("volunteer pilot", [*PYTHON, "tools/build_volunteer.py"]),
        ("offline location comparison", [*PYTHON, "tools/location_review.py"]),
        ("Pinecone selector", [*PYTHON, "tools/lookup_eval.py"]),
        ("Pinecone confirmation", [*PYTHON, "tools/lookup_eval.py", "--final"]),
        ("direct warnings", [*PYTHON, "tools/warning_check.py"]),
        ("first operator and role checks", [*PYTHON, "tools/role_audit.py"]),
        ("revised exit directions", [*PYTHON, "tools/role_retest.py"]),
        ("first directions", [*PYTHON, "tools/unnumbered.py"]),
        ("locked passenger roles", [*PYTHON, "tools/purpose_audit.py"]),
        ("retested passenger roles", [*PYTHON, "tools/purpose_audit.py", "--current"]),
        ("metro first predictions", [*PYTHON, "tools/metro_audit.py"]),
        ("metro development retest", [*PYTHON, "tools/metro_audit.py", "--current"]),
        ("retested directions", [*PYTHON, "tools/direction_retest.py"]),
        ("service feed decisions", [*PYTHON, "tools/feed_audit.py"]),
        ("affected lift substitutions", [*PYTHON, "tools/swap_audit.py"]),
        ("outage draft checks", [*PYTHON, "tools/status_audit.py"]),
        ("matched draft controls", [*PYTHON, "tools/swap_scale.py"]),
        ("operator exposure", [*PYTHON, "tools/operator_gate.py"]),
        ("first copy readings", [*PYTHON, "tools/copy_first.py"]),
        ("fictional unit training", [*PYTHON, "tools/train_units.py"]),
        ("editorial decisions", [*PYTHON, "tools/copy_audit.py"]),
        ("station status review", [*PYTHON, "tools/watch_audit.py"]),
        ("identifier changes", [*PYTHON, "tools/identifier_audit.py"]),
        ("context weights", [*PYTHON, "tools/train_context.py"]),
        ("transfer and known cases", [*PYTHON, "tools/context_eval.py"]),
        ("updated recommendations", [*PYTHON, "tools/update_readings.py"]),
        ("boundary timing", [*PYTHON, "tools/revision_audit.py"]),
        ("editor prompts", [*PYTHON, "tools/attention.py"]),
        ("unnumbered lift steps", [*PYTHON, "tools/steps_audit.py"]),
        ("movement transfer", [*PYTHON, "tools/step_transfer.py"]),
        ("movement retest", [*PYTHON, "tools/step_transfer.py", "--current"]),
        ("prose first", [*PYTHON, "tools/prose_audit.py"]),
        ("prose retest", [*PYTHON, "tools/prose_audit.py", "--current"]),
        ("harmless rewording", [*PYTHON, "tools/paraphrases.py"]),
        ("instruction first", [*PYTHON, "tools/instruction_audit.py"]),
        ("instruction retest", [*PYTHON, "tools/instruction_audit.py","--current"]),
        ("assistance first", [*PYTHON, "tools/assistance_audit.py"]),
        ("assistance retest", [*PYTHON, "tools/assistance_audit.py","--current"]),
        ("condition transfer", [*PYTHON, "tools/condition_transfer.py"]),
        ("condition retest", [*PYTHON, "tools/condition_transfer.py","--current"]),
        ("board first", [*PYTHON, "tools/board_check.py"]),
        ("board retest", [*PYTHON, "tools/board_check.py", "--current"]),
        ("regional first", [*PYTHON, "tools/regional_check.py"]),
        ("regional retest", [*PYTHON, "tools/regional_check.py", "--current"]),
        ("regional follow-up", [*PYTHON, "tools/regional_check.py", "--holdout"]),
        ("role rotations", [*PYTHON, "tools/list_challenge.py"]),
        ("named alternatives first", [*PYTHON, "tools/passage_check.py"]),
        ("named alternatives retest", [*PYTHON, "tools/passage_check.py", "--current"]),
        ("named alternatives follow-up", [*PYTHON, "tools/passage_check.py", "--confirmation"]),
        ("entrance and identity checks", [*PYTHON, "tools/entrance_check.py"]),
        ("works first", [*PYTHON, "tools/window_check.py"]),
        ("works retest", [*PYTHON, "tools/window_check.py", "--current"]),
        ("works follow-up", [*PYTHON, "tools/window_check.py", "--confirmation"]),
        ("conditional instructions", [*PYTHON, "tools/qualifier_check.py"]),
        ("conditional follow-up", [*PYTHON, "tools/qualifier_check.py", "--fresh"]),
        ("omission decisions", [*PYTHON, "tools/omission_check.py"]),
        ("access points", [*PYTHON, "tools/access_check.py"]),
        ("access follow-up", [*PYTHON, "tools/access_check.py", "--fresh"]),
        ("passenger uses", [*PYTHON, "tools/passenger_check.py"]),
        ("passenger follow-up", [*PYTHON, "tools/passenger_check.py", "--fresh"]),
        ("passenger context", [*PYTHON, "tools/contexts_check.py"]),
        ("context follow-up", [*PYTHON, "tools/contexts_check.py", "--fresh"]),
        ("grouped instructions", [*PYTHON, "tools/group_check.py"]),
        ("group follow-up", [*PYTHON, "tools/group_check.py", "--fresh"]),
        ("layout and access", [*PYTHON, "tools/layout_check.py"]),
        ("layout follow-up", [*PYTHON, "tools/layout_check.py", "--fresh"]),
        ("role regression", [*PYTHON, "tools/roles_check.py"]),
        ("role follow-up", [*PYTHON, "tools/roles_check.py", "--fresh"]),
        ("clause training", [*PYTHON, "tools/train_clauses.py"]),
        ("clause input overlap", [*PYTHON, "tools/clause_novelty.py"]),
        ("audience models", [*PYTHON, "tools/train_audience.py"]),
        ("clause transfer", [*PYTHON, "tools/clause_check.py"]),
        ("clause follow-up", [*PYTHON, "tools/clause_check.py", "--fresh"]),
        ("section regression", [*PYTHON, "tools/handoff_check.py"]),
        ("section follow-up", [*PYTHON, "tools/handoff_check.py", "--fresh"]),
        ("paragraph scope", [*PYTHON, "tools/paragraph_check.py"]),
        ("paragraph follow-up", [*PYTHON, "tools/paragraph_check.py", "--fresh"]),
        ("instruction scope", [*PYTHON, "tools/scope_check.py"]),
        ("instruction field check", [*PYTHON, "tools/scope_check.py", "--fresh"]),
        ("conditional access", [*PYTHON, "tools/conditions_check.py"]),
        ("conditional access field check", [*PYTHON, "tools/conditions_check.py", "--fresh"]),
        ("multilingual free text", [*PYTHON, "tools/multilingual_check.py"]),
        ("multilingual field check", [*PYTHON, "tools/multilingual_check.py", "--fresh"]),
        ("linked access", [*PYTHON, "tools/linked_check.py"]),
        ("linked access field check", [*PYTHON, "tools/linked_check.py", "--fresh"]),
        ("passenger support checks", [*PYTHON, "tools/actions_check.py"]),
        ("direct assistance check", [*PYTHON, "tools/actions_check.py", "--fresh"]),
        ("passenger context replay", [*PYTHON, "tools/advice_check.py"]),
        ("new passenger context", [*PYTHON, "tools/advice_check.py", "--fresh"]),
        ("passenger cues", [*PYTHON, "tools/cues_check.py", "--fresh"]),
        ("Scandinavian assistance", [*PYTHON, "tools/nordic_check.py"]),
        ("Norwegian and outage triage", [*PYTHON, "tools/priority_check.py"]),
        ("Outage controls", [*PYTHON, "tools/priority_check.py", "--detours"]),
        ("Norwegian directions", [*PYTHON, "tools/priority_check.py", "--travel"]),
        ("Japanese works and Norwegian guidance", [*PYTHON, "tools/works_check.py"]),
        ("Dated lift rows and boarding requests", [*PYTHON, "tools/dated_check.py"]),
        ("Multi-lift restrictions and access limits", [*PYTHON, "tools/banks_check.py"]),
        ("Shutdown headings and barriers", [*PYTHON, "tools/sections_check.py"]),
        ("Japanese ranges and Norwegian access", [*PYTHON, "tools/ranges_check.py"]),
        ("Passenger assignments by source", [*PYTHON, "tools/assignments_check.py"]),
        ("Rotating closures and Japanese access", [*PYTHON, "tools/phases_check.py"]),
        ("Rotation and service limits", [*PYTHON, "tools/rotation_check.py"]),
        ("Busan reciprocal pairs", [*PYTHON, "tools/busan.py"]),
        ("arrival regression", [*PYTHON, "tools/arrival_check.py"]),
        ("arrival follow-up", [*PYTHON, "tools/arrival_check.py", "--fresh"]),
        ("arrival edit comparison", [*PYTHON, "tools/arrival_edits.py"]),
        ("reuse decisions", [*PYTHON, "tools/carryover.py"]),
        ("one editor review windows", [*PYTHON, "tools/review_capacity.py"]),
        ("current decisions across revisions", [*PYTHON, "tools/current_review.py"]),
        ("review schedules", [*PYTHON, "tools/recheck.py"]),
        ("hourly workload", [*PYTHON, "tools/workload.py"]),
        ("draft workload", [*PYTHON, "tools/impact.py"]),
        ("number, word, place and ranked lists", [*PYTHON, "tools/shortlist.py"]),
        ("Back Bay and a lift-number index", [*PYTHON, "tools/editor_value.py"]),
        ("local watch between Boston checkpoints", [*PYTHON, "tools/watch_rehearsal.py"]),
        ("replay", [*PYTHON, "tools/replay.py"]),
        ("guided showcase", [*PYTHON, "tools/showcase.py"]),
        ("number search comparison", [*PYTHON, "tools/number_search.py"]),
        ("judge rehearsal", [*PYTHON, "tools/judge_rehearsal.py"]),
        ("judge rehearsal freshness", [*PYTHON, "tools/judge_rehearsal.py", "--check"]),
        ("Pinecone ranks and source withdrawals", [*PYTHON, "tools/citation_audit.py"]),
        ("New questions and Boston copy review", [*PYTHON, "tools/shift_audit.py"]),
        ("Draft detail warnings and FAQ comparison", [*PYTHON, "tools/evidence_audit.py"]),
        ("Unseen operator questions and fictional conditions", [*PYTHON, "tools/semantic_audit.py"]),
        ("Source and warning retention on practice drafts", [*PYTHON, "tools/semantic_practice.py"]),
        ("Conditions, new public questions and retained evidence", [*PYTHON, "tools/condition_audit.py"]),
        ("Explanations, requirements and costs across two trials", [*PYTHON, "tools/request_audit.py"]),
        ("Fare trials and preserved editor warnings", [*PYTHON, "tools/fare_audit.py"]),
        ("Requested details and missing answers", [*PYTHON, "tools/detail_audit.py"]),
        ("Missing answers on two frozen FAQ samples", [*PYTHON, "tools/support_audit.py"]),
        ("Booking facts and indirect answers", [*PYTHON, "tools/booking_audit.py"]),
        ("Conditions and unfamiliar questions", [*PYTHON, "tools/wording_audit.py"]),
        ("Read-only evidence pointers", [*PYTHON, "tools/pointer_audit.py"]),
        ("Local passage fit", [*PYTHON, "tools/fit_passages.py"]),
        ("Missing evidence and withdrawn passages", [*PYTHON, "tools/absence_audit.py"]),
        ("Independent missing-answer comparison", [*PYTHON, "tools/gap_audit.py"]),
        ("Standalone passage fit", [*PYTHON, "tools/fit_single.py"]),
        ("Standalone judgments and withdrawals", [*PYTHON, "tools/single_audit.py"]),
        ("Both recorded Pinecone slots", [*PYTHON, "tools/single_search.py"]),
        ("Per-part evidence and both frozen trials", [*PYTHON, "tools/coverage_audit.py"]),
        ("Missing evidence in multi-part requests", [*PYTHON, "tools/chain_audit.py"]),
        ("Equivalent wording and unsupported suggestions", [*PYTHON, "tools/form_audit.py"]),
        ("Requested facts, evidence and lost answers", [*PYTHON, "tools/fact_audit.py"]),
        ("Sufficiency fit and held-out batches", [*PYTHON, "tools/fit_sufficiency.py"]),
        ("Insufficient evidence and replacement citations", [*PYTHON, "tools/replacement_audit.py"]),
        ("Independent passage judgments", [*PYTHON, "tools/complete_audit.py"]),
        ("Pinecone searches and fact-level Sprite review", [*PYTHON, "tools/fact_desk_audit.py"]),
        ("Local reader on recorded station searches", [*PYTHON, "tools/fact_desk_reader.py"]),
        ("Fresh fact retrieval and clause checks", [*PYTHON, "tools/witness_audit.py"]),
        ("Replacement evidence and offline handoffs", [*PYTHON, "tools/context_guard_audit.py"]),
        ("Independent passage alignment", [*PYTHON, "tools/alignment_audit.py"]),
        ("Manual review order on new sources", [*PYTHON, "tools/reading_audit.py"]),
        ("Independent follow-up questions", [*PYTHON, "tools/linked_audit.py"]),
        ("Sprite restart and saved citations", [*PYTHON, "tools/citation_page.py"]),
        ("Pinecone review freshness", [*PYTHON, "tools/citation_page.py", "--check"]),
        ("review marks and expired estimates", [*PYTHON, "tools/review_marks.py"]),
        ("clock cancellation across six periods", [*PYTHON, "tools/clock_audit.py"]),
        ("browser and standalone reader comparison", [*PYTHON, "tools/interchange.py"]),
        ("public alert directory", [*PYTHON, "tools/directory_screen.py"]),
        ("same-event language readings", [*PYTHON, "tools/notice_languages.py"]),
        ("flagged language groups", [*PYTHON, "tools/language_queue.py"]),
        ("editor briefing", [*PYTHON, "tools/editor_briefing.py"]),
        ("editor briefing freshness", [*PYTHON, "tools/editor_briefing.py", "--check"]),
        ("multilingual replay", [*PYTHON, "tools/reach.py"]),
        ("showcase freshness", [*PYTHON, "tools/showcase.py", "--check"]),
        ("entry evidence and release consistency", [*PYTHON, "tools/entry_check.py"]),
        ("confirm", [*PYTHON, "tools/confirm.py"]),
    ]
    node = shutil.which("node")
    omitted = []
    for path in ("tools/transfer.py", "tools/editor_search.py", "tools/check_lab.cjs", "tools/check_board.cjs",
                 "tools/check_recount.cjs", "tools/recount_shift.cjs"):
        if not (ROOT / path).is_file():
            omitted.append(f"{path} is absent")
        elif path.endswith(".cjs") and not node:
            omitted.append(f"{path} requires Node.js")
        else:
            runner = [node] if path.endswith(".cjs") else PYTHON
            tasks.append((Path(path).stem, [*runner, path]))
            if path == "tools/editor_search.py":
                tasks.append(("editor_search --hard", [*PYTHON, path, "--hard"]))
    failures = 0
    for task, command in tasks:
        try:
            result = subprocess.run(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    # Discovery runs the entire Python suite in one process.
                                    encoding="utf-8", errors="replace", timeout=900 if task == "tests" else 180)
            if result.returncode:
                tail = "\n".join(result.stdout.strip().splitlines()[-12:])
                raise ValueError(f"exit {result.returncode}\n{tail[:1600]}")
            print(f"[PASS] {task} | {summary(task, result.stdout)}", flush=True)
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
            failures += 1
            detail = str(error)
            for path in (str(ROOT), str(Path.home())):
                detail = detail.replace(path.replace("\\", "\\\\"), ".").replace(path, ".")
            print(f"[FAIL] {task} | {detail}", flush=True)
    for reason in omitted:
        print(f"[SKIP] {reason}")
    print(f"{len(tasks) - failures} checks passed, {failures} failed, {len(omitted)} optional tools skipped.")
    return int(bool(failures))


if __name__ == "__main__":
    # Preserve failures containing multilingual source text on legacy Windows terminals.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
