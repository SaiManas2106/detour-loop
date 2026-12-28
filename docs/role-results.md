# Would the editor catch a missing exit?

In **Impact → Check an omitted exit**, compare three drafts with a March 2026 [City of Sapporo bulletin, printed page 21](https://www.city.sapporo.jp/documents/213902/202603_16-22.pdf#page=3). During a temporary closure at Nishi 18-chome, the lift near exit 1 was unavailable. The bulletin directed readers to lifts near exits 4 or 6. The indexed summary omitted 6. We checked the original vertical text and used both numbers.

![The source names two exits. The draft mentions only exit 4, and the desk flags exit 6.](exit-comparison.png)

| Invented English draft | What the editor sees |
|---|---|
| Only exit 4 | Exit 6 was omitted. |
| Exits 4 and 1 | Exit 6 is missing and exit 1 is absent from the source directions. |
| Exits 4 and 6 | The exit numbers agree. The editor still checks the wording. |

The actual business task is to catch information lost between an original advisory and a short bulletin. The system compares the access points in a direction, keeping them separate from elevator IDs. The three drafts illustrate the mechanism. They are not three independent incidents or a measurement of hours saved. A fair pilot would compare time to a correct edit, missed omissions and unnecessary interventions on unseen drafts, using the [editor exercise](editor-trial.md).

## How to try a new comparison

Start the local desk with `python -B app.py` and open **Test notices → Inspect one notice with the local AI**. Select **Check two exit numbers**, enter a draft that names just exit 2 and choose **Check wording**. The inspector should flag the missing exit 9. Try **Map labels for one exit** to see two printed candidates, neither promoted to a direct instruction. The portable desk uses saved examples. New text stays on the loopback server and is not saved by the inspector.

The inspector expects one station notice at a time. It compares recognized numbered exits. Route directions, full translations and station accessibility need separate checks. Ambiguous text, unrecognized alternatives, diagrams without text and changes in opening hours still need a human check. It cannot verify current equipment status.

## What happened on new data?

**95% precision on unseen transit operators remains unproven.** We examined 20 additional public passages from 17 publishers or operators. The strict rail subset contains 11 lift advisories from eight operators. Five of those notices direct readers to another lift by location or role. None specifies the alternative by an explicit equipment ID. The remaining records cover municipalities, a shared station, a related operator, an airport and buildings. We did not add these to the earlier [91.7% precision, 100% recall result](context-results.md). A batch with no positive equipment IDs cannot establish either metric.

We kept three outcomes separate. An **ID** is a recommended lift identified directly in the text. A **description** is a passage directing people to use a lift by location or role. A **map lead** is a matching printed label that an editor can investigate. Description scoring checks for the presence of a highlight, not the completeness of its wording. Each text was read in Japanese. No translation or agency name was passed to the classifier.

| Locked samples | What the first test found | What changed on known retest |
|---|---|---|
| [Eight development passages](../data/location-probe.json) | [Original reader](../data/location-probe-first.json) added two IDs and found 0 of 3 descriptions. | Removed both extras and found 3 of 3 descriptions. Two map labels surfaced separately. |
| [Eight later passages](../data/location-holdout.json) | [First revision](../data/role-results.json) found 2 of 6 descriptions. It read West 8 as equipment 8 in a pedestrian facility. | [Retest](../data/role-retest.json) found 6 of 6 descriptions and removed that extra ID. |
| [Four further passages](../data/location-verify.json) | [Next revision](../data/location-verify-first.json) found 2 of 2 descriptions and missed all three alternatives in one building notice. The new rail notice was a control. | [Retest](../data/location-verify-retest.json) recovered the three equipment references. No additional description or ID errors in this batch. |

The four strictly new rail notices in the second round came from three operators. All four had correct empty ID sets. The first revision flagged just **one of three** descriptive directions in those four notices. The fourth was a control. The retest found all three. JR East supplied one further control after that repair. The other sources belong to different tasks. The final rerun across all 20 found all 11 descriptive passages. This is a regression result after inspecting the errors.

## Where the reader failed

- **Quantity and maintenance.** [Shinano Railway](https://www.shinanorailway.co.jp/news/2025/07/9969.php) described one affected lift and directed passengers to a lift on the former station building side. The original model read the count as lift 1. The revised inspector also points out the later repair wording. The [Nagoya renewal schedule](https://www.kotsu.city.nagoya.jp/rp/subway/TRP0005633.htm) listed asset 2 for work. The original reader treated it as a recommendation.
- **Directions without IDs.** [Tokyo Monorail](https://www.tokyo-monorail.co.jp/news/pdf/press_20231214.pdf) named the south entrance during a north entrance lift shutdown. A [second notice](https://www.tokyo-monorail.co.jp/pdf/haneda1_elevator-caution.pdf) described alternating work. [JR Hokkaido](https://www.jrhokkaido.co.jp/CM/Info/press/pdf/20261116_KO_soen_EV.pdf) suggested a transfer at Sapporo during work at Soen. [Hokuso Railway](https://www.hokuso-railway.co.jp/topics/detail/76787) described a different assistance method.
- **Confusable labels.** [Tenjin underground mall](https://www.tenchika.com/up/topics/9155614e3cacbc2c63e4423621f869317f77a01a.pdf) distinguished East 8 and West 8. Dropping the side made the two places look identical. In [Fujisawa's city bulletin](https://www.city.fujisawa.kanagawa.jp/kouhou/khf211225/1225-03.pdf), the instruction refers to the north side and the diagram prints two numbered labels there. We transcribed the diagram's labels by hand. The reader links matching text only and performs no image recognition.
- **Abbreviated units.** A [Nadia Park facilities notice](https://www.bunka758.or.jp/news/seishonen/files/pdf/e5b0272f056d640793054acfa35429f47373ec3d.pdf) named KE-2, K5 and K6 with a shared unit marker. The reader now supplies those mentions to the classifier only when a nearby lift reference and an explicit request support that interpretation. The record preserves literal spelling even where the comparison key omits a hyphen. This is a building example outside the transit benchmark.

## What guards against overfitting?

[Protocol](operator-holdout.md) · [Baseline](https://github.com/SaiManas2106/detour-loop/commit/fd564d2) · [First freeze](https://github.com/SaiManas2106/detour-loop/commit/531fc71) · [Second freeze](https://github.com/SaiManas2106/detour-loop/commit/aa258bb) · [Unit-list repair](https://github.com/SaiManas2106/detour-loop/commit/f107d7b)

- **No new fitting on real text.** The classifier weights and decision threshold stayed fixed. Changes affect candidate detection, source roles, location comparisons and evidence highlighting. Rules can still overfit wording. We froze each reader and locked the next labels before predicting. First results are retained. The labels were AI-assisted and have no independent human adjudication.
- **Keep operators apart.** The local audit checks normalized text, publisher names and source hosts against the earlier capture sets. Related companies and joint stations are separated manually. Three Tama Monorail notices share a family. Keeping only the first leaves four strict development cases, with the same two initial extras. No additional template was repeated within the four strict later rail cases. Two of those four nevertheless come from one station. See the [per-source and template scores](../data/role-results.json).
- **Check for lost links.** The release preserved all 211 expected links on 249 earlier passages and all 48 on 72 warning cases. The earlier Boston and New York results, including the two known mismatches, stayed unchanged. Earlier correct links cannot be traded for a higher precision figure on these checks.
- **Swap roles and numbers.** The [126 fictional cases](../tools/role_stress.py) improved from 90 exact results to 126. They were available during development. A [separate check after the repair](../data/id-swaps.json) changed only eligible numeric target mentions in familiar text. Two fixed digit permutations produced 116 variants of 65 passages. Both readers preserved 185 of 185 links with no extras. Of 498 possible transformations, 252 lacked positive links, 108 had nonnumeric targets and 22 would have caused number collisions. This checks sensitivity to numbers under familiar wording. It cannot show transfer to unseen phrasing.

## Reproduction

Run `python -B tools/verify.py` for the public checks. Use `python -B tools/read_outage.py --model location` with a notice on standard input to see IDs, source spans, warnings, update cues, places and map candidates. The portable replay can be regenerated with `python -B tools/replay.py`.

Public records include labels, source links, content digests and predictions. Original texts and downloaded PDFs stay local. We selected relevant advisory sections, joined line wraps and transcribed visual labels when needed. The Sapporo and Kumatori passages were checked against the printed pages. With the original capture folders, add `--captures` to `tools/role_audit.py`, `tools/role_retest.py` and `tools/identifier_audit.py` to regenerate the underlying readings offline. Public verification without those folders checks stored outcomes, runs the synthetic cases and recomputes the included Boston and New York comparisons.
