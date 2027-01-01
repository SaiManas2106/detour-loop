"""Verify the entry's main claims against saved results. No accounts or posting."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import aichi_review, board_review, change_audit, change_demo, field_loss, rouen_review, shuttle_review, staged_review
from tools import clock_audit, editor_briefing, platform_review, review_marks, search_recovery, timed_review
from tools import editor_value, minute_review, shift_demo, shortlist, watch_rehearsal
from tools import judge_rehearsal, number_search

SITE = "https://saimanas2106.github.io/detour-loop/"
REPO = "https://github.com/SaiManas2106/detour-loop"
RULES = "https://fly.io/hackmas/"
FORM = "https://docs.google.com/forms/d/e/1FAIpQLSfyfa0GMCBakU0rt54H54aFKYaVroS7R0yL96fNtbItREuRxg/viewform"
ENTRY_DEMO = SITE + "demo/#minute"
DEMO_BUILD = "b81f11cc14c8495a91ecefcffe1b3e2fb6a7548fb7184109aaebb1b70b3400d8"
DESCRIPTION = ("Detour Loop helps transit editors catch directions that send riders from one broken elevator "
               "to another. It runs on a Fly.io Sprite, finds related draft lines through the Pinecone connector "
               "and reopens the review when a repair estimate expires.")
DEPLOYED = {
    "citations/": "e75eacaac9ae6acd76af186b8687f2af9b451404d22f184c5c1d62a99fd297db",
    "verify/": "5c14ce65d5bebe787ea3bfddfbac7e8e904f3ae6218067b63de750cd52237994",
    "briefing/": "3762b39550bab7d0636773b438e1fe8f7e7a6ba76d4162bd3a4727060e47185d",
    "changes/": "3070fa85c683f8b3d24430fc05972eed1245a568192541be937de27ef9312461",
    "": "36dff5e826f8092acc285fd28bfc3e1466dd7f011c19228867b887541c02cc71",
    "demo/": DEMO_BUILD,
    "window/": "7b4c78ead324f848eb1e5fd08dfe7470020316b775981576a4f64b9c92b0537c",
    "review/": "2272ba1954a1035f5d67b33b3c58ff5c8b43f3716efc7aa5efd6b47eb2e768de",
}
GUIDE = ROOT / "docs" / "entry-evidence.md"
SPRITE_REVISION = "29a96432545b4c38a91fccf317911e17039ce06d"
SPRITE_FILES = ("engine.py", "language.py", "pinecone_gateway.py", "data/sprite-trace.json",
                "data/advisories.json", "data/bulletins.json")
SPRITE_DIGEST = "03622c2ec10c72ba8bd50a0ff730c1b96d33229c9885b5620963f3454b32a8f3"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_sprite_files(root=ROOT):
    """Compare six specific files with the run revision. Never imply a new remote test."""
    digest = hashlib.sha256()
    for path in SPRITE_FILES:
        contents = (root / path).read_bytes().replace(b"\r\n", b"\n")
        digest.update(path.encode() + b"\0" + contents + b"\0")
    require(digest.hexdigest() == SPRITE_DIGEST, "Reassess the Sprite comparison with " + SPRITE_REVISION)


def block(html, key):
    tag = '<script type="application/json" id="' + key + '">'
    require(html.count(tag) == 1, "Missing or duplicate " + key)
    return json.loads(html.split(tag)[1].split("</script>")[0])


def check_timeline(boston, trace):
    observed = [s for s in trace if s["station"] == "maverick"]
    require(len(observed) == len(boston) == 4, "Expected four recorded Boston checks")
    for snap, run in zip(boston, observed, strict=True):
        require(all(snap[k] == run[k] for k in ("at", "status", "connector", "version")),
                "Boston time, status, search or revision changed")
        for field, action in (("held", "hold"), ("recheck", "review")):
            ids = sorted(d["id"] for d in snap["drafts"] if d["action"] == action)
            require(ids == sorted(run[field]), "Boston draft decisions changed")


def evidence(html, trace, panel):
    data = block(html, "recording")
    study = data["research"]
    # Derive the workload from the actual public recording, independently of
    # the desk's case builder. Leave the 32 development questions out.
    cases = [row for row in study["wide"] if row["split"] in staged_review.SIZES]
    require(Counter(row["split"] for row in cases) == staged_review.SIZES and
            len({row["id"] for row in cases}) == len(cases), "Wrong search exercise coverage")
    costs = {policy: Counter() for policy in ("pairs", "rest")}
    for row in cases:
        order = [doc["id"] for doc in row["docs"]]
        require(len(order) == 12 and set(row["expected"]) <= set(order) and
                all(doc["station"] == row["station"] for doc in row["docs"]), "Wrong evidence pool")
        for policy, cost in costs.items():
            cost.update(staged_review.simulate(order, row["expected"], policy))
    require(costs["pairs"]["incomplete"] == costs["rest"]["incomplete"] == 0,
            "The simulated reader missed an available fact")
    boston = data["observations"]["maverick"]
    check_timeline(boston, trace)
    comparison = shortlist.calculate(data)
    shortlist.check_report(comparison, (ROOT / "docs/shortlist.md").read_text(encoding="utf-8"))
    require(block(html, "shortlistAudit") == comparison, "Reconcile the number and keyword comparison")
    require(SITE + "verify/#drafts" in html and SITE + "verify/#search" in html,
            "The demo needs both verification links")
    recovery = search_recovery.verify(trace, data["observations"])
    reviews = review_marks.verify(trace)
    watch = watch_rehearsal.verify(watch_rehearsal.run(), watch_rehearsal.REPORT.read_text(encoding="utf-8"))
    periods = clock_audit.verified_data()
    require(block(html, "clockAudit") == clock_audit.demo(periods), "Timing display differs from the offline replay")
    require(block(html, "minuteAudit") == minute_review.build(data, block(html, "clockAudit")),
            "Recheck the one-minute review against the Sprite and the local watch")
    shift = shift_demo.build(data)
    require(block(html, "shiftAudit") == shift,
            "Recheck the new questions, ranked sentences and Boston withdrawal trials")
    clock = dict(periods["total"])
    incident = clock_audit.maverick()
    clock.update(expiry=clock_audit.boston(incident["due"]), edit=clock_audit.boston(incident["update"]),
                 gap=clock_audit.duration(incident["delay"]))
    require(review_marks.report(reviews) == review_marks.REPORT.read_text(encoding="utf-8"),
            "The review mark evidence has changed")
    require(reviews["stats"]["persisted"] == reviews["stats"]["undone"] == len(trace),
            "Incomplete persistence or undo exercise")
    briefing = editor_briefing.build(study["wide"])
    require(editor_briefing.report(briefing) == editor_briefing.REPORT.read_text(encoding="utf-8"),
            "The question pairs or language review changed")
    require(hashlib.sha256(editor_briefing.page(briefing).encode()).hexdigest() == DEPLOYED["briefing/"],
            "The briefing differs from its verified release")
    from tools import showcase
    require(block(html, "headingAudit") == showcase.heading_example(), "Heading comparison changed")
    require([x["status"] for x in boston] == ["limited", "loop", "unknown", "updated"], "Boston order")
    require({(x["from"], x["to"]) for x in boston[1]["links"] if x["use"] == "exit"}
            == {("965", "966"), ("966", "965")}, "Boston loop")
    counts = Counter(r["connector"] for r in trace)
    require(counts == study["impact"]["connector"], "Sprite trace and demo differ")
    hits = sum(len(r["hits"]) for r in trace)
    require(len(trace) == counts.total() == sum(map(len, data["observations"].values())), "Observation count")
    measures = study["impact"]["methods"]
    first = measures["revised"]
    require(first["original"]["tp"] == first["lines"] == study["impact"]["expected"]
            and first["original"]["fn"] == 0 and measures["simple"]["lines"] == first["lines"]
            and measures["simple"]["original"]["tp"] == first["original"]["tp"], "Shortlist or baseline changed")
    prior = measures["previous"]
    for method in (prior, first, measures["simple"]):
        counts_strict = method["strict"]
        require(counts_strict["tp"] + counts_strict["fp"] == method["lines"]
                and counts_strict["fn"] == 0 and counts_strict["tp"] == first["strict"]["tp"],
                "Check strict shortlist labels")
    fields = block(html, "fieldAudit")["rows"]
    workload = study["workload"]
    require(len(workload["full_ms"]) == len(workload["cached_ms"]) == 6, "Timing pair count")
    expanded = aichi_review.extend(rouen_review.extend(shuttle_review.extend(panel)))
    expanded = platform_review.extend(expanded)
    eligible = change_audit.nv.checks(expanded)["all eligible"]
    decision = change_audit.nv.field.decision(change_audit.nv.totals(eligible)["passenger"])
    require(decision == "insufficient evidence" and not any(x.roles[0][0] for x in eligible),
            "Reassess unseen-operator language")
    example = change_demo.build()
    require(example == json.loads(change_demo.EXAMPLES.read_bytes()), "Revision exercise differs")
    rows = change_audit.saved()
    change = change_audit.update.roles(rows)["passenger"]
    require(not any(x["expected"] for x, _ in rows if "body" not in x["flags"]), "Check wording overlap")
    languages = {meta["lang"] for meta in change_audit.nv.panel.catalog().values()}
    require((recovery["all_lines"], recovery["with_ranks"], recovery["clear_kept"]) ==
            (measures["all"]["lines"], first["lines"], first["strict"]["tp"]), "Check conflict snapshots")
    value = editor_value.verify_report(editor_value.build(), editor_value.REPORT.read_text(encoding="utf-8"))
    require((value["total"]["clock"], value["total"]["alerts"]) == (clock["clock"], clock["ids"]),
            "The two business comparisons use different histories")
    answerable = sum(bool(q["expected"]) for q in shift["questions"].values())
    shift_scores = dict(total=len(shift["questions"]), answerable=answerable,
                        pine=shift["totals"]["meaning"]["complete"], word=shift["totals"]["local"]["complete"])
    return dict(**recovery, briefing=editor_briefing.facts(briefing), marks=reviews["stats"], clock=clock,
                shift_scores=shift_scores,
                value=value, watch=watch, numbers=number_search.verified(),
                shortlist=comparison["totals"],
                pairs=costs["pairs"]["lines"], rest=costs["rest"]["lines"],
                pair_clicks=costs["pairs"]["expansions"], rest_clicks=costs["rest"]["expansions"],
                panel_languages=len(languages), observations=len(trace), searches=counts["connected"], reuses=counts["cached"],
                skips=counts["idle"], hits=hits, drafts=len(study["impact"]["cases"]),
                first=first["lines"], full=measures["all"]["lines"], extra=first["strict"]["fp"],
                clear=first["strict"]["tp"], previous_extra=prior["strict"]["fp"],
                **field_loss.facts(),
                languages=len({f["lang"] for f in fields}), rounds=len({f["key"].split("/")[0] for f in fields}),
                passages=len(fields), earlier=sum(f["first"] == f["reference"] for f in fields),
                later=sum(f["now"] == f["reference"] for f in fields), busan=len(study["busan"]["pairs"]),
                stations=study["busan"]["stations"], records=study["busan"]["rows"],
                exercises=sum(len(r["third"]) for r in block(html, "decisionAudit").values()),
                full_time=f"{median(workload['full_ms'])/1000:.2f}", cached_time=f"{median(workload['cached_ms'])/1000:.2f}",
                hourly=f"{workload['counts']['observations']:,}", panel=len(panel), expanded=len(expanded), eligible=len(eligible),
                operators=len({x.operator for x in eligible}), correct=change["current_correct"],
                total=change["current_correct"] + change["current_missed"],
                **board_review.facts(board_review.locked()), **board_review.shift_evidence(), **example["facts"])


def guide(f):
    shift = f["shift_scores"]
    n = f["numbers"]
    b = f["briefing"]
    w = f["watch"]
    v = f["value"]
    lists = f["shortlist"]
    m = f["marks"]
    c = f["clock"]
    return f"""# Detour Loop in one minute

