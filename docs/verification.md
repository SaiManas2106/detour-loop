# What the project demonstrates

A transit bulletin editor needs to decide whether to reuse two conflicting instructions, keep an unrelated sentence and check the draft again when either notice changes. Detour Loop performs those checks. This is a working historical review tool. Operational adoption, time saved, accessibility outcomes and demand remain unmeasured.

**[Open the guided review](https://saimanas2106.github.io/detour-loop/demo/).** From the repository root, run `python -B tools/showcase.py` and open `artifacts/Detour-Loop-showcase.html`. Run `python -B tools/showcase.py --check` to compare the exported bytes with a fresh build. The [browser checks](../tools/check_showcase.cjs) cover Boston, Busan, an editable warning, four search exceptions and access to the full desk. Chrome passed at 1,366, 1,000, 820, 390 and 320 pixels without HTTP requests. The keyboard-only test follows the actual tab order in forced colors. Each diagram has a text description of the affected lifts. After publication the demo passed again in signed-out Chrome at desktop and mobile widths, with no network after the initial page load. Screen reader usability with people remains unverified. The page uses recorded Sprite results and runs the edit locally.

**December 30 · Private release verification.** The [tested revision](https://github.com/SaiManas2106/detour-loop/commit/29a96432545b4c38a91fccf317911e17039ce06d) ran in a temporary directory on the existing private Sprite. A fresh SQLite database kept these checks separate from the saved watchlist. The Pinecone connector returned the expected example at each of five stations. A request to list indexes was refused with HTTP 403. No index write or public service was needed. The Sprite returned to suspended status with authentication still required.

The [verification script](../tools/confirm_sprite.py) compared **20 historical observations** with the recorded decisions under the current review rule. It checked the two extra review prompts without rewriting the original trace. The watchlist made 11 fresh searches, reused three rankings and skipped six searches. All **62 candidate positions, ranks and scores** matched. This establishes repeatability for these inputs. It cannot establish uptime, reader accuracy on new agencies or time saved by people.

| Export rebuilt on laptop and Sprite | SHA-256 |
|---|---|
| [Public guided review](https://saimanas2106.github.io/detour-loop/demo/) | `75a112e8c4e2a3b051144917e7637ec49ff3a6ac5b40e14a9856a0cd25ace10b` |
| Underlying offline desk | `29ff2735a4e3ef713d7d00c64e46d408f330949a1b4b94a2f80cafa262b99d7d` |

A clean source archive rebuilt the same public HTML. A deliberately modified copy failed the freshness check. The signed-out [Pages deployment](https://github.com/SaiManas2106/detour-loop/commit/eb9190d14062d6077cfb71a550171db013ba990c) served those exact bytes. The browser never contacts the private Sprite. Run `python -B tools/confirm_sprite.py` for offline reconstruction. A connected rerun requires an authorized private environment and the explicit `--live` flag.

**December 30 local release check.** All 174 checks passed with no skips, including 729 Python tests. The [date checks](phases-results.md) caught all 120 generated swaps. The first field comparison showed no gain and the next added seven useful holds, all at facilities. [Earlier comparisons](ranges-results.md) include 26 new publishers and 14 later direct publishers. The follow-up retained all seven Norwegian referrals and missed four Japanese conditions. The browser check exercised 74 case changes with no errors and the portable replay made no HTTP requests. Other tests cover [21 further publishers](banks-results.md) and [22 later publishers](sections-results.md). The first exposed two missed Japanese closure lists. The second showed a stronger hold on one Norwegian boarding restriction, with a missed Japanese range. Both new rail notices were controls. The local browser checks include a wrapped Japanese list, zero-padded IDs, alternating service, a prohibited substitute, an inaccessible gallery and wheelchair width. The multilingual evaluations and generated cases were local. The connected comparison above covers only the five-station watchlist.

**Local follow-up on December 29 and 30.** The [draft exercise](draft-shift.md) uses the local comparison code in five fictional edits. Chrome checked the changes, recovery, keyboard focus and layout in the desk and portable replay. The [private review form](field-panel.md) was exercised offline in both positions, including rejection of altered material, skips and exports. All 268 eligible versions were loaded across 13 languages. A simulated review exported 16 closure IDs in one answer. These checks do not represent participants. The [sixteen comparisons](../tools/transfer_summary.py) preserve their own first readings. The Sprite run predates these additions.

The local desk shows the passenger wording and action linked across sentences. The [review policy comparison](draft-shift.md#compare-real-passenger-guidance) uses the [Scandinavian first readings](nordic-results.md). We checked all five policies in Chrome on desktop and phone, including the offline version. Screens at 320, 390 and 1,366 pixels showed no horizontal overflow in the dialog. Optional prompts leave hold decisions alone.

The [Norwegian comparison](priority-results.md) lets reviewers exclude the two airlines. Chrome checked both publisher mixes on desktop and phone with the local and portable versions. The local notice editor displayed button, securement and route instructions with their original wording. The [route follow-up](travel-results.md) records the gains in venues and the lack of a gain in passenger transport. The [outage controls](detour-controls.md) include a missed airport warning. Offline form checks covered 268 source versions and both presentation orders for the separate 12-passage assignment. The six public pilot notices retained their original input and prediction fingerprints. The public code verifies no volunteer identities.

The [Busan test](busan.md) replayed the pinned official CSV, independently enumerated directional matches and checked each of 84 pairs under one or two simulated outages. Chrome exercised 504 combinations on the narrow offline layout, checked both line-label warnings and tested the desktop and phone examples. The [free-text comparison](conditions-results.md) kept all 16 first readings. These additions were verified locally. The previous Sprite trace does not cover them.

The [instruction comparison](instruction-results.md) preserves the readings on all 22 new passages. The first run of the revised reader matched the previous desk on every one. Replaying the later checks changed only a garage sign and a swipe requirement. The [54 wording variations](../tools/scope_stress.py) exercise literal IDs, waivers and nearby access rules on synthetic examples. The [evidence exercise](evidence-trial.md) passed private export and scripted browser tests for both forms, including pauses when hidden, an unsupported answer and the ability to discard all selections. No human performance result is implied.

Choose **Quick tour → Find the missing step** to compare [six ways to review a station draft](review-depth.md). Chrome checked 510 combinations of question and list at 320 pixels. It also checked the desktop and phone layouts, the omitted lift, the unanswered fare question, the matched comparison, keyboard navigation and the return to each launch button. The offline replay used no HTTP requests. Separate local checks held a lift mentioned in maintenance wording, kept delivery instructions apart from passenger ones and removed the warning after a new edit. The [18 original readings](paragraphs.md) predate those checks.

Choose **Quick tour → Check two starting points** to try [three edits and a restoration](arrival.md). Chrome checked both the desktop and phone experiences on the local server and offline with HTTP disabled. It verified the 320-pixel layout, keyboard focus, both origin rows, all edit outcomes and the hand check for unstructured wording. The [16 first readings](arrival-followup.md) are separate from the 25 development passages. A new review prompt highlights entry phrases and never creates an inferred assignment.

The [audience comparison](handoff.md) preserves the previous reader, the first predictions and sensitivity to individual publishers. The test removes identical classifier inputs from training in addition to withholding whole instruction families. The standalone report checks the actual occurrence behind each passenger suggestion against staff and cargo restrictions. All 25 first readings replayed from private captures.

The [previous local reader comparison](clause-transfer.md) separates earlier passages, table permutations and new publishers. Every saved fresh prediction was reproduced after fixing four earlier regression failures. The model alone struggled when tested on unfamiliar instruction families without matching classifier inputs in training. Local tests include the learned reader and the fixed cue comparison. The portable replay contains recorded cases.

## Compare the work

The [historical copy check](carryover.md) runs separately as an offline file. Chrome verified every station, paragraph and draft format at two viewport sizes, plus four scripted exercise forms. It checked the timer exclusion for hidden pages, answer changes before confirmation and clearing results. The [location and letter checks](passages.md) retain the first predictions, tested changes, remaining misses and separate operator screen. These checks used no paid services.

Choose **Why timing matters** on the opening screen. The [historical timing replay](recheck.md) compares publication, scheduled starts and regular checks. Chrome verified the counts on desktop and mobile, including a delayed response that loses to regular checks. The next review time and the Danish board checks run locally. The earlier recorded Sprite run covers the original five watches.

Choose **Quick tour → Catch a lift swap** for the [full draft comparison](prose.md). Chrome checked all four draft choices on the laptop and in the offline phone layout. It verified that returning to an edited draft keeps the text and removes the sample measurement. The portable replay made no HTTP requests. This comparison runs locally and is separate from the earlier Sprite verification.

From the same tour, choose **Try a harder swap with matching lift IDs**. Compare the swapped directions with **Whole paragraphs moved**. Then choose **Test notices → Inspect one notice with the local AI → A stairlift with staff assistance** and change the load limit. Chrome checked the two examples in both layouts. The [first results and retests](instructions.md) separate simulated edits on known notices from the new operators’ original wording.

Check **Impact → See the 08:00 check** for the [time audit](revision-audit.md). Click Next to read the revised text and rewind to check the later information disappears. The [change study](updated-text.md) includes all nine changed lift lists under **What if we kept the old directions?**. These two additions run offline and do not require new connector queries.

Select **Impact**. Compare the revised shortlist with **Original top two**. Switch between Maverick and Assembly and toggle the stricter definition of relevance. [Results and controls](impact.md) separate fictional lines, real archived alerts and the runtime comparison. Select **Test notices → Inspect one notice with the local AI**. The portable copy contains 29 saved examples. The loopback desk also checks new text in memory with the Python reader. No edited text is sent to Pinecone.

Try **Which lifts are for freight?** and **Which lobby?**. Chrome checked the two delivery IDs, the passenger ID, lost card condition, moved platform, dropped access rule and retained holds in both layouts. It also checked the manual review message and the local rendering of unmarked full-width and ASCII digits alongside an emoji and literal HTML. [The two later evaluations](layout.md) distinguish archived replays from the scores on first reading.

Choose **Passenger, staff or freight?** and **Shared lift numbers in Chinese**. Chrome checked the staff and freight highlights, a dropped escort condition, the closed lift and both alternative digits on the laptop and mobile layouts. The [passenger evidence guide](passengers.md) separates the three rounds of newly collected text from the later retests. The private archive reproduced the registered readings. The hospital contractor instruction moved intact into freight evidence, with the other 579 earlier readings unchanged in that check.

Choose **Same lifts, different passengers** and **Where is the alternative lift?** Chrome verified the [group assignments and locations](access.md) in both layouts, including the circled numbers, a copied closed unit, the omitted access condition and exact platform highlighting. The local input check also treated markup in an audience heading as text. The 15 new passages and 860 archived inputs were replayed locally. Neither raw source files nor volunteer replies are included in the offline demo.

Choose **Same lift, missing condition**. Switch from an omitted restriction to a changed one, keep the original wording, then select the closed lift. Chrome verified each result on the desktop desk and portable mobile replay. [See the measured results and cases that still need manual review](qualifiers.md).

Choose **Alternating closure dates**. Trace 07 across both periods, then choose 19. The local desktop and portable mobile checks confirmed the two role changes, source highlights and review warning. The local check also preserved short calendar years and held an ID for date verification. [See the real notices, the separate follow-up and the limits of these results](windows.md).

Choose **Two lifts closed together**. Switch between the two unsupported lift IDs and the location-only draft. Compare the [scripted warning counts](regions.md), including the held-out controls and the missed zero-padded ID. The mobile offline replay and desktop local desk showed the same warning counts. Run these checks from the project directory.

```text
python -B tools/qualifier_check.py
python -B tools/qualifier_check.py --fresh
python -B tools/omission_check.py
python -B tools/window_check.py
python -B tools/window_check.py --current
python -B tools/window_check.py --confirmation
python -B tools/regional_check.py
python -B tools/regional_check.py --current
python -B tools/regional_check.py --holdout
python -B tools/list_challenge.py
```

The first Sprite run is preserved. Its recorded ranks also power a new, separately labeled local shortlist. Exports retain the historical actions in `drafts` and later leads in `additional_review`. On the private desk a new lead changes the version so that a previous acknowledgment cannot silently cover it. The private run below checked those additional reviews against fresh connector results. The [direction and passenger tests](purpose-results.md) ran separately on the laptop.

## See the decision change

1. Run `python tools/replay.py` from the repository root. Open `artifacts/Detour-Loop.html` in a browser. Everything needed for this read-only replay is embedded. The export includes a recorded flag. Use the editable local desk for new text or saved acknowledgments.
2. Start at Maverick, 6 February 2026, 05:05 Boston time. Open notices 695483 and 695484. Check the highlighted IDs. Both recommend the other unavailable lift. Two synthetic sentences merit a hold. In the portable replay a later rule also surfaces the third-ranked courtyard description for review. Select **Show 3 unmatched lines** to see why the line about the Blue Line is separate.
3. Go back to 05:02:02. Only one notice is visible. Expand the courtyard suggestion to see what the connector ranked second. Compare it with the list at 05:05. The ranking changed with the source headings.
4. Advance to 08:00. The estimates have elapsed. Both sentences require rechecking. A blank window is no evidence of restoration. At 10:15 the two revised sources agree on Wood Island shuttle wording. Compare the quote with the originals. Rewind to confirm no future wording appears.
5. At Wonderland the notices mention a third lift, 702. Its availability stays unverified. In Chinatown the flagged instruction concerns the exit via Downtown Crossing. A station-wide block would hide that distinction.
6. Under **Evidence & tests**, expand **How common are these conflicts?** and open the South Station example. It comes from an additional [archive watch](watch.md), independent of the five Sprite scenarios. Both notices lack an explicit end. The tool flags the wording and withholds a bounded finding.

7. Select **Explore the correction** to see the bell example from the [final blind study](language.md). Both mistaken links are now filtered. The editor can recreate both flags and export the comparison. Two extra outages in this illustration are synthetic.

The [real-notice studies](agency-evaluation.md) check recommendations separately from timed conflicts. Compare [the 12-notice failure](network-study.md) and [the follow-up on 57 announcements](whole-study.md). No direct evidence of better performance remains in the subgroup without repeated sentences.

## What ran where

### 29 December 2026

The [new workload comparison](attention.md) and [ordered lift movements](steps.md) were tested on the laptop after the private verification below. Desktop and phone checks covered the two withdrawal assumptions, all four draft examples in the new movement exercise, and the existing five stations. The historical Sprite receipt and digest describe the earlier build.

We ran [d18e058](https://github.com/SaiManas2106/detour-loop/commit/d18e058) from a temporary directory on the same private Sprite with a fresh SQLite database. Pinecone search found the expected example at each of five stations. The connector refused index listing (HTTP 403). In the subsequent batch, 11 searches, three cached results and six idle steps accounted for all 20 historical observations. All 62 candidate positions, ranks and scores matched the saved record. This measures reproducibility on those inputs. It does not measure relevance or generalization to new operators.

The first check stopped on a version mismatch. Two observations now include an additional line for editorial review. The [verifier](../tools/confirm_sprite.py) reconstructs the original versions before computing the two new ones. The [tests](../tests/test_confirm_sprite.py) reject stale versions. The second live run matched every expected decision, including both additional checks. The [historical record](../data/sprite-trace.json) remains intact.

The laptop and Sprite replay files shared SHA-256 `c9592f19c1ca50ddd13660f1728d38dbaa83b2fd32655c74fde8b5cfca1665ea`. The Sprite returned to suspended status. No drafts were uploaded and no public endpoint was created. Run `python -B tools/confirm_sprite.py` for offline reconstruction only. Live checks require the separate private connector and explicit `--live` flag.

### 28 December 2026

On December 28 we copied the updated runtime at [68d1743](https://github.com/SaiManas2106/detour-loop/commit/68d1743e5dc7b19026ff239beeddd2a73f131eca) to the same private Sprite. It refit the experimental forecast from grouped counts, rebuilt the replay and ran the five watches against the Pinecone connector with an unused SQLite path. All 20 returned version digests, action lists, references and connector states matched the [original sanitized run](../data/sprite-trace.json). That includes 11 fresh searches, three cached results and six idle observations. No provider credential or private endpoint is needed for offline review.

The laptop and Sprite HTML files had identical SHA-256 values of `5bd152de515e750e165aa14309113ae6f7b3ce53cf865854746ac17fa5f5bfd4`. This verifies the reconstructed demo and the historical scenarios. It does not imply the external service will always return the same ranking. The Sprite returned to suspended status after testing.

The first live attempt stopped on an unusable result. A station verification reported an unavailable connector or invalid response. Two diagnostic reads succeeded with a longer timeout. The unmodified runtime then passed all five known draft checks and the complete 20-observation batch on a fresh database. The cause was unresolved. The count of 11 fresh searches applies only to the successful batch.

| Component | Evidence | Limits |
|---|---|---|
| Sprite | One private Sprites 2 instance, 1 CPU, 1 GB, 20-second idle setting. The updated batch ran with the engine at `3840ad2` and a fresh SQLite file. The later heading fallback reproduced all 20 version digests on the Sprite. | On-demand historical execution. No public endpoint or always-running feed. |
| Pinecone | One project on the free tier. A dedicated index accepted 22 authored sentences. A hybrid query combines text ranking with integrated embeddings. | Only synthetic drafts were indexed. Active public headings generate the queries. No paid language model or ChatGPT login is needed. |
| Authorization | The Sprite URL required authenticated organization access. The connector was restricted by Sprite name prefix and project label. Only the exact document search path remained after setup. Each station returned a known hit. A list request returned HTTP 403. | The provider key has project-wide capability on Starter. Scope at the gateway and isolation at the project both matter. The denial checks one path. |
| Execution | [20 chronological observations](../data/sprite-trace.json) across five watches include 11 fresh searches, 3 saved results and 6 with no eligible active heading. A suspended Sprite woke for read-only testing. | A saved result is a cache hit. The final trace excludes setup, probes, earlier test runs and the two separate five-query benchmarks. |
| Failure modes | Automated tests simulate timeout or denial, empty answers and stale reviews. Local rules survive a failed search. Batch verification stops on a failed or empty search. | Provider failure handling was tested with mocks. Only the list denial was intentionally exercised against the live policy. |
| Interface | Chrome checks across viewport widths from 320 to 1,536 pixels included a desktop and 390-pixel phone workflow. They covered all five replays, persisted decisions, rewind, user text escaping, export and the research tab. The portable copy also ran disconnected with zero HTTP requests. | The movie presents local captures and separately labeled private measurements. The replay is a reconstruction from the captured ranks and archived sources. Neither is a live public cloud service. |

The trace consists of station keys, times, states, version digests, public lift IDs, synthetic draft IDs and returned ranks or scores. The replay builder recomputes every decision and compares the digests, ranks, action categories, edges and cache states. It also recomputes both search scores. This checks internal consistency. Independent end-to-end verification still requires a configured private Sprite and connector.

### Subsequent cross-agency build

The private Sprite also verified [84518c6](https://github.com/SaiManas2106/detour-loop/commit/84518c690bcd430a665ea86026a2107d7ed6f097). It reproduced the 90-question retrieval study from stored ranks, refit the forecast and regenerated the offline desk. The laptop and Sprite HTML SHA-256 both matched `36687d173d67d8a80d8d4623907857e6d1f48e69a824fa83670ac2c967580059`. The fresh private batch against the connector matched all 20 recorded versions and all 20 actions, including connector states and references. The Sprite then suspended with private access enabled.

The [new-agency evaluation](cross-agency.md) ran separately on the laptop. `python -B tools/cross_agency.py --inputs` reproduced the six reports from local text for 62 Sound Transit notices and seven Sydney controls. A clean checkout verifies the recorded counts without copying those source files. Chrome checked the two-line shortlist and the complete original ranking, including the third relevant line for Wonderland. No volunteer responses entered these checks.

### Station guide build

The private Sprite at [435d748](https://github.com/SaiManas2106/detour-loop/commit/435d7486578b9ed2f3e7a38c15ba3be346b3f8a0) replayed all 145 recorded searches including the two new blind sets. Each of the 55 new queries was originally executed through the private Pinecone connection. The final connected run again matched 20/20 versions and 20/20 actions on a fresh database. The portable desk rebuilt on both platforms with the same SHA-256 of `bb7104aa1891880418b6315a5317245b67d42fcfe4bd71fdcafd89baac3a8c09`. The Sprite returned to private standby.

The [operator checks](operator-results.md) used local sources. The PDF replay on the laptop verified the station split, all 218 sets of predictions and the two directory fields used as evidence in the browser. The browser test changed a single identifier to expose a loop. It also checked unparseable rows, literal rendering of pasted text, resetting the comparison and a local suffix ID. Chrome checked that relevant results omitted by the search shortlist are still visible. These are scripted tests, separate from the voluntary reading exercise.

## Questions a skeptical judge could ask

**Why should a bulletin editor care?** A fallback can become inconsistent as another notice changes. The [agency's published methodology](https://www.opmidatablog.com/latest-posts/measuring-access) describes how alternative wording matters to its accessibility analysis. In the [archive screen](incidence.md), five bounded pairs referred in both directions. Three relied on the opposing lift. Two preserved an additional option. No evidence establishes that a traveler followed this advice or that the agency mishandled an incident.

**Is this just a lookup?** A time-aware numeric lookup tied the review detector on the 24 selected archived cases. The editor still has to identify the affected sentences, inspect the correct version, retain alternatives, record a decision and reopen it when the evidence changes. Those tasks are the reason to build a stateful agent. It has no authority to publish.

**Why use Pinecone?** It retrieves potentially related language from a draft collection and records how each result ranked. A match can ask an editor to inspect a sentence. It cannot establish an outage. On the [predeclared comparison](retrieval.md) full-text and hybrid search each tied the alias baseline at 10 of 12. Two ambiguous descriptions were missed. The small dictionary is enough for this sample. Whether retrieval helps on unfamiliar wording requires a new collection and blind labels.

**Are five pairs enough?** They establish a real text pattern. The strict screen covered only 159 of 2,492 alerts. In the October–December subset, none of 571 alerts had an explicit end. The additional December case demonstrates the uncertainty policy. No population rate follows from these examples.

**Does this compete with routing apps?** The [project rationale and related products](plan.md) describe the narrower task. The output is an editor's review with evidence for each sentence. This is a different decision from calculating a trip. Existing internal agency checks are unknown.

**What would falsify the value claim?** A cold test on unseen bulletins could find that a simple time-aware lookup gets editors to the same decision with less work. Before suggesting operational use, compare the number of unrelated sentences inspected, missed instructions, incorrect holds and reviews reopened after a revision. Freeze labels and keep all versions from a single incident together. Report ambiguous and expired cases separately.

## Larger search trial and recovery check

The [December 28 search update](https://github.com/SaiManas2106/detour-loop/commit/95dfd5700cfc16e313c20e85188ce130277ec430) added [117 recorded searches](unfamiliar-drafts.md) across nine fictional stations. The combined replay has 262 questions. Chrome checked that the top two results from the offline word search matched Python on all 117 new examples, confirmed that changed drafts clear when switching questions and rendered pasted markup as text. The standalone replay made no HTTP requests during the browser checks. These automated checks do not measure human outcomes.

One private batch stopped when a search yielded no usable result. The cause was not captured. A subsequent probe retrieved all five expected drafts and received HTTP 403 when listing indexes. The original 20 decisions matched on a fresh database. After [adding bounded recovery](https://github.com/SaiManas2106/detour-loop/commit/f23470b31b9e6d150f674c6624013783d636b00d), we confirmed the exact search-only policy and reran all 20 observations on another unused database. All 20 decision versions and all 20 action comparisons matched the [original record](../data/sprite-trace.json), including 11 connected, three cached and six idle observations. Fault injection separately verified the one-retry boundary. We have no evidence a retry was needed on the final run.

The final laptop and private Sprite HTML builds had the same SHA-256, `dcb8640e8b338ca563bebf049b4ba6a7dc209477c42d2cc2fa0b2b110b7a52d6`. The two additional draft batches did not change the original actions in this run.

## Reproduce the local checks

```sh
python -B -m unittest discover
python -B tools/evaluate.py
python -B tools/retrieve.py
python -B tools/replay.py
node tools/browser.cjs
```

Run `python -B tools/verify.py` to include the [additional archive evaluation](confirm-results.md) and [145 earlier](search-quality.md) plus [117 later](unfamiliar-drafts.md) editor questions. The earlier run with optional DuckDB passed 157 checks, including 636 Python tests. The first review form run passed 640 Python tests with no skips. Chrome checked the [direction and goods examples](purpose-results.md) in both desktop and mobile layouts. The [Genoa tests](unnumbered-results.md) preserve 12 initial misses and check ordered sequences and access restrictions on retest. Chrome verified the new desktop and mobile examples, including the hold on a draft containing all the correct IDs. The [new feed and copy checks](feed-results.md) preserve two first-pass errors. The revised reader held 6,122 scripted substitutions and left 1,005 correct copies unflagged. Repeated descriptions and the small confirmation group limit interpretation. Chrome verified both Boston examples and the local outage explanation on desktop and mobile. The [editorial comparison](copy-decisions.md) includes two preserved first runs, 320 scripted list checks, 24 number changes and four retained source holds. Chrome verified the interactive decisions and the local lift ID comparison. The [Prague comparison](network-watch.md) checks two status captures, 45 guides and 85 simulated outages. Chrome verified the change in the queue, the expandable list of unmatched numbers and the mobile layout. The [operator and identifier checks](role-results.md) separate initial results from repaired examples. Chrome checked the exit comparison, map labels and local draft edits alongside the existing desktop, mobile and offline workflows. The [Dortmund comparison](context-results.md) checks reused lift numbers, calendar boundaries and missing dates. The original truncated highlight and the corrected reading are verified with local captures. Chrome also tested the station comparison and unnumbered examples in desktop and mobile layouts. The [transit-only audit](transit-results.md) checks independent readings, ID preservation, label provenance and warnings separately. The [named-alternative tests](agency-transfer.md) replay four successive releases and keep results from familiar operators separate. The [standalone outage tests](outage-results.md) regenerate the linear model and score both standalone readers offline. The [local comparisons](local-results.md) replay from saved labels and predictions. Neither Ollama nor a model download is needed for routine tests. The saved [language studies](language.md), [agency tests](agency-evaluation.md) and four [forecast slices](forecast.md) reproduced. Without it, one archive test skips. Node checks independently review 98 selected Boston pairs and verify browser/Python parity on 553 language records. The browser test requires Playwright for Node and Chromium. Run the replay builder first for the portable checks. All 74 additional examples loaded with the expected number of marked references in the offline phone layout. Both [blind forms](human-review.md) passed offline export and resume checks, including invalid or mismatched files. The [timed exercise](editor-trial.md) passed both scripted forms. A second [archive scan](incidence.md) produced identical counts and records on the same input. The scripted checks do not measure volunteer performance or establish agency validation.

An earlier private gateway probe returned a transient connection or response error. The next check returned five known matches and refused index listing. That result confirms the tested policy, without establishing uptime. Offline replay does not depend on continued availability.

Data provided by **MassDOT** via [MBTA LAMP](https://performancedata.mbta.com/). Independent project. Historical examples only. No travel or equipment guarantees.
