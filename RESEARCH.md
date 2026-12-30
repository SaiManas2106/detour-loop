# Detour Loop research and reproduction guide

[Start with the guided review](README.md) · [Compare 13 languages](docs/field-panel.md#what-changed-across-the-268-passages) · [Check date-dependent directions](docs/phases-results.md) · [Compare location edits](docs/location-transfer.md) · [Check fresh location results](docs/wayfinding-confirmation.md) · [Inspect the development history](docs/progress.md)

[Reconcile the demo with the evidence](docs/entry-evidence.md) · [Compare 146 actual revisions](docs/revision-check.md) · [Reveal one edit](https://saimanas2106.github.io/detour-loop/changes/) · [Test 110 revised notices and 171 drafts](docs/update-audit.md) · [Unnumbered backups in Buffalo and a Detroit control](docs/street-review.md) · [How long a decision stayed current](docs/current-review.md)

**Would you publish a detour that sends someone back to the broken elevator?**

At Maverick station in Boston, an outage notice for elevator 965 directed readers to 966. The notice for 966 pointed back to 965. A transit bulletin editor following either notice in isolation could copy that loop into the next bulletin.

Detour Loop is a personal review agent for that editor. It follows the instructions across active notices, finds the draft sentences that need attention and reopens the decision when the wording or timing changes. Only the editor can publish.

[View the desk](docs/review-desk.png) · [Read the 76-second tour](docs/walkthrough.md) · [Compare the shortlist](docs/impact.md) · [Verify the Sprite run](docs/verification.md) · [See the development history](docs/progress.md)

## Try the editorial decisions

Run `python -B tools/replay.py` with Python 3.11+ and open `artifacts/Detour-Loop.html`. The interactive replay runs offline without credentials.

1. **Review desk.** Open both Maverick sources at 05:05. Hold two specific instructions, check an ambiguous third line and leave the fare information alone. Advance to 08:00 and 10:15. Only the later update supplies shuttle wording.
2. **Quick tour → Test two Busan outages.** Select **Both lifts** and open the planning records. Rows 1 and 3 of a [real Korean contingency table](docs/busan.md) send riders back to each other. Switch one failure off. The remaining instruction needs verification. The failures are simulated.
3. **Quick tour → Review five drafts.** In the first Spanish draft, lift 03 is correct. The sentence no longer says who should use it. Choose **Hold for review**, then **See corrected wording**. Open **Compare real passenger guidance** to [try five policies](docs/draft-shift.md) on 16 real Scandinavian passages. Eight optional checks find three more instructions. The other five check descriptions of facilities. Open **What changed for Norwegian editors?** and exclude the airlines to see which gains remain.
4. **Quick tour → Check two starting points.** A fictional bulletin sends tram riders to the car park lift. Try **Remove labels**, **Reorder lines** and **Restore wording**. The numbers stay the same. [See the assignments and the real-world misses](docs/arrival.md).
5. **Quick tour → Find the missing step.** The first two search results leave the passenger in the ticket hall. Choose **Show a third line** to find lift D, then **Try a missing fact**. No search result gives the fare. [Compare the reading effort](docs/review-depth.md).

![Two archived directions pointing back to each other, with two draft holds and a separate wording check](docs/review-desk.png)

**Before an outage.** Detour Loop found [84 reciprocal pairs in 932 Busan plans](docs/busan.md). An editor can request an independent alternative before both lifts are taken out of service. Two pairs have inconsistent line labels to verify. Twelve individual directions had no exact match. These counts describe the plans, without assuming any simultaneous failures.

**What an editor gains.** In [45 fictional questions](docs/review-depth.md), two search results covered every required line for 25 of 27 answerable questions. Combining two short lists covered 27 of 27 with 112 lines shown, compared with 135 for always opening three. Pinecone alone tied at the same list lengths. Choose **What if I open the rest?** When an editor spots every gap and checks every unsupported question, the difference falls to [12 lines, 285 versus 297](docs/evidence-trial.md). Checking all drafts erases the difference. Human time savings remain unmeasured.

**How well does the reader transfer?** We froze each change, recorded its new sources and kept the first results. These are separate comparisons using project labels. None established 95% precision for numbered alternatives in new transit outages.

| First reading | Previous → revised | What the comparison shows |
|---|---:|---|
| [16 new publishers](docs/multilingual-results.md) | 8/13 → 9/13 passenger IDs | One indexed Korean caption |
| [14 more publishers](docs/linked-results.md) | 4/13 → 7/13 passenger IDs | One indexed Korean route guide |
| [10 new transport publishers](docs/actions-results.md) | 0/6 → 1/6 access conditions | One ferry policy. All four facility descriptions stayed clear. |
| [20 new transport publishers](docs/advice-results.md) | 4/14 → 7/14 access conditions | Two Portuguese sources and a Spanish coach service |
| [19 more transport publishers](docs/cues-results.md) | 3/11 holds → 6/11 with optional prompts | The extra checks also flagged five controls. Plain keywords achieved the same coverage. |
| [16 Scandinavian publishers](docs/nordic-results.md) | 0/11 → 6/11 access conditions | Six useful holds across three languages. Optional prompts surface three more instructions and five facility descriptions. |
| [12 Norwegian publishers](docs/priority-results.md) | 0/6 → 3/6 useful holds | With prompts, both readers reached all six instructions. Unnecessary prompts fell from six to five. |
| [11 more Norwegian publishers](docs/travel-results.md) | 0/6 → 2/6 useful holds | Both gains came from venue directions. The two transport instructions still required prompts. |
| [19 new publishers](docs/works-results.md) | 1/8 Japanese closure IDs in both versions | No gain on first reading. Both readers surfaced 6/6 Norwegian instructions, four through optional checks. |
| [16 further publishers](docs/dated-results.md) | 2/6 → 4/6 Japanese closure IDs | Both extra warnings came from one manager. Norwegian holds rose from 2/8 to 3/8 and 8/8 reached an editor. |
| [21 further publishers](docs/banks-results.md) | 2/20 Japanese closure IDs in both versions | One hospital contributes 16 misses. Both versions referred 8/9 useful Norwegian passages. |
| [22 later publishers](docs/sections-results.md) | 3 → 4 automatic Norwegian holds | All 14 useful passages reached the editor, ten via optional checks. The Japanese range was missed. Neither new transit operator directed passengers to a numbered substitute. |
| [26 new publishers](docs/ranges-results.md) | 12/12 Norwegian referrals in both versions | No first-reading gain. Four Japanese suggestions from freight and work schedules were incorrect. |
| [14 later direct publishers](docs/ranges-results.md#follow-up-test-on-14-later-direct-publishers) | 7/7 Norwegian referrals in both versions | The revised reader highlighted one more floor restriction inside an existing hold. Both versions missed four Japanese conditions. |
| [Dated Japanese alternatives](docs/phases-results.md) | All 120 fictional date swaps flagged | On nine new publishers both versions held 1/8 access conditions and found 1/7 affected IDs. |
| [14 new Japanese publishers](docs/phases-results.md#two-first-readings) | Access holds rose from 0/11 to 7/11 | All seven gains were in facilities. Both readers missed 3/3 transport conditions and 7/7 affected IDs. |

Neither of the two earlier passenger ID tests added a false suggestion. Neither improved on direct sources alone. Run `python -B tools/transfer_summary.py` to remove each publisher in turn. Both ID gains can disappear when one source is left out. The Scandinavian test retains five to six additional correct holds. These are separate first readings with different versions. These guidance tests cannot establish transit outage precision.

**What still fails?** On [separate lift works](docs/priority-results.md#numbered-lift-outages) both versions missed the two hotel replacement IDs and a parking alternative in a work specification. An [airport authority record](docs/detour-controls.md) named the lift absorbing traffic, but the reader missed the closure warning. Five quoted Norwegian detours now trigger holds after development. Four were missed on first reading. No new transport authority issued a direct numbered replacement instruction in this sample.

The [private paired review form](docs/field-panel.md) covers 268 passages in 13 languages. It counts disagreement, uncertainty, missing readings and useful instructions lost under a new review policy. Independent human validation is pending.

<details>
<summary>Explore more examples and previous field results</summary>

**Earlier comparisons.** See the [previous 20-publisher test](docs/instruction-results.md) and the [earlier renovation error and delivery check](docs/paragraphs.md). Review [72 controlled edits](docs/arrival.md), the [earlier field results](docs/arrival-followup.md) and the [phone layout](docs/arrival-mobile.png). In **Impact**, switch from **Revised shortlist** to **Original top two** to see a missed courtyard sentence.

**Test notices.** Change “use” to “do not use” to break a loop. Open **Inspect one notice with the local AI** for 29 saved examples. Start with **Which lifts are for freight?** and **Which lobby?** to see a [delivery error, a missing card and a changed entrance](docs/layout.md). Try **Passenger, staff or freight?** to see why [an editor would hold three different drafts](docs/passengers.md). Choose **Same lifts, different passengers** to [catch a swap that preserves every ID](docs/access.md). You can also check [conditions](docs/qualifiers.md), [alternating closure dates](docs/windows.md) and [multiple closures](docs/regions.md). Run `python app.py` locally to check fresh text on your computer.

On [22 publishers from the previous round](docs/handoff.md), the reader recovered 13 of 17 intended passenger lift IDs, up from 9. Both versions made two extra suggestions. Three Korean guides account for the gain. All six conditions were missed. Neither new transit notice named a replacement lift. When the same lift appears in passenger and staff directions, the local tool now shows each occurrence separately.

In a previous round on [17 new publishers](docs/clause-transfer.md), the local reader found 7 of 21 intended passenger lift IDs with 4 extra, up from 6 with 4 extra. The gain came from one parking guide. It missed all seven conditions. The two transit controls offered a shuttle or taxi. Neither named a numbered replacement. A simple cue comparison matched the learned model. Keep a person responsible for every decision.

Two [earlier tests](docs/layout.md) found significant gaps in multilingual notices. The readers had identical passenger ID scores within each comparison. The first mixed sample yielded 6 correct, 6 extra and 4 missed IDs. The second yielded 1 correct, 2 extra and 17 missed. Neither included a qualifying numbered replacement from a new transit operator. The desk now shows unlabelled numbers in context for manual review.

In the [earlier test on 16 passages](docs/passengers.md), the local reader recovered four complete passenger lists out of six, up from two. The later development retest recovered all 12 intended IDs, seven freight labels, six conditions and three places on those same passages.

</details>

## Would you reuse last week's paragraph?

At Porter the earlier directions recommend Elevator 985. The next notice closes it. Run `python -B tools/carryover.py` and open `artifacts/Carryover.html` to switch the paragraph and see the evidence. Across 18 stations the desk caught all 18 stale drafts and left 18 unchanged full notices unflagged. A simple check that skips an identical headline tied that result. With only the paragraph, the desk referred all 18 matching drafts to an editor. [Compare the decisions and try the private exercise](docs/carryover.md).

[Two new rail operators](docs/passages.md) supplied three replacement locations. None named a replacement by equipment ID. On five separate follow-up passages the reader found three of four recommended IDs, missed two restrictions and added no extra IDs. The 95% precision target on new operators remains unverified.

## Why check before the next update?

At Quincy Adams, two notices pointed to each other for **11 minutes and 26 seconds** between hourly checks. The second window began 13 seconds after publication. Choose **Why timing matters** on the opening screen to replay the sequence. Give the editor five minutes to respond, then compare with a regular five-minute check. [See the timeline](docs/schedule.png) · [Review the historical comparison and DSB test](docs/recheck.md)

## What earns another review?

In **Impact**, try **When does the editor need to reread the text?** A [two-year Boston replay](docs/attention.md) found **244 scheduled starts or expiries without a new publication**. If an editor already skips unchanged withdrawals, the comparison shows four fewer full-text prompts in 2021 and 1,698 fewer in 2022. Change that assumption to see the effect. The comparison measures prompts. Human time savings remain unknown.

In **Test notices**, choose **Three lifts, no lift numbers**. The first draft skips a lift on the way to the exit. Try reversing the last movement or changing the platforms. [See the comparison](docs/lift-steps.png) · [Check the first failures and retest](docs/steps.md)

## When every number matches and the draft still needs review

Choose **Quick tour → Catch a lift swap**. A draft sends passengers to the lift reported unavailable. The editor sees exactly which numbers switched roles, without entering an ID list. The comparison caught all 132 scripted swaps on copies of familiar Boston notices. Three simple wording changes per notice produced no false differences. [See the screen](docs/prose.png) · [Check the controls and the missed Korean ID](docs/prose.md)

Next, choose **Try a harder swap with matching lift IDs**. Moving whole paragraphs preserves the directions. Swapping just the headings sends passengers to the wrong lift. On controlled Boston edits, the desk caught 73 of 73 changes on retest and flagged none of 62 valid drafts. Checking number order caught 43 changes and flagged 23 valid drafts. [See the screen](docs/assignment.png) · [Check the separate Washington State and Japanese results](docs/instructions.md)

In **Test notices → Inspect one notice with the local AI**, choose **Two directions, staff required**. Compare **Swapped destinations**, **Missing assistance note** and **Corrected draft**. Lifts 8, 15 and 16 appear in all three. Check which second lift belongs to each destination and whether the draft keeps the instruction to ask for help. The editor makes the final decision.

On two previously seen Genoa notices, the comparison identified all four simulated changes to lift sequences and flagged none of the four unchanged sequences. The older checker already held all eight drafts. Editors can now see exactly which directions changed. [See the comparison](docs/direction-check.png) · [Review the experiment and two new rail operators](docs/purpose-results.md)

[Four Genoa notices](docs/unnumbered-results.md) exposed 12 missed recommendations on the first attempt at a new metro operator. The repair recovered all 12 on the same articles and held both restricted cases even with matching IDs. The 95% independent precision and preserved recall goal remains open. [Check the local reader](assistance_review.py) with `python -B tools/read_outage.py --model copy` and a notice on standard input.

## Can you spot the wrong lift?

In **Impact → Try a draft check**, select **Worcester**. The notice identifies lift 782 as unavailable and describes an alternative by location. A proposed bulletin tells readers to use 782. Flag it, then try **Quincy Adams**, where the copied number is correct. [See the decision](docs/outage-copy.png) · [Check the evidence](docs/feed-results.md)

On 6,122 historical Boston alerts with the affected ID copied into an invented detour, the revised reader held every draft for review. The previous version deferred 1,252 of those decisions. Neither reader flagged any of 1,005 correctly copied lists covering 44 distinct descriptions. The large sample repeats familiar wording. [Six new feeds](docs/feed-results.md#six-additional-public-feeds) supplied 42 explicit lift outages and no numbered alternatives. They test false alarms only.

For a second comparison, choose **Haiderpur Badli Mor**. In the [reported Delhi advisory](https://www.newdelhitimes.com/lift-no-02-at-haiderpur-badli-mor-metro-station-temporarily-unavailable/), 02 was unavailable and 01 was the alternative. The invented draft repeats a real number in the wrong role. Try flagging it, then check whether the next draft is correct. [See the decision](docs/copy-decision.png) · [Inspect first readings and the retest](docs/copy-decisions.md)

On 36 scripted list checks from nine passages, the initial reader made 22 correct decisions. The revision made 36 on the same passages after repairs. Those 14 improvements resolved 12 deferrals and two unnecessary flags. The older 284 list checks stayed correct. Human outcomes and 95% precision at unseen transit operators remain unverified. Run `python -B app.py` to check a new notice against copied lift IDs on your computer.

## Would a second report change an editorial decision?

Open **Impact → Compare Prague reports**. Turn the comparison off and back on. Two saved views of [DPP’s status list](https://www.dpp.cz/cestovani/bezbarierove-cestovani/stav-vytahu-a-plosin) disagree on lift 398. An editor now has a specific instruction to hold and a question for the operator. Of 45 station guides, two have status flags and three contain numbers absent from the index. The reports cannot establish current service. [See the desk](docs/network-watch.png) · [Check the first result on 36 reserved guides and the separate retest](docs/network-watch.md)

## Can a shorter draft drop an exit?

Open **Impact → Check an omitted exit**. A [historical Sapporo bulletin](https://www.city.sapporo.jp/documents/213902/202603_16-22.pdf#page=3) listed lifts near two exits. Switch between three sample drafts to see the missed exit, an unsupported addition and the corrected list. [See the comparison](docs/exit-comparison.png) · [Test an edit and inspect the results](docs/role-results.md)

The [location transfer tests](docs/role-results.md#what-happened-on-new-data) include 20 public passages. Five of the 11 strict rail notices directed readers to other lifts by location or role. None supplied an explicit alternative equipment ID. Both readers also kept all 185 links in 116 controlled variations of familiar wording. This tests number sensitivity. The 95% precision target on new operators remains open.

## Would a lift number alone catch the problem?

Open **Impact → See a real example from Dortmund**. An archived notice sent readers to lift 2. A second listed that lift as unavailable during overlapping dates. Of four possible matches by number, three involved a different station. **One pair needed verification before the editor reused the wording.** [Inspect all four matches](docs/station-comparison.png) · [Check the dates, sources and limitations](docs/context-results.md)

The local reader retained every previously correct ID in paired tests. On familiar Boston notices it reduced extra IDs from three to one. On familiar New York directions it reduced misses from six to one. Both readers found both alternatives in the new third-party archive. In that earlier study, the operator-issued lift notices contained no numbered alternatives. [See those earlier results](docs/context-results.md#what-happened-on-previously-unseen-passages).

## Why keep checking after the first review?

Sometimes the clock changes the decision. Sometimes the agency changes the instructions. **Impact → See the 08:00 check** shows two estimates expiring at Maverick. Advance once to see when the agency actually published new wording. Open **What if we kept the old directions?** to inspect nine real changes at other times.

- [Timing audit](docs/revision-audit.md) · 109 estimates expired and 24 scheduled windows began without a new publication. The app and a separate SQL query agreed at all 16,830 instants tested.
- [Wording audit](docs/updated-text.md) · Keeping the previous list through 32 changes would have retained 10 stale lift references and missed one new reference. Both readers matched the revised labels. Only four positive links remained after removing known and duplicate wording.

Both studies use historical Boston notices. They assess the review workflow at a known agency. They cannot establish time savings for a person or performance at an unfamiliar agency.

## What changes for the editor?

| Question | Observed result | Where it applies |
|---|---|---|
| Did a copy edit change who takes each lift? | [36 changed or incomplete drafts, 36 preserved assignments](docs/arrival.md) | Six fictional patterns. Every lift number still appeared. Free-form paragraphs can require a manual check. |
| Which lines appear first? | [12 of 22 shown](docs/impact.md), including two ambiguous lines displaced by search ranking | Five known fictional drafts. A simple local rule tied this result. All lines remain inspectable. |
| When would a check catch the overlap? | [14 of 19 on the hour, 18 at publication, 19 with planned starts](docs/recheck.md) | Immediate checks on selected bounded pairs. With five minutes of response delay, the last policy caught 16. |
| Does timing reduce false alarms? | [15 extra flags fell to zero](docs/confirm-results.md), with 24/25 relevant links found | 32 selected historical pairs. Time-aware number matching tied the first review. |
| Can repeated checks run faster? | [119.86 s to 4.76 s](data/workload.json) median engine time, identical output at 8,664 hourly observations | Six paired laptop runs on repeated archived wording. Human review time remains unmeasured. |

[Inspect the workload comparison](docs/impact.png) · [Read the limitations](docs/impact.md) · [Test with a volunteer](docs/editor-trial.md)

## Where the agent runs

```mermaid
flowchart LR
  A[Archived notices] --> B
  subgraph S[Private Fly Sprite]
    B[Select visible versions] --> C[Check directions and time]
    C --> D[Versioned editorial review]
    B --> E[Search active headings]
    D <--> F[(SQLite)]
  end
  E --> G[Sprites connector] --> H[Pinecone]
  H -->|Draft ranks| D
  D --> I[Editor checks the evidence]
```

[Recorded private execution](data/sprite-trace.json) covered 20 observations, 11 searches through the Pinecone connector, three reused rankings and six observations without an eligible query. The read-only replay separates recorded decisions from later local review suggestions. A rank alone can never create a hold. [Private configuration](docs/connector.md) · [Implementation](#implementation)

**Historical editorial review only.** Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). Independent project. No agency endorsement, travel guidance, physical access or service guarantee. See the [data agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf).

## Further experiments

<details>
<summary>Open the evidence by study, including unsuccessful tests and corrections</summary>

## Try one edit that changes the decision

Run `python -B tools/replay.py` and open `artifacts/Detour-Loop.html`. Choose **Test notices → Check a missing lift number**. The first direction says **3-07**. The guide lists **307**. In the first notice, change 3-07 to 307. The two directions now send passengers in a circle. Undo the edit and the loop disappears. This is an invented example. The agent leaves the ID decision to the editor.

[Preview the exercise](docs/station-check.png) · [Check the station guide study](docs/operator-results.md)

## What happened outside Boston?

**[Earlier transit operator results](docs/transit-results.md)** · First readings across 36 operator-issued elevator interruptions found 22 correct references with two extra and none missed. Precision was 91.7%. All positive cases came from one operator. A later model fixed both extras on retest. [Try the local conflict warning](docs/transit-results.md#what-changed-for-a-reviewer) or [audit each result](data/map-results.json).

**[Earlier standalone results](docs/agency-transfer.md)** · The offline layout reader recovered all five named alternatives across five outage or restricted-access notices from four new publishers. The original model also found all five and incorrectly recommended one broken elevator. Only two notices named substitutes. No 95% population claim or automatic use. Two further checks used the familiar Milan format. [See the results and earlier failures](docs/agency-transfer.md#what-went-wrong-in-earlier-tests) or [try it locally](docs/agency-transfer.md#run-locally).

**[Earlier standalone AI on actual outages](docs/outage-results.md)** · The revised Llama reader recovered 19 of 20 links with no extras on familiar Sound Transit examples. In new transport notices it missed all four named alternatives across two airport bulletins. A separate locally trained classifier found both alternatives in the later Seattle bulletin and mistook one Atlanta concourse letter for a lift ID. Neither model qualified for automatic use. Try the [standalone command](docs/outage-results.md#audit-and-reproduction) or inspect the [first readings](data/outage-first.json).

**[Station route model test](docs/local-results.md)** · On 54 reserved Osaka Metro routes the desk found all 11 named lift references with zero false alarms. The previous reader tied it. The on-device Llama classifier found the same 11 but added 10 incorrect IDs. All positive routes came from just three stations. On a separate set of 63 already examined passages, the reader improved from 60% precision and 60% recall to 83.33% precision and 100% recall under the stricter interpretation of a disputed shuttle map. Keep an editor in the loop. The desk runs without Llama.

On 20 previously unscored Sound Transit alerts, the revised reader found all 20 recommended lift IDs and added one extra. **Precision rose from 73.33% to 95.24% and recall from 55% to 100%** against the original version on those same alerts. All the positive examples came from three familiar stations. On a separate first test at 11 unfamiliar station groups, precision was **88.24%** with 100% recall. Both samples were small, deliberately selected and labeled by AI. [Compare the first runs, errors and known reruns](docs/cross-agency.md).

[Atlanta and London](docs/operator-results.md) exposed two false flags from ride counts and two missed single-letter IDs. On 32 new synthetic signs after repairs, precision was 86.96% and recall 100%. The remaining three false flags are fixed on the known rerun.

**A separate directory test** reserved 174 Delhi Metro stations. The directory reader extracted 264/269 equipment IDs with zero extras, up from 257/269 using the earlier prose rules. It recovered 12 and lost five. The directory cannot verify availability.

The [original Pinecone test](docs/search-quality.md) asked 145 questions about 22 drafts. We then added [108 fictional drafts at nine new stations](docs/unfamiliar-drafts.md). On 45 fresh questions, the first two results contained **34 of 36 relevant lines** and 56 extras. The revised filter kept 19 correct lines and nine extras. The desk now shows the raw results first. Search cannot approve a route or change a hold.

**Try it in under a minute.** Under **Evidence & tests → Pinecone search**, select **Inspect the closed lift at Summit**. The first result directs your attention to an outage. Compare it with the ramp instruction, then choose **Try your own wording** and type `covered ramp beside the bakery`. The [offline experiment](docs/draft-trial.png) uses local word matching. The [saved searches](docs/station-search.png) show actual connector rankings.

The [Canadian checks](docs/canada.md) found zero false flags in seven official passages. These contained no numbered alternatives. A separate third-party archive example has two alternative elevator IDs and lacks direct agency verification.

[Try the voluntary six-notice pilot](https://saimanas2106.github.io/detour-loop/) · [How responses are handled](docs/volunteer.md). This separate exercise uses historical Boston examples and requires no login. This untimed feedback does not measure staff time or validate performance on new agencies.

## Can the reader distinguish a direction from a warning?

A closed lift can appear in the same sentence as the alternative. We measure whether the rules identify the lift a passenger is directed to use. Each distinct recommendation within a notice counts once. These numbers concern text extraction. Conflict timing, retrieval of draft sentences and changes in service are different questions.

| First run on previously unscored MBTA notices | Correct links | Extra | Missed | Precision | Recall | Previous release on the same notices |
|---|---:|---:|---:|---:|---:|---|
| [215 advisories with source IDs](docs/agency-evaluation.md) | 171 | 0 | 2 | 100% | 98.84% | Tied |
| [12 network notices without source IDs](docs/network-study.md) | 11 | 1 | 0 | 91.67% | 100% | Tied, below the 95% target |
| [57 full announcements without source IDs](docs/whole-study.md) | 16 | 0 | 0 | 100% | 100% | 88.89% precision at the same recall |

Each sample tested the reader frozen at that point. Corrections on the first two samples now recover both misses and remove the extra link. Those reruns use known examples. **The final gain involved familiar wording.** When we excluded repeated sentences of 20 letters or more, only 22 of 57 notices remained. Both versions found the same four links with no errors. AI-assisted labels await human review. The Sound Transit study above tests a different writing style.

## Try to break the loop

Run `python -B tools/verify.py` from the repository root. Open `artifacts/Detour-Loop.html` in a browser. No sign-in or cloud configuration is required. The review desk shows recorded Sprite decisions. **Test notices** lets you change a copy and run a new check in your browser.

1. Use **Quick tour** to play Maverick, then select **Test notices** and **Three lifts in a loop**. Notice the link from 403 back to 401.
2. Select **Try the edit** to replace the third instruction with “Do not use elevator 401.” The same number remains. The loop disappears and two other instructions still need checking.
3. Give 401 an unknown end. See which link moves into the uncertain group. Choose any of the 74 dated pairs from the archive and inspect the original label after making your own assessment.

[See the editable example](docs/test-notices.png).

## Revisit a mistake the reader learned to avoid

Open **Evidence & tests** and select **Explore the correction**. The first message locates a bell between two lifts. In a previous blind evaluation the reader treated both as directions. The revised version leaves both out. This simulation adds two invented outages so you can see why that matters.

Open **Review detected IDs** and select both links to recreate the previous error. Two flags appear while the original notice remains intact. Use **Export comparison** to save both readings and the exact edits locally. Changing a notice, time window or lift ID clears the manual decisions. The editor can restore recognized but suppressed IDs. If a number was missed entirely, the editor needs to inspect the source and edit a copy. Nothing publishes, updates the matcher or changes the historical record.

[See the recreated false alarm](docs/correction.png) · [See first results and limitations](docs/evidence.png)

</details>

## Test usefulness with a reviewer

Start with `artifacts/Blind-whole.html` for a 57-notice pilot, or use `artifacts/Blind-review.html` for 215 advisories. Both work offline with progress exports and no predictions. The [review guide](docs/human-review.md) explains how to score a solo pilot or collect two independent readings and resolve disagreements before scoring both versions. Keep individual responses private.

The verifier also builds `artifacts/Editor-check.html`. This [private exercise](docs/editor-trial.md) compares 8 unaided readings with 8 readings assisted by the frozen rules. A second form reverses which notices have suggestions. It measures the narrow task of locating other recommended lifts. We have no human performance results.

## Replay the private Sprite run

Run `python tools/replay.py` from this folder, then open `artifacts/Detour-Loop.html` in a browser. This self-contained file recreates all 20 recorded observations. It verifies the evidence against the saved decision digests and works offline. A private Fly Sprite used the Pinecone connector for 11 fresh searches, reused three saved results and skipped six observations without an eligible heading. [See the verification record](docs/verification.md).

![Recorded Maverick review showing conflicting lift references, source notices and flagged bulletin lines](docs/review-desk.png)

## Run locally

With Python 3.11 or newer, from this directory, run the following command. The demo has no external package, model, key or network requirement beyond localhost.

```sh
python app.py
```

Open [the review desk](http://127.0.0.1:8765/). Stop with Ctrl+C. A separate local database can be selected with `--state`. Review marks are stored in SQLite. Changing the source version reopens review. Pasted examples are not stored in the database or sent to a provider. Exporting a review includes the text being checked, so only use public examples.

### One minute in the desk

1. Open Maverick at 05:05 Boston time on February 6, 2026. Expand alerts 695483 and 695484. One points to lift 966, the other back to 965. Compare a sentence that names Lewis Courtyard with one that names a lift number.
2. Mark the version reviewed and advance to 08:00. The estimated windows have ended. The agent withholds a conclusion. Move to 10:15. Both revised messages now include the Wood Island shuttle wording. Travel back to 05:05 and check that later information disappears.
3. Select Wonderland. Two notices point to each other, yet both also mention 702. The other option stays visible and unverified. In Chinatown, the conflict concerns the exit instructions across stations.
4. Choose **Try your text** and enter “Use elevator 966. Ask about fares.” Check each sentence. Select **Export review** to inspect source versions and evidence offsets. The source text comes from the archive and the sample bulletin copy is invented.
5. The **Evidence & tests** tab compares the screening methods and records the limitations.

## Real data beyond the examples

Run `python app.py --batch` to process 20 historical observations across five watches without the browser. The [archive watch](docs/watch.md) additionally checks a local Parquet export for other stations or lifts. It finds relationships across stations before filtering and can remember source changes in a local state file. Downloading the large archive is optional. Only the archive tools require DuckDB.

## What was measured

| Study | Finding | Limit |
|---|---|---|
| [80 previously held-out messages](docs/language.md) | The third reader matched 63 messages exactly, found 50 of 55 recommendations and added 14. After correction the revised reader matched 80/80, found 55/55 and added none on the same set. | Independent AI-authored examples. Precision 78.1% missed our 95% target. Recall 90.9% met our 90% target. |
| [New York inventory](docs/external-sample.md) | All 33 links in 51 held-out records were identified. A format-aware literal check tied. | Equipment alternatives from the New York MTA stored locally. Possibly stale. No guarantee of accuracy, completeness or timeliness. No endorsement or travel guidance. |
| [60-minute forecast](docs/forecast.md) | Of 1,721 eligible alerts in January–November 2026, 23 changed wording. The context model ranked changes better than timing alone but flagged only three changes at the fixed threshold. | Experimental. Probability error was higher than timing alone. Never used to hold or release text or predict lift restoration. |
| [2025 challenge](docs/new-sample.md) | Found 33 of 33 labeled references plus two expired targets. A time-aware number search added one extra. | Corrected expiry handling subsequently matched all 42 pairs. |
| [2023 confirmation](docs/confirm-results.md) | A new set of 32 pairs yielded 24/25 references with zero extras, tying time-aware number search. | The missing instruction appeared only in a heading. A subsequent fix recovered it. |
| [First 40 editor searches](docs/search-quality.md) | On ten harder paraphrases, hybrid ranked a relevant sentence first eight times and full text seven. | Hybrid still suggested something for all 15 unsupported questions across both sets. |
| [2026 archive screen](docs/incidence.md) | 2,492 alerts. 159 met strict identity and timing filters. Five pairs had reciprocal references. Two also listed another option. | All five were early in 2026. None of the 571 alerts created from October 1 to December 27 had explicit ends. |
| [24 archived pairs](docs/sources.md) | 19 directed references flagged for review, zero extra flags. A time-aware numeric check tied this result. | All 19 were uncertain. Zero qualified as bounded conflicts. This deliberately selected sample cannot measure a population rate. |
| [22 synthetic draft sentences](docs/retrieval.md) | Number matching surfaced 6 of 12 labeled candidates. Adding curated place names surfaced 10. Both Pinecone variants tied the rules at 10. All methods left 10 controls untouched. | Same vocabulary as the development set. Two ambiguous references were missed. |
| [24 constructed checks](tests/test_scenarios.py) | 23 passed initially. An imperative after a negated clause was missed. After a scoped parser correction, all 24 pass. | These are regression checks. They do not measure operational reliability. |

The archive study is retrospective. The running agent only reads the latest revision visible by the selected time before evaluating its interval. An estimated end, a missing closure or a withdrawn notice is never proof an elevator works. A legacy active period may differ from actual disruption time. [GTFS guidance](https://gtfs.org/resources/mobilitydata-recommendations/gtfs-realtime-service-alerts/guidelines/)

## Verify

```sh
python -B tools/verify.py
```

The evaluators check the frozen language studies and real-notice results and refit the forecast from grouped counts. To score a local snapshot with the experimental model see [the forecast instructions](docs/forecast.md). Tests mock the external gateway. The DuckDB-specific check skips when that optional package is unavailable. For browser tests, install Playwright for Node and Chromium, then run `node tools/browser.cjs`. Set `CHROME_PATH` to an installed Chrome executable if needed. The test starts its own loopback server and temporary SQLite database.

To render a 76-second captioned walkthrough, run `node tools/film.cjs` with the same browser prerequisites and FFmpeg on the path or Python's `imageio-ffmpeg` package. This writes `artifacts/Detour-Loop.mp4`. The film uses the local desk and labels the private test results separately.

For an optional local preview with an existing film, run `python -B tools/showcase.py --with-film` and `node tools/check_showcase.cjs --with-film`. Open `artifacts/Detour-Loop-with-film.html`, choose **Open review desk**, then **76s tour**. This standalone file includes the movie, a text walkthrough, recorded ranks and local exercises. It has no dependency on the private Sprite. Building it does not deploy anything.

## Implementation

- [Standalone reader](notice_reader.py) scores individual mentions and checks for explicit prohibitions. Try `python -B tools/read_outage.py --model notice` with one passage on standard input. The advisory panel and the versioned desk serve separate purposes.
- [Engine](engine.py) selects time-visible revisions, identifies directed references and keeps possible overlaps separate. It detects cycles involving multiple lifts. It cannot infer arbitrary routes or distinguish every wording of a negation.
- [Browser checker](web/inspect.js) runs independently of the server on up to six edited notices. Its synthetic time windows represent editor-selected states. [Node checks](tools/check_lab.cjs) compare it against the three archived test sets. Both use the [same grammar](data/language.json). They agreed on the extracted IDs, purpose and original evidence spans across 553 language examples after accounting for UTF-16 offsets. Agreement does not validate accuracy.
- [Desk](desk.py) maintains reviews, version-specific acknowledgments and search evidence. [Gateway adapter](pinecone_gateway.py) ranks example sentences through the Fly Sprites 2 Pinecone connector. Search rank never establishes a closure. The query contains active public headings only. Example drafts are versioned separately from source notices.
- [Web app](app.py) serves a private desk with no external assets. The local mode is usable offline. Use the [connector guide](docs/connector.md) for private setup and the [verification record](docs/verification.md) for the actual test status.
- [Original plan](docs/plan.md) records the scope and evaluation split. Wonderland was added to development after the broader scan revealed a third option. It is excluded from the reserved evaluation.

Do not expose this single-user server as a shared writable public service. A public showcase needs an isolated, rate-limited demo with no write access to private decisions.
