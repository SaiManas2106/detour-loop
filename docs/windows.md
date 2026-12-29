# When the right lift number becomes wrong

**An editor reusing the original advice on December 23 would have named the lift the revised bulletin said was closing.** Both bulletins contained both numbers. A check for whether the number appeared anywhere would miss the problem.

| Source from Chang Jung Christian University | What an editor could infer from that version |
|---|---|
| [Original plan](https://dweb.cjcu.edu.tw/pcmd/news/19832) | For December 9–30, 2021, work on 5, use 6. For January 3–22, 2022, work on 6, use 5. |
| [Revised plan](https://dweb.cjcu.edu.tw/pcmd/news/20053?lang=zh-TW) | Work on 6 was brought forward to December 22. The direction changed to 5. |
| [Completion bulletin](https://dweb.cjcu.edu.tw/pcmd/news/20346) | The university later reported both back in service on January 7. Historical context only. Excluded from scoring. |

**December 22–30 spans nine calendar dates.** That is the overlap between conflicting instructions. It measures neither downtime nor riders affected. The comparison uses the documents' dates, selected by the reviewer. The software does not decide which bulletin is current.

In the [recorded comparisons](../data/assistance-windows-retest.json), proposing 6 against the first work period yields no affected-lift warning. Submit the same ID against the revision and the reader warns specifically about 6. The [earlier version](../data/assistance-windows-first.json) gave no specific warning on either. If the editor proposes 5 against the revision it produces no false closure warning. All dated instructions still need a human check.

## Try it at the desk

Open [the offline replay](../README.md#try-the-decision-in-one-minute). Choose **Test notices → Inspect one notice with the local AI → Alternating closure dates**. Trace 07, then 19. Each appears once in each role. Check the highlighted numbers against the original dates. This invented example uses different IDs and dates. The portable copy contains the saved reading. The local Python desk can read a new notice.

![Mobile example showing 07 affected in the first period and suggested in the second, with both source passages highlighted](periods-mobile.png)

## What changed in the reader?

A narrow rule requires a dated work clause, two explicit numbered lifts and a substitution cue. It keeps both role spans beside their dates. Separate Japanese maintenance rows need their own suspension statement. The reader does not treat an escalator diversion as an elevator recommendation. There was no change to the model weights or threshold. Neither publisher names nor expected answers go to the reader.

The [six-passage plan](windows-plan.md) was locked before the initial run. The same passages informed the fix. Each correct link is a distinct (passage, recommended ID) pair.

| Measure on the same passages | Before | Retest |
|---|---:|---:|
| Recommended links found | 1/4 | 4/4 |
| Extra recommended IDs | 0 | 0 |
| Specific warnings for affected lifts, entire passages | 0/4 | 2/4 |
| Incorrect warnings on recommendations | 0 | 0 |
| Correct dated pairs within the two campus bulletins | 0/3 | 3/3 |
| Specific warnings on those three clauses read separately | 0/3 | 3/3 |

Three of the four links come from **one university project**. The fourth is a [press report about an escalator in a pedestrian passage](https://n.yam.com/Article/20120413380575) naming lift 10. The extra clause checks reuse the same material. The [New Chitose schedule](https://www.hokkaido-airports.com/ja/new-chitose/info/assets/docs/info-20261109.pdf) contributed a warning for elevator 5. The reader missed the two units written together as `1.2` in a [school notice](https://www.ykvs.ntpc.edu.tw/p/406-1000-13071%2Cr180.php). The interpretation of that punctuation has not been independently reviewed.

## How well did it transfer?

This section preserves the original measurements. A [later conditional instruction check](qualifiers.md) retested the same material and reported a separate follow-up.

After the change we [locked four more sources](revision-plan.md) before prediction. [Both versions produced the same readings](../data/assistance-revision-results.json). The follow-up was kept out of the fix. All labels were AI-assisted and lack independent human adjudication.

| Source | Result on the follow-up |
|---|---|
| [Stuttgart VVS](https://www.vvs.de/verbindungen-und-mobilitaet/aktuelle-meldungen/aufzugsstoerungen) | All ten outage entries from this transit association had no numbered alternatives. Neither reader invented a lift ID or confused a track number with an affected lift. One list with related templates. |
| [Westmount Place](https://www.westmountplacecalgary.org/category/policiesandprocedures/) | Both permitted IDs, 1 and 2, were found. **The condition was lost.** The ID check did not require a hold. Those directions apply to bulky items if the freight lift is unavailable. |
| [ChristianaCare](https://news.christianacare.org/2017/07/project-will-expand-wilmington-hospital-employee-parking-garage/) | Both readers missed the stated availability of 2 and restriction on 1. The source describes availability for certain floors without an instruction to use 2. |
| [Chinese Culture University](https://ap2.pccu.edu.tw/post/content?NO=202591811318241&language=) | Neither language version produced an invented replacement. Both missed closure warnings for 3 and 4. One bilingual bulletin, two affected lifts. |

**The 95% target for unfamiliar transit operators is unverified.** This round added no first-party passenger elevator outage naming a numbered replacement at a new transit operator. There is no positive denominator for that estimate. Do not count the campus, association, freight or press cases toward it. A correct number can still accompany an incorrect instruction.

We also compared 828 distinct earlier inputs from 102 local archive files. All prediction fields stayed unchanged, so previous correct answers and previous errors were preserved. This checks for observed regressions. It cannot establish recall on a new operator.

## Recheck the counts

```text
python -B tools/window_check.py
python -B tools/window_check.py --current
python -B tools/window_check.py --confirmation
```

These commands audit [labels and fingerprints](../data/assistance-windows.json), role assignments, warnings and follow-up groups from public records. To regenerate the predictions with matching local captures, add `--captures artifacts`. Add `--history artifacts` on the research machine to repeat the historical comparison. Full passages and private files are excluded from the repository.
