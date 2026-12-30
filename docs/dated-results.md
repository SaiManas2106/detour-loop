# Which improvements survived a change of publisher?

[Before development](works-results.md#next-comparison-specified-before-further-development) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/3ddc166) · [Source ledger](dated-sources.md) · [Reference registered before scoring](https://github.com/SaiManas2106/detour-loop/commit/f9f474d) · [Recorded readings](../data/assistance-dated-results.json)

**The full update removed two unnecessary checks and preserved all eight useful referrals in this Norwegian sample.** Japanese closure warnings improved, with two missed units. This follow-up covers 16 publishers first selected after the layout reader was frozen. No issuer in this packet recommended a numbered replacement lift during a transit outage. That leaves transit replacement precision and recall unmeasured.

## First reading on December 30, 2026

Each row uses the same passages for all versions. The planned comparison is between the middle and final columns. The first column is a secondary analysis added after looking at the results, using the [version at the beginning of this work](https://github.com/SaiManas2106/detour-loop/commit/44779c8) on the same passages. The [starting decisions](../data/assistance-dated-starting.json) are preserved separately.

| What an editor would see | Starting version | First update | Layout update |
|---|---:|---:|---:|
| Japanese closure IDs warned about | 0/6 | 2/6 | 4/6 |
| Extra closure IDs | 0 | 0 | 0 |
| Explicitly operating units recognised | 0/3 | 0/3 | 0/3 |
| Japanese passenger qualifications retained | 0/2 | 0/2 | 0/2 |
| Norwegian transport instructions put on hold | 2/4 | 2/4 | 3/4 |
| Norwegian venue instructions put on hold | 0/4 | 0/4 | 0/4 |
| Useful optional checks | 6 | 6 | 5 |
| Useful instructions reaching the editor | 8/8 | 8/8 | 8/8 |
| Unnecessary checks on descriptions | 2/3 | 0/3 | 0/3 |
| Total Norwegian passages referred | 10/11 | 8/11 | 8/11 |

An automatic hold preserves an instruction for inspection. An optional prompt highlights wording that may need a second look. Neither is editorial approval. Against the starting reader, the Norwegian queue shrank from ten items to eight and retained the same eight useful passages. This is a count of referrals on a targeted sample. It cannot establish minutes saved, adoption, or performance in live service.

## Can one publisher explain the improvement?

- **Full change.** Removing any one publisher leaves two to four additional Japanese warnings and one to two fewer unnecessary Norwegian checks. The two fewer checks were descriptions from Østfoldmuseene and Oslo World. There were no false holds and no useful referral was lost. This is the strongest evidence of transfer here, with only three Norwegian controls.
- **Last step alone.** The two additional warnings came from the centre run by Convention Linkage. Its client city appeared in an earlier round. Excluding that example, both readers identify two of four closure IDs. The only new hold was Dakota Norway's boarding requirement. Omitting that publisher removes the entire hold gain. The step added no new useful referrals.
- **Unresolved.** Osaka Castle's restrictions on two cars and access to upper floors were missed. The conference hall's three operating cars were not recognised as available. An operating car is not necessarily a substitute. Neither the escalator work nor numbered ranges produced a spurious recommendation. Norwegian venue guidance still depends on optional prompts. No passenger IDs were suggested anywhere in this group.

The readers use the same local weights. Changes affect how the software interprets the text and what it asks an editor to inspect. The later [prohibition safeguard](https://github.com/SaiManas2106/detour-loop/commit/63ef4bb) addressed a pre-existing regression test discovered during collection. Its recorded output on these 16 items matched the frozen candidate exactly. All labels are provisional, AI-assisted judgments. These are purposefully chosen examples. A larger, independently judged sample with different language patterns and true numbered transit alternatives is still needed.

## Retesting the earlier group

On the [first 19](works-results.md) the layout update lifted Japanese warnings from 1/8 to 8/8. It surfaced both visitor qualifications, kept all four visitor IDs and found the one operating car. Norwegian holds rose from two to five of six, with the remaining instruction still prompted. The two Korean passages still missed four affected IDs. These data informed development and retain their original first scores.

Across 160 earlier development passages, including related material, the whole update increased useful referrals from 78 to 84 of 93. Correct holds rose from 55 to 70 and unnecessary prompts fell from 13 to 10 on 67 controls. No previously captured positive or correct equipment ID was lost. The separate stability replay over 1,114 older texts found eight additional affected IDs and one additional condition span, with no passenger ID changes. It is not a labelled accuracy estimate.

## Reproduce the comparison

- Run `python -B tools/dated_check.py` for both comparisons and `python -B tools/transfer_summary.py` for the ten rounds. The public commands use the preserved predictions.
- On the study laptop, `python -B tools/dated_check.py --captures artifacts --development` reruns the local readers and verifies the recorded output and starting comparison.
- [Two independent readers](field-panel.md) can assess the archived passages without seeing the provisional labels, answer key or model output. Software checks of the review form are excluded from participant counts.
