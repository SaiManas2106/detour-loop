# Which restrictions survived a second change of publisher?

[Plan](banks-results.md#next-comparison-specified-before-further-development) · [Reader frozen before collection](https://github.com/SaiManas2106/detour-loop/commit/61df7e2) · [References registered before scoring](https://github.com/SaiManas2106/detour-loop/commit/42fc809) · [Original sources](sections-sources.md) · [Preserved readings](../data/assistance-sections-results.json)

**One new Norwegian boarding restriction moved from an optional prompt to a hold. All 14 useful Norwegian passages still reached the editor.** The Japanese range and circled operating units remain unresolved. The latest transit notice names an entrance and no numbered replacement lift. The target of 95% precision at unchanged recall on new transit agencies remains unverified.

## What reached an editor on the 22 later passages?

| Decision or extraction | Previous | Follow-up |
|---|---:|---:|
| Norwegian transport instructions referred | 3/3 | 3/3 |
| Norwegian venue instructions referred | 11/11 | 11/11 |
| Holds on those 14 instructions | 3 | 4 |
| Optional checks on those 14 instructions | 11 | 10 |
| Unnecessary referrals on Norwegian inventory descriptions | 0/3 | 0/3 |
| Japanese warnings on printed range endpoints | 0/2 | 0/2 |
| Explicitly operating units recognised | 0/2 | 0/2 |
| Freight units classified | 0/1 | 0/1 |
| Unwarranted passenger IDs, all 22 | 0 | 0 |

[Museum Nord](https://www.museumnord.no/utstilling/praktisk-informasjon/) states a boarding restriction. The earlier prompt left the editor to interpret the wording. The follow-up places the original restriction on hold. Removing this publisher leaves no increase in holds. There is no change in total review volume or the number of useful passages referred. Neither a prompt nor a hold proves that every instruction was understood. The ten remaining optional checks still depend on editorial attention. No labour saving has been measured.

The Japanese hospital notices use a [range of unit numbers](https://tonan.kkr.or.jp/news/post_42.html) and [circled numbers for operating cars](https://reimeikyou.jp/hsc/archives/3865). No individual warnings or operating IDs were produced. The range is one failed notice and two missed printed endpoints. No intermediate unit was inferred. The latest sample contains no comparable explicit list of individual shutdowns. The [Macao operator](https://www.mlm.com.mo/tc/news_detail/article/lofphr4f.html) identifies the affected entrance. The reader did not turn the letter into a lift number. Performance on a direct numbered replacement remains unmeasured.

## What changed on previously inspected data?

The [first comparison](banks-results.md) is preserved. After seeing those failures, a separate local reader linked shutdown headings to complete unit lists and checked the number of dated windows against labelled columns. It also checked Norwegian instructions for physical access, boarding restrictions and limits. It uses no agency names and the model weights stayed fixed.

| Development replay | Before follow-up | Follow-up |
|---|---:|---:|
| Japanese warnings on the preceding three closure notices | 2/20 | 20/20 |
| Complete closure lists on those notices | 1/3 | 3/3 |
| Norwegian holds on the preceding nine useful passages | 2/9 | 9/9 |
| Useful referrals across 197 earlier passages | 102/114 | 104/114 |
| Unnecessary referrals across 83 controls | 11 | 11 |

Sixteen warnings come from one hospital list. The two others recovered by the follow-up come from a flattened assembly building schedule. The reader still misses the visitor direction and the disputed availability statement in that earlier packet. The Korean pet qualification and false hold on car park directions also remain. None of these replays is a new validation set.

## Cumulative check against the [starting release](https://github.com/SaiManas2106/detour-loop/commit/aa7afd0)

This additional analysis was performed after the first readings. On the same 197 development passages, both updates together moved useful referrals from 100/114 to 104/114 and holds from 75 to 90. No earlier correct referral, hold, warning, passenger ID or operating ID was lost in the paired check. Unnecessary prompts stayed at ten and false holds at one. Three earlier operator examples kept three correct replacement IDs and both warning IDs. A separate stability check on 1,114 older texts found two additional condition spans and no removed IDs or condition spans. These sets overlap. Do not combine their counts.

On the 22 later passages the starting version reached the same 14 useful cases. The earlier update also marked a second instruction about early arrival in a Byscenen passage already held. The paired metric awards no extra case for this.

## Reproduction and limits

Run `python -B tools/sections_check.py` for the public first readings, and `python -B tools/transfer_summary.py` for results after dropping one issuer at a time. With the original ignored inputs, run `python -B tools/sections_check.py --captures artifacts --development --starting-release` to recheck the first readings and both development comparisons.

The [private review form](field-panel.md) contains a catalog of 204 eligible passages across 13 languages. Independent human evaluation is pending. The labels here are AI-assisted. The separate public English exercise does not adjudicate this multilingual test. The next evidence needed is a direct transit outage from another operator that explicitly names the replacement lift, plus a separate test of printed ranges and circled IDs.
