# A correct lift number can still send the wrong person to it

The [next round](passengers.md) separates freight and staff instructions from passenger access. The results below preserve the earlier version.

A draft can keep both lift numbers and switch the instructions for the people who need assistance. It can also send passengers to a walking destination to look for a lift that is somewhere else. The desk puts the changed instruction next to the original and keeps it with an editor for review.

## Try two decisions

Open **Test notices → Inspect one notice with the local AI** in the [offline demo](../README.md#try-the-decision-in-one-minute). Both examples are fictional.

1. Choose **Same lifts, different passengers**. Lift ⑫ is assigned to people needing assistance. The draft directs them to ①. Compare the two rows, then reverse the order of the original instructions. A change of order alone does not trigger a switched-group warning.
2. Choose **Where is the alternative lift?** The notice closes 7-01 and 7-02, directs a passenger to the lift at platforms 4A to 4B, then says to walk to platform 6. Switch drafts to remove the condition or recommend a closed lift. [See the phone layout](access-mobile.png).

![Desk comparison of the two changed assignments, with the printed source visible beneath the warning](access-passengers.png)

## What changed in the local reader

The [new evidence rules](../access_evidence.py) preserve numeric segments, leading zeroes and source positions for circled numerals. The existing letter-prefix convention treats K-08 and K08 as the same key. If a local asset registry distinguishes these, verify the original label. A plural range is ambiguous. The reader does not expand it into individual lifts. A single ID entered by hand can use an ASCII hyphen.

The desk checks explicit audience headings against their assigned IDs, flags a lost condition when an identified lift or place stays in the draft and keeps a stated option separate from a passenger instruction. A place comparison uses the full matched phrase, ignoring case and whitespace. The screen highlights the exact source characters. A matching phrase cannot establish that the route is available. The model weights, training set and threshold did not change.

## First readings on new sources

The [plan](access-plan.md), [baseline](access-baseline.md) and [reader freeze](https://github.com/SaiManas2106/detour-loop/commit/f127bec) came before collecting the 15 passages from 14 publishers. [Selection notes and original URLs](access-followup.md) describe the checks for prior operators, hosts and repeated text. [Labels](https://github.com/SaiManas2106/detour-loop/commit/7d82411) preceded [scoring](../data/assistance-access-results.json). The first readings are retained, including all misses. No further tuning on this batch.

| Independent input group | Earlier reader | Revised reader |
|---|---|---|
| Two direct operator disruptions, [Fareham](https://www.southwesternrailway.com/plan-my-journey) and [Astrid](https://www.delijn.be/fr/content/toegankelijkheid-premetrostations-antwerpen/metrostation-astrid/) | No invented IDs | No invented IDs |
| One indexed rail disruption, three authority passages and two reposts | No invented IDs | No invented IDs |
| Five visitor guides, nine recommended IDs | 6 correct, 0 extra, 3 missed | 6 correct, 0 extra, 3 missed |
| One freight-only instruction | 1 extra passenger ID | 1 extra passenger ID |
| One station guide | No invented IDs | No invented IDs |
| Access conditions across four eligible passages | 0 of 4 | 2 of 4, no extra on 9 graded controls |
| Exact alternative locations across four passages | 0 of 4 | 1 of 4, 1 incomplete match |

**95% precision on unseen transit operators remains unproven.** Neither direct notice names a replacement or an affected unit. Precision and recall both lack a denominator. The five visitor guides have 6 of 6 predictions correct and 6 of 9 IDs found. Combining all 15 passages as a diagnostic gives **6/7 precision (85.7%) and 6/9 recall (66.7%)** for both versions. No previously correct recommendation disappeared. The new gains concern access conditions and places. This small, deliberately selected batch cannot estimate production performance.

- **Passenger use** needs checking. The [Tzu Chi construction notice](https://info.tcu.edu.tw/hot_news/news_2.asp?id=1150527014) names 6 for transporting waste. Both versions suggest it to passengers in error. Never publish from the ID list alone.
- **Access** was recognized in two reposted instructions. Both versions missed the audience in the [Glasgow station guide](https://www.avantiwestcoast.co.uk/travel-information/station-information/glasgow-central) and the registration requirement at [Gateway TS](https://eshop.1010.com.hk/en_HK/handsets-and-digital-device/4184791scol.html).
- **Location** was exact for Park Lane. Liverpool South Parkway lost the platform number after the direction. The partial result counts as an extra and a miss. The reader missed the landmark in Glasgow and the street-side description at [Henderson](https://at.govt.nz/bus-train-ferry/train-services/train-line-status).
- **Numbered recommendations** missed one ID in [Shinjuku](https://yotsubakai-shinjuku.com/access/) and two in [Seoul](https://theheartclinic.co.kr/sub/introduce/contact-us). No fresh direct outage with a compound equipment ID was available. Further testing needs independently labelled replacement IDs across operators and languages.

## Development evidence

| Same inputs | Before | After |
|---|---|---|
| 12 familiar passages, [replay](../data/assistance-access-retest.json) | 1/3 recommended, 1 extra | 3/3 recommended, 0 extra |
| Affected IDs on those passages | 3/7, 0 extra | 7/7, 0 extra |
| [Scripted condition deletions](../data/assistance-access-omissions.json) on four familiar passages | 2/4 specifically flagged | 4/4 specifically flagged |
| Unchanged copies of those four passages | 0 omission warnings | 0 omission warnings |
| 132 familiar Boston positives | 188/188 links and 132/132 warnings | 188/188 links and 132/132 warnings |
| 30 invented patterns, six rotations each | 30/60 recommendations, 6 extra, 12/54 affected IDs | 60/60 recommendations, 0 extra, 54/54 affected IDs |
| Same invented patterns | 0/42 conditions, 0/30 places, 0/6 availability statements | 42/42 conditions, 30/30 places, 6/6 availability statements |

Only 21 of 860 distinct archived inputs changed. Two recommendations and nine affected IDs were added. No affected IDs or condition spans disappeared. The only removed recommendation described future availability at [Dupont Street](https://publicstoragecanada.com/self-storage-toronto/914-dupont-street/). This is a regression check on overlapping archives. The count of 860 is not an independent trial count.

**Editorial value.** The measurable gain is two more specific warnings on four controlled omissions, with zero extra warnings on four unchanged copies. An editor can now see which restriction needs checking. Time saved, human accuracy, travel outcomes and financial savings remain unmeasured.

## Reproduce locally

```text
python -B tools/access_check.py
python -B tools/access_check.py --fresh
python -B tools/instruction_audit.py --current
```

These commands recompute the invented cases and Boston comparison and verify saved counts, source separation and earlier draft checks. On the research machine, add `--captures artifacts` to each access command to verify source hashes and rerun both readers. Add `--history artifacts` to the first to compare the 860 archived texts. Raw excerpts and participant responses stay outside the repository. No paid services are required.
