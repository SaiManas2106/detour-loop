# Which lift can an editor name for passengers?

[Later tests of freight, access conditions and places](layout.md) include both the improvements on this material and the failures on two subsequent batches.

**The grouped reader found eight of twelve requested passenger IDs on the final 16 previously unseen passages. The original found five.** Neither made an extra recommendation there. All eight correct suggestions came from ordinary directions. We still cannot estimate precision on unseen transit outages naming a replacement.

## Try it in under a minute

Open **Test notices → Inspect one notice with the local AI → Passenger, staff or freight?** The example is fictional. A single notice mentions four lifts.

| Draft choice | What the editor can see |
|---|---|
| Use the staff lift | The draft names 21. The source gives that instruction to staff. |
| Use the delivery lift | The draft names 31. The source mentions it for moving supplies. |
| Omit the escort | 04 is the passenger ID, but the escort condition disappeared. |
| Keep the staff escort | The editor can check the original qualification and decide what to publish. |

<img src="passenger-mobile.png" width="310" alt="The draft proposes lift 21. The editor sees the staff restriction, the passenger lift 04 and its escort condition.">

Then try **Shared lift numbers in Chinese**. A single equipment noun covers two choices. Compare a draft that names the closed lift, one that drops an option and one that keeps both. The highlights preserve the original digits.

The practical benefit is a more specific reason to check a draft. At the same precision on this small final sample, the editor receives two more complete lists. We have no measured time saving, approval rate or rider outcome. Hold the draft for source verification, even if the IDs match.

## What changed

We kept the learned weights and cutoffs fixed. Changes are in how the local reader interprets its evidence. It now distinguishes work instructions from an escort condition, handles shared labels and multiple writing systems, and keeps named access points separate from the next walking step. It can flag certain German closure headings without guessing that a neighbouring lift is a substitute.

The [controlled plan](passenger-plan.md) uses 46 authored patterns with four variations each. The revised reader found 88/88 passenger IDs with no extras, separated 32/32 freight and 32/32 staff IDs, held 28/28 conditions and located 24/24 places. These examples exercise specific behaviour. They cannot establish accuracy on new sources. All 180 previous controlled access readings retained their scores. The earlier Boston check retained 188 correct recommendations and 132 warnings.

## What happened on new text

We registered the [first 19 passages](passenger-followup.md), [second 15](contexts-followup.md) and [final 16](group-followup.md) before scoring their respective readers. Each row below compares the same passages at two versions. Scores count each recommended ID once per passage. A partial list can earn correct IDs and still be incomplete.

| First use of each sample | Correct | Extra | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| [First change](../data/assistance-passenger-results.json), 19 sources | 7 → 7 | 4 → 1 | 5 → 5 | 63.6% → 87.5% | 58.3% → 58.3% |
| [Second change](../data/assistance-contexts-results.json), 13 after excluding a prior and a related operator | 6 → 6 | 2 → 1 | 6 → 6 | 75% → 85.7% | 50% → 50% |
| [Final change](../data/assistance-groups-results.json), 16 sources | 7 → 8 | 0 → 0 | 5 → 4 | 100% → 100% | 58.3% → 66.7% |
| [Original reader](../data/assistance-groups-baseline.json) to final reader on those same 16 | 5 → 8 | 0 → 0 | 7 → 4 | 100% → 100% | 41.7% → 66.7% |

The second change on all 15 passages, including the two separate controls, gave 7 correct in both versions, two extras falling to one and six misses. The prior operator explicitly named a substitute. Its evidence format was corrected in the scorer as [documented here](contexts-followup.md). None of the three changes lost a correct ID on its paired sample. The final row reuses the third sample. Do not add these rows together.

**What 8/8 means.** Only five passages produced suggestions. Four of the six passages with passenger instructions had their full list recovered, up from two with the original reader. One Chinese hospital direction lost both IDs. Another kept only the last of three. An absence of false positives in eight suggestions cannot support a 95% reliability claim.

**The transit question is still open.** Six new direct transit sources passed the project screen across the three rounds. [Maryland](https://www.mta.maryland.gov/service-alerts/22504) and [Bonn](https://www.swb-busundbahn.de/aktuelle-meldungen/details/siegburg-bahnhof-bekommt-neue-aufzuege/) offered other options. [Ruhrbahn](https://www.ruhrbahn.de/essen/fahrplan/haltestellen/haltestelle/gracht) listed statuses. [Yokohama](https://www.city.yokohama.lg.jp/kotsu/sub/kouji/ev_esc.files/0196_20261207.pdf) identified a failed unit in a completed incident, [Turin](https://t.me/s/gttavvisi?before=10262) used a street side and [Kyoto](https://www.city.kyoto.lg.jp/kotsu/page/0000218070.html) described scheduled inspections. None named a numbered replacement. The readers invented no substitute in those six passages. Both precision and recall for that subset are undefined.

## Limits that matter in use

- In the last 16, the reader missed the Yokohama closure warning, all three exact locations and all six eligibility or timing checks. This includes a school pass exception and the street-side instruction in Turin. A reader can capture a lift number while missing when it applies.
- The final two Japanese freight tables produced no passenger suggestions. The reader also failed to label all seven units as freight. The last sample had no numbered staff-only instruction. Keep evaluating explicit restrictions separately from abstention.
- Previous mistakes are now development cases. Retesting the first batch found 12/12 passenger IDs, 2/2 staff IDs and 3/3 freight IDs. The second sample then gave 13/13 passenger IDs, three freight labels, three conditions, one place and one closure warning. These are regression results only.
- On 875 earlier archived texts, the first update added three passenger references and removed the mistaken waste-transport reference. The second changed none. The final change added only four explicit closure warnings. In a separate overlapping check of 580 records, one unnumbered contractor description moved intact to freight evidence. The other 579 readings remained unchanged.
- Text selection was targeted. Several examples use indexed excerpts, with one visual transcription in the last sample. The labels have one AI-assisted interpretation. Volunteer codes are separate from these labels and all reader inputs.

Next, prioritize additional operators that identify a replacement by number, tables where roles come from a heading, and directions where a place or user group separates the action from the ID. Freeze the next reader before collecting fresh examples. Keep a whole operator and its repeated templates together. A test of 95% precision needs substantially more independent positive evidence and a paired check that recall holds.

## Reproduce the checks

```text
python -B tools/passenger_check.py
python -B tools/passenger_check.py --fresh
python -B tools/contexts_check.py
python -B tools/contexts_check.py --fresh
python -B tools/group_check.py
python -B tools/group_check.py --fresh
```

Default commands run development checks. The `--fresh` commands rescore saved predictions against the registered source labels. Each public record includes links, hashes and positions. The local `--captures artifacts` option replays the original passages against both versions. The private text archive and volunteer replies are excluded from GitHub and the offline demo. The [full verification guide](verification.md) covers the other safeguards.
