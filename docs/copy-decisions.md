# Could an editor catch a reversed detour?

[Follow the next test on Boston notices, unchanged controls and six public feeds](feed-results.md).

**Open Impact → Try a draft check.** The [New Delhi Times reported](https://www.newdelhitimes.com/lift-no-02-at-haiderpur-badli-mor-metro-station-temporarily-unavailable/) that the advisory at Haiderpur Badli Mor named lift 02 as unavailable and directed passengers to 01. The invented draft repeats 02. A number search finds 02 in the original. The editor needs to know **which job that number did in the sentence**.

![The source names lift 01 as the alternative. The edited list has 02, the affected lift.](copy-decision.png)

Choose **Flag a change**, then try the two phases of a separate renewal project in Sapporo. These are historical examples. The desk stores no responses. A match checks the copied IDs only. It never certifies service, a route, or publication readiness.

## What the trial measures

We used [predeclared rules](copy-check-plan.md) to create four drafts per eligible passage. One retained all recommended numeric IDs. One dropped the first ID. One added a number absent from the source. One substituted the first other number found in the passage. This last number might name a date, an affected lift or a floor. A system had to say whether the list changed. Manual deferrals earned no credit.

| Decision method | Correct out of 36 | Missed changes | Unnecessary flags | Undecided |
|---|---:|---:|---:|---:|
| Flag everything | 27 | 0 | 9 | 0 |
| Check whether each draft number occurs anywhere | 18 | 18 | 0 | 0 |
| Earlier context reader | 26 | 0 | 2 | 8 |
| Reader at the start of this round | 22 | 0 | 2 | 12 |
| First repair, replayed on both groups | 31 | 0 | 1 | 4 |
| Latest repair, known retest | 36 | 0 | 0 | 0 |

**The gain over the starting version was 12 fewer deferrals and two fewer unnecessary flags.** No additional missed change became a correct flag. Deferrals are counted separately from misses. The reader already got all 284 checks on 71 eligible earlier passages right. That older result did not improve. Four earlier source conflicts still require review even when the editor copies the recommendations perfectly.

We evaluated **nine** of the 12 newly collected passages for these draft decisions. Two had no directly recommended ID. One used alphanumeric labels. The nine cover one reported metro disruption, seven facility outages or restrictions and a recurring timetable. The 36 checks share wording and labels. They are scripted comparisons, not 36 real editorial decisions. We measured no human effort, adoption, journey outcomes or staff savings. A fair [editor trial](editor-trial.md) would compare correct decisions and time to a correct edit with and without assistance.

## Evidence for other transit operators

**The 95% target on unseen transit operators remains open.** Earlier first readings remain at [22 correct, two extra and zero missed](context-results.md), or 91.7% precision and 100% recall, with positive links from Lyon alone. No new direct numbered alternative qualified for that series.

- **Delhi.** The reader correctly distinguished 01 and 02 on first exposure to this newspaper passage. We could verify the report, not the original operator notice. A [prior station directory study](operator-results.md) also exposed the project to Delhi Metro. Both reasons exclude this case.
- **Rotterdam Blaak.** Dutch rail infrastructure manager ProRail published a [replacement schedule](https://www.prorail.nl/nieuws/nieuwe-liften-station-rotterdam-blaak) followed by a [revised advisory](https://www.prorail.nl/nieuws/lift-1-op-station-rotterdam-blaak-klaar-nu-werkzaamheden-aan-lift-2). The second identifies lift 1 for tracks 1/2. Later it describes a return via those tracks and exiting by lift. The detour itself identifies the lift by location. Both direct ID sets are empty. The new reader can flag the shared track and lift as a separate review lead. It found that link on the known retest and none in the earlier schedule. A human must still verify the station and timing.

The [operator screen](../tools/operator_gate.py) checks publisher and operator names, aliases, earlier hosts and saved fingerprints across the project. It also flags a possible relationship between an earlier Mitsui-branded airport shuttle and the later office guide. A brand match alone cannot establish common operational control. We conservatively keep that guide separate. Different sites, dates, translations and templates cannot make a familiar operator new. Alias coverage is incomplete. A person still needs to check source ownership and whether the notice really names the alternative.

## First readings and repairs

The model received the original language, without publisher, station metadata or expected IDs. We preserved two rounds before making corrections. Labels are AI-assisted. They have no independent human sign-off.

| Material | Passages | First correct / extra / missed | Known retest |
|---|---:|---:|---:|
| Rail infrastructure, ProRail | 2 | 0 / 0 / 0 | 0 / 0 / 0 |
| Report about Delhi Metro | 1 | 1 / 0 / 0 | 1 / 0 / 0 |
| First facility group | 4 | 2 / 1 / 2 | 4 / 0 / 0 |
| Later facility group | 4 | 4 / 0 / 1 | 5 / 0 / 0 |
| Recurring building restriction | 1 | 1 / 0 / 1 | 2 / 0 / 0 |

**First group.** The [starting model](https://github.com/SaiManas2106/detour-loop/commit/6a33718) was already fixed. We locked [sources and labels](https://github.com/SaiManas2106/detour-loop/commit/2765324) before recording the [first outputs](https://github.com/SaiManas2106/detour-loop/commit/e4c9d48). The four facility passages yielded 66.7% precision and 50% recall. Keeping just the first passage per publisher and template yields one correct, zero extras and two missed. The small denominators matter.

| Source | First reading |
|---|---|
| [Twin-Line Hotel Yanbaru](https://twin-line-hotel-yanbaru.jp/post-1951/) | Missed 1 when the unit number appeared on a separate line after the affected equipment. |
| [Sapporo Ryokkakai](https://ryokkakai.net/緑ヶ丘療育園エレベーターリニューアル工事につ/) | Missed 1 in the first work phase. In the second, found 2 but also included 1, which located the other lift. The source also sets capacity conditions. |
| [CPBC, printed page 6, item 6](https://cpbc.org.hk/download/rundown/20221113.pdf#page=6) | Correctly found 1 under a restriction on particular floors. |

**Later group.** We [froze the first repair](https://github.com/SaiManas2106/detour-loop/commit/18365e4), then [locked additional sources](https://github.com/SaiManas2106/detour-loop/commit/6c01749) and [recorded its output](https://github.com/SaiManas2106/detour-loop/commit/184ab2f). On these four facility interruptions all three readers tied at 100% precision and 80% recall. The four templates were distinct. This sample did not demonstrate a gain over the older reader.

| Source | First reading |
|---|---|
| Université de Montréal, [Maximilien-Caron](https://di.umontreal.ca/les-avis-de-la-di/un-avis/news/detail/News/ascenseur-a4-hors-service-modifie-pavillon-maximilien-caron/) and [Roger-Gaudry](https://di.umontreal.ca/les-avis-de-la-di/un-avis/news/detail/News/mise-aux-normes-fermeture-de-lascenseur-9-et-de-lescalier-d-39-roger-gaudry-est/) | Found A1 and A2 during work on A4, then 8 during work on 9. |
| [Château Westmount](https://chateauwestmount.ca/fr/renovation-of-the-service-elevator/) | Found 1. This was an instruction for food service staff. |
| [Ewha Womans University](https://dsse.ewha.ac.kr/sse/notice/notice.do?articleNo=797213&mode=view) | Missed 2 during repairs to 1. |
| [Shinanobashi office guide, printed page 4](https://www.mitsui-building.com/kansai/shinano/pdf/shinanobashi4_5.pdf#page=1) | Found 7 and missed 8 in a peak-hours instruction. Scored separately from interruptions. |

The [second repair](https://github.com/SaiManas2106/detour-loop/commit/16115a0) adds a bounded unit reader and a small logistic score trained on 60 fictional instructions and controls. The number, organization and URL are excluded from its features. The supplement uses explicit request and veto rules too. These tests do not isolate the effect of the fitted weights. Both sets are now known. The corrected model still needs a fresh test on its target population.

## Overfitting checks and limits

- All 216 earlier links across 284 passages remained present, with no extras. The original 126 role contrasts and 116 ID substitutions passed.
- Two digit rotations per new passage preserved all 24 expected links over 24 variations. The test changes floors and dates as well as IDs. It exercises number dependence on the same sentences. It supplies no additional real-world observations.
- The independent operator target requires a first-party transit outage, an explicitly recommended lift ID, and an operator absent from earlier development and evaluation. Compare identical inputs and preserve every correct link. Undefined metrics stay undefined.
- The numeric list check ignores order, duplicates and the conditions attached to a direction. The location check assumes a single station and exact track identity. Multiple events, conflicting dates, silent restrictions, translations and maps require manual reading.

## Try it locally

Run `python -B app.py` and open **Test notices → Inspect one notice with the local AI → A switched lift number**. Enter `06`, then `02`, then `none` in the draft lift field and select **Check wording** each time. The local endpoint accepts simple IDs separated by commas and preserves leading zeros. Exit wording has its own field. The portable desk includes saved readings and the three interactive copy checks.

Run `python -B tools/copy_first.py`, `python -B tools/copy_audit.py` and `python -B tools/operator_gate.py`. The [decision records](../data/copy-decisions.json) store derived number sets and hashes. The public checkout reproduces decisions, model training and tests from those records. With the original local passages, add `--captures` to the first two commands to rerun inference. Originals stay outside Git. To inspect one new notice offline, pipe it to `python -B tools/read_outage.py --model copy`.

For future data, `python -B tools/operator_gate.py --batch path/to/labels.json` screens a local array of records with `id`, `agency` (publisher), `operator`, `url`, `group`, `expected`, `sha256` and `normalized`. Use `operator-outage` only after verifying the issuing operator and disruption type. Each fingerprint is a SHA-256 digest of UTF-8 text, first in the original form and then after the [shared normalization](../tools/role_audit.py). A candidate still requires review before scoring.
