# Which decisions transferred to new publishers?

[Protocol](works-plan.md) · [Frozen candidate](https://github.com/SaiManas2106/detour-loop/commit/0312fa5) · [Passages](works-sources.md) · [Labels registered before scoring](https://github.com/SaiManas2106/detour-loop/commit/c130088) · [First readings](../data/assistance-works-results.json)

**The earlier gains did not repeat on these 19 fresh publishers.** Both readers made the same decisions on the measured tasks. This targeted comparison has provisional, AI-assisted labels. A useful optional check means that the reader highlighted wording an editor should inspect. It does not show that the model understood the condition.

| First reading on December 30, 2026 | Earlier reader | Candidate |
|---|---:|---:|
| Norwegian transport, automatic holds | 0/3 | 0/3 |
| Norwegian venues, automatic holds | 2/3 | 2/3 |
| Norwegian instructions reaching an editor, including prompts | 6/6 | 6/6 |
| Norwegian descriptions receiving unnecessary checks | 0/4 | 0/4 |
| Japanese visitor guidance, passenger IDs | 4/4 | 4/4 |
| Qualifiers preserved for these two visitor directions | 0/2 | 0/2 |
| Japanese building notices, closure IDs | 0/5 | 0/5 |
| Japanese pedestrian link, closure IDs | 1/3 | 1/3 |
| Japanese operating car identified separately | 0/1 | 0/1 |
| Korean metro table, IDs under restriction | 0/2 | 0/2 |
| Korean rail report, closure IDs | 0/2 | 0/2 |

Neither reader invented a lift recommendation or an additional closure. No previously captured positive was lost. All paired changes remain zero when dropping any one issuer. The four passenger IDs come from **two visitor guides**. There is no positive transit substitute here and no basis for a 95% precision claim. In particular, recognising all the numbers failed to preserve which approach or destination they applied to. Keep an editor in control.

The Norwegian venue holds were the concert hall and arena. The gallery entrance, coach, excursion and ferry passages needed an optional check. The only Japanese closure detected was the bridge extension for unit 5. Dated lists, changes of line, short titles and units separated from verbs remain important limitations. A bare work schedule must not automatically imply a shutdown.

## Earlier examples used for development

Across nine earlier packets, including related material, 72 of 85 useful passages reached the editor before and 76 after. Correct holds rose from 53 to 63. No existing useful referral or correctly identified equipment ID was lost. Unnecessary prompts fell from 13 to 10 on 56 descriptions, with zero false holds. This is a regression check, not an estimate of field accuracy.

- On the two previous Norwegian sets the number of correct holds went from 3 to 6 and 2 to 5. All 12 instructions still reached an editor. The number of unnecessary checks fell from eight to five.
- In the earlier Japanese priority set, excluding the related bridge copy, the candidate recovered three passenger IDs, ten warnings and four operating IDs, with one passenger condition still missed. The hotel and a planning document supply the three passenger IDs. The separate overlapping bridge assignments have dated evidence and remain excluded from the route score.
- Across 1,114 older texts checked for stability, four affected IDs and one condition span were added. No recommendations, earlier affected IDs, recorded condition spans, or goods or staff ID sets were removed. The archive overlaps other development material and has no independent truth labels in this check.

## Reproduce

Run `python -B tools/works_check.py` for the scores from the preserved decisions and `python -B tools/transfer_summary.py` for publisher sensitivity. On the study laptop add `--captures artifacts --development --archive` to the first command for local inference and the regression comparisons. [Two independent readers](field-panel.md) can assess the same passages without seeing the decisions.

## Next comparison, specified before further development

Keep the first decisions intact. Test the hypothesis that changing line breaks and punctuation around a dated list should not change an explicit closure, and that an indirect access request should retain its audience. Use fictional layout transformations and negative controls for development. Freeze again before sourcing a separate group of publishers. Screen all earlier rounds, including this one. Report first readings even if they regress. Score original transit substitutes separately from work notices and passenger instructions. Test whether any improvement survives dropping one publisher.
