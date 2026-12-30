# How many draft sentences need a closer look?

[How long does an editor have a current review?](current-review.md) compares earlier checks and five-minute polling at equal simulated effort.

[Try a copying error](https://saimanas2106.github.io/detour-loop/demo/#copy) to see how an editor checks the shortlisted instructions. The [controlled replay](number-edits.md) covers 123 simulated edits and 86 unchanged Boston notices.

An editor sees two separate problems. A draft can mention the wrong lift without giving its number. A search can also retrieve a perfectly unrelated sentence. The useful question is how much text the editor sees **and** what the shortlist misses. [Study plan](impact-plan.md) · [Line-level results](../data/impact.json) · [Original labels](retrieval.md)

## When the only clue is a landmark

[Try the location comparison](https://saimanas2106.github.io/detour-loop/demo/#location). Start with a fictional notice that places the lift across from the ticket machines. The draft moves it beside them. A generic request to check the lift leaves the editor to find the difference. Here both places are highlighted. Remove the location to see the missing detail, then keep it to see which check remains.

[![The draft says next to the ticket machines. The original says across from them. Both phrases are highlighted for the editor.](location-review.png)](https://saimanas2106.github.io/detour-loop/demo/#location)

Across 14 fictional notices, the earlier reader localized one change and one omission. The revised reader localized all 14 changes and 14 omissions. Neither reported a change on the 14 unchanged drafts. That is **26 additional edits explained**, with all 42 drafts still held for a person. See the [controlled test](location-transfer.md) and [separate Japanese check](wayfinding-confirmation.md). The [offline exercise](location-review.md) is designed to test whether a person makes a better decision with these highlights. No labor savings have been measured.

## When the draft reuses a closed lift

[Compare two drafts](https://saimanas2106.github.io/detour-loop/demo/#closure). In the first fictional notice lift 37 serves track 4. The German notice closes lift 37. The English draft sends readers to it. The editor sees which instruction to remove. Choose **Try another ID**. The notice gives no evidence that lift 4 even exists. An editor needs to verify a replacement.

[![The closed ID and copied ID are highlighted in the German notice and English draft. The editor sees why to hold it.](closure-review.png)](https://saimanas2106.github.io/detour-loop/demo/#closure)

**What changed for an editor?** Both versions held 48 drafts. The revised desk gave a specific reason in 24 additional cases and never accused the other 24 of reusing that ID. [Four constructed sentence forms](closure-transfer.md) account for all 48. With [seven new drafts against real ferry notices](closure-results.md#what-happened-to-proposed-directions), all still needed manual comparison. On [retest with the new reader](relations.md), all seven holds gave a reason. The editor could distinguish a closed asset, a listed replacement, an unlisted choice or a changed location. We have no measured reduction in staff time.

### When the source contradicts itself

[Historical Boston alert 1047709](lamp-wording.md) identifies 858 as unavailable and later directs passengers to that ID. A local draft naming 858 triggered a reuse warning and a source conflict. Changing the draft to 777 removed the reuse warning while leaving the source conflict open. Both drafts stayed on hold. The number 777 was a constructed test input. This check can show an editor why changing one number is insufficient. It cannot verify access or recommend a route.

## Inspect the decision

[Open the initial queue](https://saimanas2106.github.io/detour-loop/demo/#impact) and choose a draft. Compare all sentences, number matching and the agent. Expand the list to see what the editor can set aside on the first pass. Across the five fictional drafts, that is **10 fewer sentences out of 22**. Exclude ambiguous references to see why three of the 12 suggestions could be extra work even when all nine clear references are found.

[Compare the timing pairs](https://saimanas2106.github.io/detour-loop/demo/#performance) to see how quickly the engine can repeat a check. A December 30 rerun on the Boston archive again produced identical results at all 8,664 checkpoints with and without reuse. The medians below use the original six pairs. The [multilingual comparison](https://saimanas2106.github.io/detour-loop/demo/#languages) separately asks what the reader understood.

## What can I check before two lifts close?

Choose **Quick tour → Test two Busan outages**. [Busan’s 932 contingency records](busan.md) contain 84 reciprocal pairs where each individual plan names the other lift. With both unavailable the editor should hold both instructions. The desk exposes the source rows and flags two pairs with conflicting line labels. Matching by station name and lift number alone would have added four unsupported candidates. These are potential review decisions. The dataset does not measure concurrent failures or harm prevented.

## How much should I open first?

[Try making the decision](https://saimanas2106.github.io/detour-loop/demo/#decision) with the method names hidden. Choose which pair supports the full answer, check the project’s reasoning and inspect the next line if the two searches disagree. The [comparison across 85 questions](second-look.md) counts each line shown and reports what happens if editors open the rest of an incomplete draft.

The [guided review](../README.md#try-the-decision-in-one-minute) opens the recorded ranks under **Evidence → Where does Pinecone help?** On the same two-line budget, 23 of the 27 answerable follow-up questions had every required line in both lists. Pinecone alone completed two, local word search alone completed one and both missed part of one. Inspect all four exceptions. That gives 25/27 for Pinecone and 24/27 for word search on these fictional questions. The 18 questions with no complete answer remain part of the workload. A retrieved sentence cannot establish an outage.

Choose **Quick tour → Find the missing step**. In the [recorded search comparison](review-depth.md), the first two Forge results leave a passenger in the ticket hall. A third line completes the route. Across 45 fictional questions that extra search depth recovers two complete answers and adds 43 unrelated lines. Combining the top two results from each search cuts 23 of those unrelated lines. Opening the same number per question in Pinecone order produces the same coverage. Earlier questions expose two misses even with three lines. The 18 unanswered follow-up questions stay in the reading count.

**Count the work after the first search.** Choose **What if I open the rest?** In the [selective review scenario](evidence-trial.md) an editor catches every missing step and checks every unanswered question. Combined results expose 285 lines, starting with two exposes 290 and starting with three exposes 297. Reading all drafts exposes 540 in every approach. The six-question human exercise records errors, expansions and active time so a quicker mistake cannot count as a productivity win.

## Does the editor have time to finish?

[Set the review time](https://saimanas2106.github.io/detour-loop/window/) and choose a schedule. Under the [five-minute assumption](review-window.md), one editor finished 16 of 19 Boston cases after alerts and scheduled starts, 15 with five-minute checks and 12 on the hour. The first schedule required 20 attempts because the evidence changed during four reads. Earlier detection can leave time to act and can also create work. These are historical simulations.

## When the same numbers lead different ways

Choose **Quick tour → Check two starting points**. A tram rider and a driver have different instructions. Removing the labels changes what the reader can do. Moving the lines intact preserves both assignments. The earlier comparison referred both edits for manual interpretation. The [new comparison](arrival.md) explains the difference in all 36 such scripted cases. Every draft still needs human review. Timing and human decision accuracy remain open questions.

## When the words stay the same

In **Impact**, toggle **Skip unchanged withdrawals in the comparison**. The [two-year audit](attention.md) counts full reads separately from timing checks. **244 transitions** had no new publication to trigger review. The benefit in text prompts depends heavily on the existing workflow.

## When the route never names a lift number

**Test notices → Inspect one notice with the local AI → Three lifts, no lift numbers** shows a missing vertical movement. The [second test](steps.md) preserves the eight passages initially deferred for manual review and reports repeated wording separately.

## When the draft names the lift that was out

Choose **Impact → Try a draft check**. The first example shows how an editor could copy the right number from the wrong sentence. Across [36 scripted list checks](copy-decisions.md), a number search missed 18 of 27 changes. The previous reader deferred 12 decisions and flagged two unchanged lists. The revision resolved both types of error on retest. Four conflicting sources in the older collection still trigger holds even if the draft numbers agree.

## When two saved reports disagree

In **Impact → Compare Prague reports**, an editor can see why a guide that would pass a check against one status list needs a second look. [The Prague comparison](network-watch.md) separates two status flags from three guides with lift numbers missing from the index. It measures the review queue. A pilot would need to measure correct decisions and elapsed time against an editor using the same two reports and station names.

## When the source lists two exits and the draft keeps one

In **Impact → Check an omitted exit**, compare three invented drafts with the access points in a historical Sapporo notice. The desk checks omissions and additions separately, without treating the exit number as an equipment ID. [See the source, drafts and limits](role-results.md).

## When the same number means different lifts

Open **Impact → See a real example from Dortmund**. Four archived notices produced four possible matches by lift number. Three linked different stations. One pair shared a station and overlapping date ranges. [Inspect the comparison](context-results.md) to see which instruction an editor should verify. This measures review candidates. The [human exercise](editor-trial.md) is needed to measure time and decision quality.

## Two descriptions disappeared

At Maverick an outage notice for 965 was followed by another for 966. The recorded Pinecone search moved the courtyard description from second to third place. At Assembly the paid-lobby description moved the same way. In both cases two lines already flagged by number or place occupied the first two positions.

The new shortlist keeps the original queue and looks one step further when both top slots duplicate stronger matches and there is a bounded conflict. It can add one ranked sentence mentioning a lift or elevator without a detected equipment ID. The local reader checks for any ID mention, even in a warning. A low recommendation score cannot erase a competing lift ID. This is a question for the editor. It cannot change a hold, approve a draft, modify a historical observation or cause a connector request.

| Selection across five second observations | Shown | Relevant | Extra | Missed |
|---|---:|---:|---:|---:|
| Read every sentence | 22 | 12 | 10 | 0 |
| Number alone | 6 | 6 | 0 | 6 |
| Number or curated place | 10 | 10 | 0 | 2 |
| Same plus original Pinecone top two | 10 | 10 | 0 | 2 |
| Same places and numbers plus top three | 15 | 12 | 3 | 0 |
| Places and numbers plus any lift word | 14 | 12 | 2 | 0 |
| Places and numbers plus lift words in digit-free lines | 12 | 12 | 0 | 0 |
| Revised shortlist from recorded ranks | 12 | 12 | 0 | 0 |

**10 fewer lines in the initial queue** compared with checking all 22. **Two more** than the original 10, both ambiguous. The simple digit rule tied the revision. It cannot distinguish an equipment number from a platform number. The five stations and 22 fictional sentences were visible during development. These results demonstrate the workflow on known examples. They establish neither an independent ML gain nor a percentage of human time saved.

**Challenge the labels.** Three lines are debatable. If an editor requires explicit evidence and treats all three as irrelevant, the shortlist contains nine relevant and three extra lines. The original top two plus aliases already found all nine and had one extra. The desk keeps suggestions separate from holds. The search comparison uses the [stored hybrid results](../data/sprite-trace.json) from a private Sprite. Only two of 20 observations received new suggestions in offline replay.

## Does the agent have to reread every instruction at every check?

**119.86 s to 4.76 s median engine time, with identical output at 8,664 hourly checks.** This is about 25× faster on this laptop for a repetitive historical replay. It measures the review engine alone. Data loading, the browser, human review and external searches are excluded. [Raw times and totals](../data/workload.json) · [Benchmark](../tools/workload.py)

The same [archive cohort](incidence.md) of 2,492 alerts and 5,220 revisions was sampled at the beginning of every UTC hour from January 1 through December 27, 2026. A later revision replaces the prior one before filtering. The test removes withdrawn rows, non-elevator changes and mismatched heading identities. Only the latest visible revision can supply text. Across 479,383 eligible readings the bounded cache reused 478,764 results and ran the parser 619 times. There were 256 slots. A fresh cache started each run. Its key includes the lift ID, exact text, heading and heading policy. The agent recalculates time windows, links and conflicts on every check.

Six pairs alternated which version ran first. Every pair compared all output objects including evidence and source states. The output digest permits comparison on another machine. Run `python -B tools/workload.py` to check the stored totals. With DuckDB and the exact local December 28 Parquet snapshot, use `python -B tools/workload.py --archive PATH` to repeat one full comparison. The optional `--record` repeats all six pairs and replaces the local timing file. Allow several minutes and memory for both result lists. A changed upstream file will fail the digest check.

This is a systemwide stress workload over notices created in the study period. It deliberately keeps older open notices. Across the 8,664 checks, 8,613 had uncertain status. The number of checks is neither a count of incidents nor an estimate of volume at a single editor's desk. The timing advantage depends on repeated and shared wording. A single short notice may see no improvement.

## New false-alarm checks

The [frozen map reader](https://github.com/SaiManas2106/detour-loop/commit/7f3b1e9) returned no candidate IDs in four previously unused German passages. The [moBiel Jahnplatz advisory](https://www.mobiel.de/aktuelles/newsarchiv/newsarchiv-2021/aufzug-am-jahnplatz-vor-mcdonalds-wird-saniert/) directs readers across the road near an address. Three complete [BOGESTRA disruption entries](https://www.bogestra.de/fahrplan-mobilitaet/aufzugsstoerungen) contain service numbers, including U35. These were reviewed with source text visible and [labels fixed before running the model](../data/controls18.json). They contain no explicit alternate elevator IDs, so precision and recall are undefined. These checks are separate from the [91.7% operator result](transit-results.md). No human validation. Public pages can change.

## When the word “detour” is misleading

In an authored check, the map reader extracted 41 from “Detour: Do not use elevator 41.” as a suggestion. The new `--model notice` applies a narrow, local prohibition rule to each mention before combining votes for the same ID. It preserves the exact warning spans and the other recommendations. It handles several direct forms in English, French and German. Indirect negation, qualifications, changes of scope and other languages still require inspection.

On [72 constructed contrasts](../tools/warning_check.py) the earlier reader produced 48 correct links, 48 extra and no misses. The revision kept all 48 with no extras. These are variations of the same few patterns. The original 249 local passages were also rechecked, retaining the same 211 correct references with no extra or missed IDs. Both are regression measures. Run `python -B tools/warning_check.py` for the synthetic set or add `--captures` for the local original files. The full public test and offline replay need no private captures.

## Reproduce

Run `python -B tools/impact.py`. The command verifies the recorded state and recomputes every candidate and classification count. The optional `--controls artifacts/controls18.json` verifies local text captures against the public digests and repeats the four German predictions. Original passages are excluded from the public package. All conclusions apply to historical text only.

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). Independent analysis. No live service or passenger outcome claims.
