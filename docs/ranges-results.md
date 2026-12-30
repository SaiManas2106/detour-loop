# When a lift number is only part of the instruction

[Plan](ranges-plan.md) · [First sources](ranges-sources.md) · [Later sources](assignments-sources.md) · [Private review procedure](field-panel.md)

**Two first readings preserved referral recall. Neither improved the number of cases caught.** On the later Norwegian sample the new reader highlighted an additional access barrier in a passage already held. On the later Japanese sample it found two lift numbers while missing who should use them. A person still has to read the original. No new transit agency in either sample explicitly directed riders to a numbered substitute during an outage. **95% precision at unchanged recall on unseen transit agencies remains unverified.**

## What the editor can see

Try this fictional notice in the local reader.

```text
エレベーター④号機～⑫号機は停止します。⑦号機をご利用ください。
```

The first sentence restricts lifts 4 through 12. The second directs passengers to 7. The reader retains the range as written and flags the direction for review. Try a draft naming 7 as well. The comparison checks whether the number falls inside the interval without manufacturing nine separate asset records or declaring any lift operational. Numbered bullets, dates, floors, cancelled work and freight instructions have separate tests. In a rotating schedule the dates still need human review.

## First reading on 26 new publishers

[Reader frozen at 1d39dca](https://github.com/SaiManas2106/detour-loop/commit/1d39dca) · [References registered at 499c2d8](https://github.com/SaiManas2106/detour-loop/commit/499c2d8) · [Preserved observations](../data/assistance-ranges-results.json)

| Measure | Previous | Range reader |
|---|---:|---:|
| Norwegian access instructions reaching the editor | 12/12 | 12/12 |
| Holds among those 12 | 1 | 1 |
| Unnecessary Norwegian prompts on descriptions | 1/3 | 1/3 |
| Japanese conditions reaching the editor | 0/3 | 0/3 |
| Japanese closure IDs flagged | 2/7 | 2/7 |
| Incorrect passenger suggestions | 4 | 4 |
| Freight IDs classified | 1/5 | 1/5 |
| Warnings for numbered points on a German transit map | 0/16 | 0/16 |

Both readers found lift 12 alone in a Japanese building guide with two ranges. Both missed the grouping. The four incorrect suggestions came from a freight instruction and a rotating service schedule. Neither version read the 16 [Karlsruhe map markers](https://www.kvv.de/fileadmin/user_upload/UEbersicht_Sperrungen_Aufzuege.pdf) as closures. Those markers all belong to **one** authority notice. It tells riders to change entrances and supplies no numbered alternative. A separate [Red Cross hospital](https://www.yokohama.jrc.or.jp/news/5697/) restricted lift 4 to robots and directed patients to 1–3. Both missed it. Shared affiliation excludes it from this comparison.

## Follow-up test on 14 later direct publishers

[Revised reader frozen at a078173](https://github.com/SaiManas2106/detour-loop/commit/a078173) · [References registered at b541c84](https://github.com/SaiManas2106/detour-loop/commit/b541c84) · [Preserved observations](../data/assistance-assignments-results.json)

| Measure | Range reader | Revised reader |
|---|---:|---:|
| Norwegian access instructions reaching the editor | 7/7 | 7/7 |
| Holds and optional checks on those instructions | 2 and 5 | 2 and 5 |
| Unnecessary prompts on two Norwegian descriptions | 0 | 0 |
| Japanese conditions reaching the editor | 0/4 | 0/4 |
| Correct conditional lift IDs in one exhibitor guide | 2/2 | 2/2 |
| Incorrect passenger IDs across all 14 | 0 | 0 |
| Freight unit correctly excluded | 1/1 | 1/1 |

The [University of Oslo](https://www.uio.no/om/finn-fram/omrader/blindern/bl04/) provides an example of a meaningful difference within one hold. Both versions highlighted the platform lift to the gym. The revised reader also highlights the upper floor that wheelchair users cannot reach. That adds one excerpt to the evidence shown for an existing hold, with no change in referral count. Removing that issuer removes this improvement. The other recorded scores and prompts were unchanged. Dropping any one publisher leaves the change in correct single-period lift IDs and useful holds at zero.

The [exhibitor guide](https://cfajapan.org/wp-content/uploads/2022/08/3ee73b24868e1d1f66eaa542669b2c51-1.pdf#page=11) assigns different lifts according to arrival mode. Both versions found 3 and 8 but missed the conditions. Removing this publisher leaves no positive numbered instruction among the 14. The other Japanese misses concern a location-based direction, access via stairs and instructions for particular wards. A correct number without its audience can still mislead an editor.

One additional [Akasaka civic-centre reprint](https://expydoc.com/doc/8204965/%E8%B5%A4%E5%9D%82%E3%82%B3%E3%83%9F%E3%83%A5%E3%83%8B%E3%83%86%E3%82%A3%E3%83%BC%E3%81%B7%E3%82%89%E3%81%96-%E3%82%A8%E3%83%AC%E3%83%99%E3%83%BC%E3%82%BF%E3%83%BC%E5%8F%96%E3%82%8A%E6%9B%BF%E3%81%88%E5%B7%A5%E4%BA%8B%E3%81%AE) names lift 4 during work on lift 1. Both readers extracted 4, missed both affected endpoints and failed to hold the condition. Lift 4 is also due for work in a different phase. The [municipal archive](https://adeac.jp/viewitem/minato-city/viewer/viewer/91021690/data/91021690.pdf#page=8) corroborates the project and period only. The indexed excerpt supplied the direction and the mirror did not allow direct verification. Keep it outside the direct and single-period scores. The two possible repeat publishers are separate too. Both versions missed the two Chuo warnings and caught the clinic instruction.

## What improved in development

These are replays on material already seen. They explain the changes to the product. They cannot establish generalization.

- Across 219 earlier passages, useful holds rose from 94 to 104. Both versions referred 118 of 128 useful passages in total, with ten unnecessary optional checks and one false hold on 91 controls. No earlier correct hold, referral, passenger ID, warning or operating ID was lost. All three previously seen operator substitutions and both corresponding closure warnings were retained. On 1,114 older unlabelled texts the only measured change was two additional affected endpoints. These sets overlap.
- On the earlier 22-passage sections round, warnings for the printed ends of a Japanese range went from 0/2 to 2/2 and operating circled units from 0/2 to 2/2. Each improvement depends on a single source. Norwegian holds rose from 4/14 to 14/14. Dropping one publisher leaves nine or ten additional holds.
- On the now familiar 26-publisher set, Japanese closure warnings rose from 2/7 to 7/7 across three notices. The reader separated all five freight IDs and removed the four false suggestions. Norwegian holds rose from 1/12 to 10/12. Two optional checks and the one unnecessary prompt remain. Across all languages, useful referrals rose from 12/15 to 15/15. The German map remained unread.
- The standalone ID score on that set fell from 1/3 to 0/3. Lift 12 now appears in a direction for the full group 9–12, never as an isolated recommendation. The narrower group 11–12 is marked available, but its later indirect direction for diners is still missing. A paired guard checks that withdrawn correct numbers remain visible in a passenger group. It does not award them standalone credit. The separate hospital replay now preserves 1–3 as a group and flags 4.

## How to check the evidence

The rules use the original text, with no publisher names or source keys in recognition. Model weights stayed fixed. Public data includes links, fingerprints, AI-assisted reference labels, offsets and paired results. No human answers are included. These small, deliberately selected samples do not estimate population accuracy, time savings or operational safety.

```sh
python -B tools/ranges_check.py
python -B tools/assignments_check.py
python -B tools/transfer_summary.py
python -B -m unittest tests.test_numbered_ranges tests.test_lift_context
```

With the original local captures, add `--captures artifacts` to either first-reading command to check that the parsed observations match the saved records exactly. Run `python -B tools/ranges_check.py --captures artifacts --development` for the first replay and `python -B tools/context_replay.py --captures artifacts` for the revised reader. The private form now accepts 245 versions in 13 languages. Readers can identify both roles on different dates. The single-period comparison excludes overlapping roles.

The next evaluation needs direct operator outages, separate dates for each role, and human decisions on who can use a lift. Newly found material must stay out of rule development until the results are recorded.
