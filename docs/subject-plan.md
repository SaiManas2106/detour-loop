# A second test of missing answers

## Decision from the first trial

The [frozen study](support-plan.md) did **not** qualify for release. Keep its [reader](../support_review.py), [labels](../data/support-key.json) and [record](../data/support-scores.json) intact. Run `python tools/support_eval.py` for the separate counts.

Across 123 published questions on ten sites, 99 first pairs had one direct answer and one insufficient answer. Six pairs had two insufficient answers, 16 two direct answers and two an uncertain judgment. The comparison below keeps those 24 out of both precision and recall.

| Check | Useful | False | Precision | Recall | Added, useful / total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Existing editor | 55 | 14 | 79.7% | 55.6% | — |
| Add warnings from three negative scores | 62 | 16 | 79.5% | 62.6% | 7/9 |
| First subject check | 55 | 15 | 78.6% | 55.6% | 0/1 |

In the screened 69 pairs the first subject check took false prompts from 12 to 13 with 36 useful warnings unchanged. The 30 controls retained 19 useful and two false. Across all first pairs, including excluded ones, useful prompts rose from 58 to 59 out of 111 insufficient sides. False prompts rose from 20 to 21 out of 133 direct sides. Neither uncertain side changed. With all three texts available the change was 135 to 139 out of 222 insufficient selections, 24 to 25 false on 144 direct and no change on three uncertain sides.

On the alternatives alone it recovered 14 warnings on five sites. Both alternatives were insufficient in 100 questions. Single selections went from 56 to 70 warnings in 200 attempts and joint selections from 16 to 21 in 100. The remaining 16 insufficient, 27 direct and three uncertain single selections had no changes. The no-answer settings cannot establish precision. Do not combine dependent settings.

The new false prompt came from [Young Scot](https://young.scot/get-informed/young-scot-national-entitlement-card-frequently-asked-questions/), sampled question 8. The reply described how staff could help someone who lacked identification. A remedy can answer the question without repeating the problem. A third model can miss this too. We kept this failure in the record and excluded that version from editorial use.

## A single independent follow-up

Freeze the [revised rule](../subject_review.py) before looking for the next sites. It protects questions about contingencies and requires a specific subject. A generic itinerary term is insufficient on its own. It also checks synonyms and preserves short or indirect replies. It can only add a manual prompt when every selected source fails the check. No fitting of model weights or thresholds. All previous questions including the first trial are development material now.

- Use ten additional English-language transport or fare FAQ domains, one page each, chosen for structure and coverage after this freeze. Exclude prior domains and normalized questions. Use the same sampler, minimum coverage, ordering, key, comparisons, baselines, reporting and release gate as the [first plan](support-plan.md). Lock sites, labels and scoring code before inference. No retry on this sample or further trial in this round.
- Keep the 95% precision target for all clear pairs separate from the optional release decision. A gain in missing-answer recall with no losses, no additional false or uncertain prompts on any individual side and no drop in clear-pair precision is required. Test the original live editor as baseline, keeping the failed experiment out of the advice. Preserve the earlier and later reports even if a test fails.
- These are authored public FAQs. The project assigns the labels. We cannot exclude exposure in model pretraining or infer rider outcomes. Do not publish the page texts.