{DESCRIPTION}

[Try the one-minute review]({ENTRY_DEMO}) · [Watch the 90-second demo]({SITE}demo/#watch) · [Verify the numbers]({SITE}verify/) · [Code]({REPO}) · [Recorded Sprite run](verification.md#what-ran-on-the-sprite)

**You’re editing the next station update.** A rider at Maverick needs a step-free exit. The notice for elevator 965 sends them to 966. The notice for 966 sends them back. The two Boston notices are historical. The draft is fictional. If the link opens the overview, choose **Try the one-minute review**.

| Step | What to do | What to look for |
|---|---|---|
| Draft | Choose any lines to pause, then **Compare with Detour Loop**. | A lift number search catches the busway sentence. It misses Lewis Courtyard. |
| Evidence | Compare your choices with the agent’s, then **Mark reviewed at 05:05**. | The original heading in alert 695484 links Lewis Courtyard to 966. A separate Pinecone match needs a human check. |
| Deadline | **Advance one second** from 07:02:23. | At {c['expiry']} the review reopens. Neither alert changed. A repair estimate alone cannot confirm service. |
| Impact | **See the 10:15 update** and choose **Verify counts**. | The first edit appeared at {c['edit']}. Waiting for new wording would have delayed the review by {c['gap']}. |

**What would change for a transit desk?** Editors see the directions to pause and get another prompt when their evidence expires. Across {c['ids']:,} Boston alerts the local replay kept {c['clock']} checks and avoided {c['stale']} obsolete reminders compared with keeping every deadline. [Compare the methods](competition-review.md#see-the-decision-change-in-one-minute). Staff time saved is unmeasured.

## Follow one sentence across the shift

Choose **Pinecone + Sprite · Trace copies** on the Impact screen. Pinecone retrieved lines for the entrance and fare desk. The Sprite remembered which copies cited them across a program restart.

- **Withdraw entrance line**. The poster and helpline reopen. The transfer card and platform reminder stay unchanged. Choose **Restore the wording**. The editor still needs to check both copies.
- **Reset both lines**, then **Withdraw fare line**. None of the four copies cited the fare desk, so no review reopens. Both outcomes replay recorded citations.

**Why do the two screens show different Pinecone scores?** Each exercise uses a different set of questions about fictional drafts. We count an answerable question as covered when the first two results include every required line.

| Exercise | Pinecone | Local word search | Questions with no answer in the draft |
|---|---:|---:|---:|
| [Trace copies · {shift['total']} questions](boston-shift.md) | {shift['pine']} of {shift['answerable']} | {shift['word']} of {shift['answerable']} | {shift['total'] - shift['answerable']} |
| [Compare search · {b['answerable'] + b['no_answer']} questions]({SITE}verify/#search) | {b['pine']} of {b['answerable']} | {b['word']} of {b['answerable']} | {b['no_answer']} |

Search returned suggestions even when the answer was missing. The editor still needs to check the source. Keep these coverage results separate from lift detection precision.

## Explore the evidence at your own pace

**Can we answer a rider’s question?** [Try a missing fact]({SITE}demo/#facts). N59 retrieves a busway elevator but gives no cabin dimensions. Choose **Ask the operator for a missing fact**, then use **Next example** to find a voucher expiry elsewhere in the draft. [Check the local rules and published FAQ comparison](evidence-check.md).

**Can we reuse a sentence after the source changes?** [Follow the entrance line]({SITE}demo/#shift). Compare full text with meaning, withdraw the line and restore it. The poster and helpline still need review. The Sprite remembered the four copies across a program restart. [Inspect all 60 new questions](boston-shift.md) or run `node tools/recount_shift.cjs` to check the comparison.

**Can a local bus rule answer an express fare question?** [Split the voucher question](https://saimanas2106.github.io/detour-loop/demo/#split), withdraw the express rule and restore it. Only the fare needs another look. On [20 new questions about familiar fictional drafts](witness-review.md), Pinecone’s semantic search found both lines for 14 of 15 fully answerable questions, up from 8 using the whole question. It used two searches instead of one and kept two reading slots. It also offered a line for every missing fact. Run `python -B tools/witness_review.py W07 --withdraw marsh07` to try the handoff.

**What did Pinecone and the Sprite each contribute?** [Try a separate, fictional shift]({SITE}citations/). Ask for the last boat. Pinecone’s full-text pair misses the ferry. Meaning and hybrid both find it. Withdraw the departure after a program restart. The two answers that cited it reopen without a new search. [Inspect the five-query run](citations.md).

**Check the evidence yourself.** Run `node tools/recount.cjs` in a clean download. This separate calculation checks 66 public files without importing the app. Add `--build` for the offline viewer. [How to check the records](verification.md#recount-the-results-without-running-the-app).

| What would change your mind? | Check the result in your browser |
|---|---|
| Would a text search be enough? | [Compare a draft with its alert]({SITE}demo/#shortlist). Numbers find {lists['number']['found']} of {f['clear']} clear lines, keywords find {lists['keyword']['found']} and numbers plus local places find all {f['clear']}. [Check the five cases](shortlist.md). |
| Would waiting for a new alert work? | [Read both exit instructions]({SITE}verify/#boston), then [inspect a cancelled reminder]({SITE}verify/#reminders). |
| Did search change the decision? | [Exclude ambiguous lines]({SITE}verify/#drafts). Then [compare Glen with Forge]({SITE}verify/#search) at two, three and nine lines. |
| How far do these results travel? | [Inspect one of {f['passages']} revisited passages]({SITE}verify/#languages). [Recalculate the engine medians]({SITE}verify/#speed) separately from staff time. |

**Would a simpler tool work?** [Try the hardest questions](judge-questions.md). The [local reader comparison](number-search.md) changes direction when repeated Boston revisions are grouped. The reader and equipment-word rule matched both roles on {n['reader']} and {n['rule']} of {n['versions']} versions respectively. They matched every version for {n['reader_all']} and {n['rule_all']} of {n['alerts']} alerts. This separate experiment uses familiar material.

## Inspect the four recorded Sprite checkpoints

[Open Boston]({SITE}demo/#boston). The one-second transition above is a [separate local check](between-checks.md) between the second and third observations. The editor decides what goes out.

| Select in Boston | What the editor sees | What the Sprite did |
|---|---|---|
| **05:02** | One notice sends riders from elevator 965 to 966. Verify that fallback. | Searched Pinecone. |
| **05:05** | The second sends them back. Choose **Review the 2 flagged lines** and **Mark reviewed**. Both holds remain. | Searched again and held two lines. |
| **08:00** | Select **Advance to 08:00**. No alert has changed, yet both estimates have expired. The earlier mark stays with 05:05. | Skipped the search and kept both lines under review. |
| **10:15** | Both revised notices mention a shuttle at Wood Island. Verify that option before rewriting either line. | Reused the ranking and kept the two decisions with the editor. |

Open [Evidence]({SITE}demo/#evidence) and choose **Add Pinecone ranks**. A local rule using the recorded ranking surfaces the courtyard reference. The two holds still come from the notices. In [Impact]({SITE}demo/#impact), the first reading list fell from {f['full']} to {f['first']} lines across {f['drafts']} fictional drafts. It retained every originally labeled line. A simple rule tied. Stricter labels leave {f['clear']} clear lines and {f['extra']} extra lines.

**Let the judge make the next decision.** [Would you reuse lift 858?]({SITE}demo/#heading) Choose an action, reveal the original heading, then select **Body only**. Watch what disappears while the number stays the same. This local experiment uses paraphrases of one historical alert and an example draft.

**Optional stress tests.** In [Busan]({SITE}demo/#busan), select **Both lifts**. The failures are simulated against real plans with {f['busan']} reciprocal pairs across {f['stations']} station names in {f['records']} records. In [Try an edit]({SITE}demo/#edit), rewrite a direction as a warning. One direction still needs review.

Practice marks are local to the page. Return to 05:05 to check the original mark. Reload to clear it. The [local desk test](review-marks.md) separately checks what the actual database remembers.

**What happened between checkpoints?** [Try the local watch](between-checks.md). The first shuttle update arrived {w['delay']} seconds before the second. Across the same {w['stations']} selected histories, {w['quiet']:,} of {w['checks']:,} simulated checks had unchanged evidence. The watch retained the mark each time and rejected {w['rejected']} stale saves. This exercise runs without search. It is separate from the {f['observations']} recorded Sprite observations.

**Why check at 08:00?** The [Maverick timeline](review-clock.md) shows a **{c['gap']}** gap from expiry at {c['expiry']} to the first update at {c['edit']}. At 08:00 the old estimate can no longer support the draft. The editor still needs confirmation.

At 10:15, select **Compare {c['ids']:,} Boston alerts**. [Change the year]({SITE}demo/#timing) and compare the same source updates under three reminder policies. The 08:00 checkpoint belongs to the demo. The archive establishes when the estimates expired and the first revision appeared.

## What was measured?

| Question | Evidence | Interpretation |
|---|---|---|
| Did the connector run? | [Trace](../data/sprite-trace.json) · {f['observations']} observations, {f['searches']} searches, {f['reuses']} reuses, {f['skips']} skips. The private rerun matched {f['hits']} ranks and scores. | The public demo replays these results locally. |
| No deadline and no loop? | [Check Back Bay](editor-value.md). In a local replay of {v['recent']['alerts']} alerts without end times, {v['pairs']} links involved {v['older']} earlier notices. Of these links, {v['single']} went one way. | A lift-number index found exactly the same pairs. A withdrawn alert cannot confirm a working lift. |
| Why revisit an unchanged notice? | [Review marks](review-marks.md) · Publication changes accounted for {m['published']} of {m['changes']} transitions. Expiring estimates accounted for the other {m['clocks']}. The desk rejected {m['rejected']} attempts to save older marks against later versions. | Selected historical incidents. The persistence test used an isolated local database with recorded ranks. |
| Would a reminder work? | [Boston replay](review-clock.md#why-cancel-reminders) · Across {c['ids']:,} alerts the queue kept all {c['clock']} checks triggered by time alone. Keeping every announced deadline would add {c['stale']} obsolete reminders. | A calendar with equivalent cancellation rules could match this. The test measures prompts in a local replay. |
| What does Pinecone add in two lines? | [Compare the same questions](editor-briefing.md) · All facts were visible for {b['pine']} of {b['answerable']} with Pinecone and {b['word']} with local BM25. Only Pinecone covered {b['only_pine']}, only BM25 covered {b['only_word']}. | Fictional drafts. Neither pair covered {b['neither']}. Another {b['no_answer']} had no answer in the draft. |
| What if two readings conflict? | [Try lift 901]({SITE}briefing/) · The same alert produced an alternative and a closure for the same ID. The local comparison flagged {b['flagged']} of {b['events']} source events across {b['views']} language views. | Designed after seeing these errors. It misses shared mistakes. The operator’s wording and the model’s readings are separate. |
| What if search fails? | [Offline recovery test](search-recovery.md) · {f['holds']} holds and {f['rechecks']} rechecks survived. All {f['retries']} retries restored the results. The desk rejected {f['rejects']} stale review attempts. | At the five conflicts the shortlist fell from {f['with_ranks']} to {f['without_ranks']}. Two ambiguous descriptions still needed manual review. |
| Why preserve the alert heading? | [Reveal the missing heading](field-loss.md) · In {f['copy_revisions']} historical revisions, body-only copies preserved all {f['retained_links']} passenger links but lost {f['lost_warnings']} of {f['full_warnings']} specific draft warnings. | Controlled copying experiment at one familiar operator. The original source and the draft both matter. |
| Does the demo cover other languages? | [Language replay]({SITE}demo/#languages) · {f['passages']} passages in {f['languages']} languages over {f['rounds']} rounds. Agreement on three labels went from {f['earlier']} to {f['later']}. | Retrospective comparison with AI-assisted labels. |
| Did processing get faster? | [Six pairs]({SITE}demo/#performance) · median {f['full_time']} to {f['cached_time']} seconds on one laptop. All {f['hourly']} hourly checks matched. | Engine runtime only. Staff time saved is unmeasured. |
| Should an editor open more lines in pairs? | [Simulation](staged-review.md) · On {f['exercises']} fictional questions, opening pairs exposed {f['pairs']} lines in {f['pair_clicks']} expansions. Opening the rest at the first gap exposed {f['rest']} lines in {f['rest_clicks']} expansions. | Both assume perfect gap recognition. Fewer lines required more actions. |
| Which previous directions disappeared? | [Revision check](revision-check.md) · {f['identified']} of {f['removed']} removed recommendations identified across comparable pairs. {f['resets']} identity changes reviewed separately. | [Try the separate exercise]({SITE}changes/). Historical IDs prompt review and never establish current status. |
| Did the lift change or did its row move? | [Buenos Aires](board-review.md) · {f['board_moved']} of {f['board_size']} lifts moved rows. Comparing by position suggested {f['board_rows']} status changes. Matching printed IDs within stations found {f['board_changed']}. | Two historical reports. The local comparison keeps {f['board_stopped']} continuing stops visible. No reopening is inferred. |
| Is an empty change list a clear desk? | [Next shift](shift-review.md) · In the next pair, {f['shift_rows']} apparent changes by row became {f['shift_changed']} by ID. Editors still had {f['shift_flagged']} flagged references in {f['shift_notes']} station notes and {f['shift_routes']} further route checks. | A third download from the same operator. These are counts for example drafts. Every reference stays under review. |
| Can it transfer? | [Transfer check](numbered-validation.md) · Original {f['panel']} passages in {f['panel_languages']} languages plus two Charlotte alerts, four Rouen alerts, an Aichi schedule and a Naoetsu restriction. Of {f['expanded']} passages, {f['eligible']} qualified at {f['operators']} unfamiliar operators. None named a replacement lift. | 95% precision at unchanged recall on unseen agencies is unproven. Both readers missed three Rouen closure codes and the Naoetsu staff instruction. |

The [Boston revision sample](revision-check-plan.md) contains {f['versions']} versions of {f['alerts']} alerts. Both releases found {f['correct']} of {f['total']} passenger links. All positive descriptions overlapped prior material. Keep this sample separate from the language replay and the operator panel.

[Try an editorial decision]({SITE}demo/#decision) · [Explore {f['exercises']} practice questions](second-look.md) · [Simulate editor capacity]({SITE}window/) · [Verify the claims](../tools/entry_check.py)

These historical cases support editorial review. No live routing, equipment guarantee or automated publication.
"""


def verify_copy(f, readme, operator_doc, volunteer):
    v = f["value"]
    b = f["briefing"]
    m = f["marks"]
    c = f["clock"]
    phrases = [f"{f['full']} → {f['first']} sentences", f"All {f['first']} relevant lines retained, matching a simple rule",
               f"{f['full_warnings']} specific warnings with the heading, {f['body_warnings']} without it",
               f"{f['copy_revisions']} historical Boston revisions", f"All {f['retained_links']} passenger links survived",
               f"{f['busan']} reciprocal pairs", f"{f['stations']} station names in {f['records']} Busan records",
               f"{f['passages']} passages in {f['languages']} languages", f"across {f['rounds']} rounds",
               f"from {f['earlier']} to {f['later']} on replay", f"{f['full_time']} → {f['cached_time']} seconds",
               f"all {f['hourly']} hourly checks", f"{f['observations']} observations",
               f"searched {f['searches']} times", f"all {f['hits']} candidate ranks and scores",
               f"{f['exercises']} fictional questions", "Staff savings remain unmeasured",
               f"{f['board_rows']} apparent status changes by row", f"{f['board_changed']} after matching",
               f"{f['board_stopped']} continuing stops", "docs/board-review.md",
               f"{f['shift_flagged']} flagged references in {f['shift_notes']} station notes",
               f"{f['shift_routes']} further route checks", "docs/shift-review.md",
               f"{f['holds']} holds and {f['rechecks']} rechecks", f"{f['retries']} retries",
               "docs/search-recovery.md", "docs/review-marks.md", f"{m['clocks']} of {m['changes']} changes",
               f"{m['rejected']} older marks", f"{m['persisted']} matching marks",
               "docs/between-checks.md", "tools/watch_rehearsal.py --practice",
               f"The second caught up {f['watch']['delay']} seconds later",
               "docs/editor-value.md", "docs/competition-review.md", "A lift-number index found exactly the same pairs.",
               f"{v['recent']['alerts']} alerts without end times, {v['pairs']} links involved {v['older']} earlier notices",
               "docs/review-clock.md", SITE + "demo/#timing", f"{c['clock']} time-triggered checks", f"{c['stale']} obsolete reminders",
               f"{c['ids']:,} Boston alerts", f"expired at {c['expiry']}", f"first edit came at {c['edit']}",
               f"{b['pine']} vs {b['word']} of {b['answerable']}", f"{b['views']} language views",
               f"{b['flagged']} of {b['events']} alerts", "docs/editor-briefing.md", SITE + "briefing/",
               "Unseen operators unverified", "Pinecone Sprites connector", "simulated failures",
               "node tools/recount.cjs", "66 source files", "web/recount.js",
               SITE + "demo/#watch", SITE + "demo/#brook", SITE + "demo/#copies", "28.8% fewer reminders",
               SITE + "demo/#minute", SITE + "demo/#shortlist", "docs/shortlist.md",
               SITE + "demo/#shift", "docs/boston-shift.md", "38 of 40", "23 of 40",
               SITE + "demo/#facts", "docs/evidence-check.md",
               "docs/number-search.md", "docs/judge-questions.md",
               f"numbers find {f['shortlist']['number']['found']} of {f['clear']} clear references",
               f"keywords find {f['shortlist']['keyword']['found']}",
               f"local place names find all {f['clear']}",
               *(SITE + "verify/#" + key for key in ("boston", "reminders", "drafts", "search", "languages", "speed")),
               SITE + "demo/", SITE + "demo/#heading", "08:00", "10:15", SITE + "changes/", "docs/entry-evidence.md"]
    for phrase in phrases:
        require(phrase in readme, "Reconcile README with evidence for " + phrase)
    require(f"{f['panel']} records cover {f['panel_languages']} languages" in operator_doc and
            f"{f['panel']} source passages" in volunteer, "Check operator form guidance")
    require(not re.search(r"\b(?:guarantees? live|confirmed staff savings|validated 95% on unseen)\b",
                          readme, re.I), "Unsupported claim")


def check_review(f, review):
    judge_rehearsal.verify(judge_rehearsal.SOURCE.read_text(encoding="utf-8"), f)
    n = f["numbers"]
    for phrase in (f"{n['reader']} vs {n['rule']} of {n['versions']} versions",
                   f"{n['reader_all']} vs {n['rule_all']} of {n['alerts']} alerts",
                   "judge-questions.md", "number-search.md"):
        require(phrase in review, "Reconcile the simple rule comparison and judge answers")
    c = f["clock"]
    for phrase in (SITE + "demo/#minute", f"{c['ids']:,} Boston alerts", f"{c['clock']} deadline checks",
                   c["expiry"], "Advance one second", "Staff time saved is unmeasured"):
        require(phrase in review, "Reconcile the walkthrough and presentation for " + phrase)
    w = f["watch"]
    require(f"{w['quiet']:,} unchanged checks and rejected {w['rejected']} stale saves" in review and
            f"The second alert follows {w['delay']} seconds later" in review and "between-checks.md" in review,
            "Recheck the local watch example")
    v = f["value"]
    for phrase in (f"{v['recent']['alerts']} recent alerts with no end times, {v['pairs']} links involved {v['older']} earlier notices",
                   f"{v['days']} of {v['span']} UTC days",
                   f"{v['total']['reads']:,} requests for a full read across {v['total']['versions']:,} versions",
                   f"unchanged withdrawals would yield {v['total']['baseline']:,}",
                   "A lift-number index found exactly the same pairs.", FORM, RULES, "@flydotio",
                   "January 1, 2027 at 11:59 pm Pacific", "January 2 at 08:59 in Sweden"):
        require(phrase in review, "Check the comparison or entry information for " + phrase)
    for phrase in (f"{c['clock']} checks", f"{c['stale']} obsolete reminders", f"{c['quiet60']} of those checks"):
        require(phrase in review, "Reconcile the timing comparison with the judge notes")
    phrase = (f"Under stricter labels both lists found all {f['clear']} clear lines. "
              f"The earlier list included {f['previous_extra']} extra line and the revised list included "
              f"{f['extra']}, an increase of {f['extra'] - f['previous_extra']}. A simple local rule tied the revised list.")
    require(phrase in review, "Reconcile strict totals and their difference in the judge notes")


def check_draft(text):
    """Validate the actual fields to be copied, independent of rehearsal notes."""
    for phrase in (FORM, RULES, "11:59", "08:59", "approval", "unmeasured"):
        require(phrase in text, "Check the private entry draft for " + phrase)
    require(not re.search(r"(?:demo.{0,6}(?:pending|not live)|entry submitted|95% precision proven)", text, re.I),
            "Check entry status and wording")
    sections = re.split(r"^## (.+)$", text, flags=re.M)
    keys = sections[1::2]
    require(len(set(keys)) == len(keys), "Duplicate section in private entry draft")
    parts = dict(zip(keys, map(str.strip, sections[2::2]), strict=True))
    details = parts.get("Entry details", "")

    def field(name):
        hits = re.findall(r"^- \*\*" + re.escape(name) + r"\*\* · (.+)$", details, re.M)
        require(len(hits) == 1, "Missing or duplicate " + name)
        return hits[0]

    def url(name, expected):
        link = re.fullmatch(r"\[[^\]]+\]\((https://[^\s)]+)\)", field(name))
        require(link and link[1] == expected, "Wrong destination for " + name)
        return expected

    require(field("Agent") == "Detour Loop" and field("Connector") == "Pinecone via Sprites",
            "Check agent and connector names")
    require(field("Public announcement URL").startswith("Pending separate approval"),
            "Recheck the public announcement separately before filing")
    description = parts.get("Description for the form", "")
    require(description == DESCRIPTION and len(re.findall(r"[.!?](?=\s|$)", description)) in (1, 2),
            "Reconcile the one or two sentence description")
    posts = re.findall(r"^> (.+)$", parts.get("Proposed announcement", ""), re.M)
    demo = url("Demo", ENTRY_DEMO)
    require(len(posts) == 1 and len(posts[0]) <= 280 and
            re.findall(r"https?://\S+", posts[0]) == [demo] and
            re.findall(r"(?<!\S)@\w+", posts[0]) == ["@flydotio"] and "Detour Loop" in posts[0],
            "Check tag and demo URL in the short post itself")
    note = parts.get("Optional judge note", "")
    # The guide has all five actions. The form points to the decision and the independent recount.
    milestones = ("advance one second", "over three hours before the first edit", "verify counts",
                  "12,348 alerts", "compared with keeping every deadline",
                  "kept all 885 due checks", "avoided 358 obsolete reminders")
    words = note.casefold()
    require("historical" in words and "fictional draft" in words and "replay" in words
            and all(words.count(k) == 1 for k in milestones)
            and [words.index(k) for k in milestones] == sorted(words.index(k) for k in milestones)
            and re.findall(r"[\d,]*\d+", note) == ["12,348", "885", "358"]
            and not re.search(r"%|(?:minutes|hours|time) saved|saved (?:time|hours)|https?://|@|[\r\n]", note, re.I),
            "Check the judge note against the one-minute walkthrough")
    return {"Agent": field("Agent"), "Description": description, "Connector": field("Connector"),
            "Code": url("Code", REPO), "Demo": demo, "Judge note": note, "Announcement": posts[0]}


def online():
    # Fixed public read-only URLs. No sign-in, submission or account access.
    for path, digest in DEPLOYED.items():
        with urlopen(SITE + path, timeout=25) as response:
            require(response.status == 200 and response.url == SITE + path and
                    hashlib.sha256(response.read()).hexdigest() == digest, "Check public release " + path)
    with urlopen(REPO, timeout=25) as response:
        require(response.status == 200 and response.url.rstrip("/") == REPO and b"Detour Loop" in response.read(),
                "Check public repository")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", action="store_true", help="also fetch the pinned public pages, without sign-in")
    parser.add_argument("--draft", action="store_true", help="also check the optional local entry draft")
    args = parser.parse_args()
    assets = ROOT / "artifacts"
    demo_path = assets / "Detour-Loop-showcase.html"
    if demo_path.exists():
        demo = demo_path.read_bytes()
    else:
        # A fresh source download has no local exports. Rebuild without writing any files.
        from tools import showcase
        demo = showcase.build().encode("utf-8")
    require(hashlib.sha256(demo).hexdigest() == DEMO_BUILD, "Demo differs from the verified build")
    if "changes/" in DEPLOYED:
        require(hashlib.sha256(change_demo.page(change_demo.build())).hexdigest() == DEPLOYED["changes/"],
                "Revision exercise differs from verified release")
    require(change_audit.nv.reader_digest() == change_audit.nv.READER, "Reader changed")
    check_sprite_files()
    print("Six files match the private run revision", SPRITE_REVISION[:7], "| no live connector call")
    require(hashlib.sha256(timed_review.page(timed_review.locked()).encode()).hexdigest() == DEPLOYED["review/"],
            "Study introduction differs from the verified release")
    facts = evidence(demo.decode(), json.loads((ROOT / "data/sprite-trace.json").read_bytes()), change_audit.nv.entries())
    check_review(facts, (ROOT / "docs" / "competition-review.md").read_text(encoding="utf-8"))
    require(GUIDE.read_text(encoding="utf-8") == guide(facts), "Regenerate and inspect the evidence sheet")
    print(f"Recorded Sprite | {facts['observations']} observations | {facts['searches']} searches | {facts['hits']} ranks")
    v = facts["value"]
    print(f"Back Bay | {v['pairs']} possible links to {v['older']} earlier notices | literal index tied")
    w = facts["watch"]
    print(f"Local watch | {w['checks']} checks | {w['quiet']} quiet | {w['windows']} reviews | {w['rejected']} stale saves rejected")
    b = facts["briefing"]
    m = facts["marks"]
    print(f"Review marks | {m['persisted']} persisted | {m['rejected']} older saves rejected | "
          f"{m['clocks']} of {m['changes']} transitions from expiry alone")
    c = facts["clock"]
    print(f"Local Boston replay | {c['tasks']} tasks | {c['clock']} time checks | {c['stale']} obsolete reminders avoided")
    print(f"Same two slots | Pinecone {b['pine']}/{b['answerable']} | BM25 {b['word']}/{b['answerable']} | "
          f"{b['no_answer']} unsupported | {b['flagged']} of {b['events']} multilingual alerts flagged")
    print(f"Offline faults | {facts['holds']} holds | {facts['rechecks']} rechecks | "
          f"{facts['retries']} recoveries | {facts['rejects']} stale reviews rejected")
    print(f"Copy experiment | {facts['copy_revisions']} historical revisions | {facts['full_warnings']} warnings with heading | "
          f"{facts['body_warnings']} without | {facts['retained_links']} passenger links retained")
    print(f"Structured reports | {facts['board_rows']} differences by row | {facts['board_changed']} by identity | {facts['board_stopped']} continuing stops")
    print(f"Next shift | {facts['shift_changed']} changes | {facts['shift_flagged']} flagged references | {facts['shift_notes']} station notes | {facts['shift_routes']} route checks")
    print(f"Simulation | {facts['exercises']} questions | {facts['pairs']} vs {facts['rest']} lines | "
          f"{facts['pair_clicks']} vs {facts['rest_clicks']} expansions")
    print(f"Frozen reader | {facts['eligible']} eligible passages | {facts['operators']} new operators | "
          "no numbered alternatives for the 95% test")
    verify_copy(facts, *((ROOT / p).read_text(encoding="utf-8") for p in
                         ("README.md", "docs/operator-panel.md", "docs/volunteer.md")))
    for file in ("docs/competition-review.md", "docs/verification.md", "docs/revision-check.md", "RESEARCH.md"):
        require(SITE + "changes/" in (ROOT / file).read_text(encoding="utf-8"), "Missing revision link in " + file)
    if args.draft:
        from tools import submission_packet
        submission_packet.check_exports((assets / "Submission-judge.md").read_text(encoding="utf-8"))
        print("Private fields, preview and rehearsal verified. Public post URL pending. No post or form sent.")
    from tools import citation_page, evidence_audit
    checks = evidence_audit.shift()
    _, labels = evidence_audit.shift_audit.locked()
    results = evidence_audit.measure(checks, labels)
    require(results["flagged"] == 18 and not results["false_alarm"] and results["extra"] == 3
            and results["recovered"] == ["N01", "N04"], "Check changed evidence suggestions")
    receipt = evidence_audit.faq_receipt()
    primary = [r for r in receipt["rows"] if r["panel"] == "primary"]
    require(len(primary) == 30 and sum(bool(r["needs"]) for r in primary) == 6
            and sum(bool(r["adjacent"]) and not r["original"] for r in primary) == 1,
            "Recheck the primary FAQ comparison")
    print("Local detail check | 18 of 20 flagged in development | 6 of 30 recognized in the external FAQ check")
    require(hashlib.sha256(citation_page.page(citation_page.build())).hexdigest() == DEPLOYED["citations/"],
            "Check the separate five-query Pinecone replay and Sprite run")
    print("Citations | five recorded searches, two processes, two dependent answers reopened")
    print("New questions | 60 saved rankings | 38 of 40 complete on meaning vs 23 local | six withdrawals")
    if args.site:
        online()
        print("Signed-out public repository and", len(DEPLOYED), "pages verified.")
    print("Core evidence matches. This check cannot certify entry, public post, or recipient eligibility.")


if __name__ == "__main__":
    main()
