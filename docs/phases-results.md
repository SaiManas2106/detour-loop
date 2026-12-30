# Which elevator works for this part of the notice?

[First plan](phases-plan.md) · [First sources](phases-sources.md) · [Follow-up plan](rotation-plan.md) · [Follow-up sources](staggered-sources.md)

A bulletin can name both lifts correctly and still send a reader to the wrong one on Monday. Detour Loop checks an editor's draft against the **printed dates, closed car and directed alternative together**. It leaves the decision with the editor.

**What transferred to new sources?** On the second comparison, seven additional Japanese restrictions reached review. All seven came from facilities. The reader missed all three transport conditions and all seven affected IDs. Neither comparison found an unseen transit agency directing riders to a numbered substitute. **The 95% precision goal at preserved recall remains unverified.**

## Try a date swap

Use this fictional example in the local notice editor. The first line is the original. The second is the proposed draft.

```text
エレベーター０３号機は６月１日～８日運転停止、１１号機をご利用ください。エレベーター１１号機は６月９日～１５日運転停止、０３号機をご利用ください。
エレベーター０３号機は６月９日～１５日運転停止、１１号機をご利用ください。エレベーター１１号機は６月１日～８日運転停止、０３号機をご利用ください。
```

| June | Printed direction | Draft direction |
|---|---|---|
| 1–8 | 03 closed, use 11 | 11 closed, use 03 |
| 9–15 | 11 closed, use 03 | 03 closed, use 11 |

Both texts contain 03 and 11. The desk says **Hold the draft · check the dates**. The comparison finds two missing assignments and two additions. Selecting 11 shows both roles. Reordering the sentences without changing the dates produces no date discrepancy. If both periods include June 8, the desk also asks the editor to check the overlap.

The check compares explicit written assignments, including duplicates. A unique matching schedule can supply a printed date. An undated instruction remains undated. Missing or ambiguous context can leave the assignment unresolved. Wording changes such as two date formats can also trigger a review. The separate overlap check covers comparable complete day labels. It does not resolve hours, overnight exceptions, mixed calendars or live status.

## Two first readings

Each comparison has its own starting version. They cannot be combined into one accuracy score. Labels are project judgments. A hold counts as useful here when a passage needing access review receives a condition hold. This does not certify every reason, date or ID.

| First reading | Previous | Revised |
|---|---:|---:|
| Nine primary publishers, conditions held | 1/8 | 1/8 |
| Affected IDs flagged | 1/7 | 1/7 |
| Unnecessary holds | 0/1 | 0/1 |
| Fourteen later publishers, conditions held | 0/11 | 7/11 |
| Affected IDs flagged | 0/7 | 0/7 |
| Unnecessary holds | 0/3 | 0/3 |
| Incorrect passenger IDs suggested in the later test | 1 | 1 |

**First comparison.** [Frozen implementation](https://github.com/SaiManas2106/detour-loop/commit/fa65a37) · [Registered labels](https://github.com/SaiManas2106/detour-loop/commit/ec81d02) · [Readings](../data/assistance-phases-results.json) · [Phase links](../data/assistance-phases-pairs.json)

Both readers held the [Fukaya station notice](https://www.city.fukaya.saitama.jp/material/files/group/3/201810_06_09.pdf#page=1) and flagged car 4 at Yumeria. Counting a bicycle-only restriction as a passenger outage would change ID recall to 1/8. Neither invented a phase assignment. There were no explicit numbered pairs to recover. Two additional sources with possible shared affiliations were excluded. Both readers missed their access instructions and the ordinary numbered direction in one of them.

**Second comparison.** [Frozen revision](https://github.com/SaiManas2106/detour-loop/commit/433c093) · [Registered labels](https://github.com/SaiManas2106/detour-loop/commit/1e2e61f) · [Readings](../data/assistance-staggered-results.json)

- The new holds include timed simultaneous stops at [Kariyushi](https://kariyushi-oceanspa.jp/news/2026/03/news-5532/) and a hospital inspection leaving only the [bed transfer lift](https://h-g-c.jp/blog/notice-regarding-electrical-equipment-inspection/). At Kariyushi the reader marked the simultaneous interruptions but missed all four numbered cars. It also missed both cars at NADIO and C at the bus terminal.
- [Chiba Mirai Kanko Bus](https://www.chibamirai.com/?mobile=1) identifies the affected lift by letter and its alternative by location. The zero in the landmark is irrelevant. The [island bus stop detour](https://www.jb-honshi.co.jp/corp_index/news/pdf/2026/260415news-1.pdf#page=1) has a nightly exclusion. The [ferry guidance](https://www.sadokisen.co.jp/user-guide/special-assistance/) depends on the vessel and how passengers board. Both readers missed all three conditions. The airport and ferry measurement controls triggered no condition holds.
- Both readers misread a section heading in the [Nihonmatsu City Council notice](https://www.city.nihonmatsu.lg.jp/gikai/info/page014608.html) as passenger lift 2. The revision holds the passage even if the draft repeats that number. This remains a false recommendation.
- Removing any one publisher leaves six or seven additional useful holds. Removing all four basic capacity notices leaves a change from 0/7 to 3/7. If an editor classifies those four as informational instead, the revision makes four unnecessary holds on seven controls. No case lost a correct referral. The previous comparison version found zero of these eleven conditions, so the absence of losses here is a weak test of recall.

## Development and stability

These later checks reuse known passages. They cannot replace first readings.

| Development comparison | Referred, including optional prompts | False holds | Unnecessary optional prompts |
|---|---:|---:|---:|
| First revision on 263 earlier passages | 142 → 148 of 158 | 1 → 1 of 105 | 11 → 11 |
| Second revision on 274 earlier passages | 149 → 157 of 168 | 1 → 3 of 106 | 11 → 11 |

- Neither revision lost a previously correct referral or tracked equipment decision on its development set. The earlier three operator substitution examples retained all three recommended IDs and both available closure warnings. The local model weights stayed fixed. Changes were confined to the reader and comparison logic.
- The first revision recovered four earlier Japanese conditions and linked the previously seen Akasaka direction from lift 1 to 4 without inventing a date. On the first nine primary passages, now reused for development, the second revision raised condition holds from 1/8 to 7/8 and affected IDs from 1/7 to 5/7. The [hotel notice](https://www.itoenhotel.com/atami_kinjokan/news/detail/1693/) warranted review, but either of two cars operating does not establish a per-car schedule.
- Two earlier notices describing limited or simultaneous service gained holds despite their historical control labels. Those labels were preserved. A count alone must never establish which car is down. Six failing regression combinations exposed that error in an intermediate revision. The correction requires explicit succession and passed the original tests.
- On 1,114 unlabelled earlier texts, the first revision added six condition excerpts. The follow-up left the monitored fields unchanged. This measures stability only. The separate 120 generated date swaps all triggered the intended discrepancy with both revisions. There are 30 ordered pairs, two date separators and two clause boundaries. They share one construction.

## Reproduce the checks

```sh
python -B tools/phases_check.py
python -B tools/rotation_check.py
python -B tools/transfer_summary.py
```

The public commands recompute the generated tests and summarize the original observations. To rerun both readers locally where the private captures exist, add `--captures artifacts --development` to each of the first two commands. They check the original readings before doing development comparisons. [Independent review](field-panel.md) remains separate. These checks do not measure time saved, safe passenger routing or independent human agreement.
