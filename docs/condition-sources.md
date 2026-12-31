# New question selection before inference

[Rules and protocol frozen first](https://github.com/SaiManas2106/detour-loop/commit/391c460c33c386c19da4c6ab663661326624911e) · [Test plan](condition-plan.md) · [Site extraction](../tools/condition_panel.py) · [Evaluation](../tools/condition_eval.py)

We selected four previously unused official English transit information pages. These are three bus systems and one station, across the United States and Canada. The station serves multiple operators. The first 15 eligible questions on each page had complete text and passed the earlier-question screen. Section titles without a question mark are not questions. No competitor is taken from another site.

| Source | Extracted questions | One direct and one incomplete |
|---|---:|---:|
| [Valley Metro, Roanoke](https://www.valleymetro.com/resources/faq) | 15 | 13 |
| [METRO RTA, Akron](https://www.yourmetrobus.org/metro-riding-faqs.aspx) | 15 | 14 |
| [Chicago Union Station](https://chicagounionstation.com/information/faq) | 15 | 10 |
| [T3 Transit](https://www.t3transit.ca/faq?lang=en) | 15 | 13 |

The frozen [operator panel](../data/condition-panel.json) uses one-based source positions and zero-based alternative indices. We used the strongest other BM25 answer from the same 15 candidates. [Judgments](../data/condition-key.json) are AI-assisted builder review, with the original first, and were assigned by reading both texts before scoring. Five pairs had two direct answers, three had uncertain originals, and two lacked either answer. They remain in the full record. The clear subset has 50 pairs. We excluded Metrolink because it appeared in an earlier station source. The BC Transit contactless and Cape May accordion lists had fewer than 15 eligible question headings. San Joaquin RTD was a spare candidate. The original four eligible pages filled the sample.

The [separate fictional set](../data/condition-cases.json) has 24 pairs of short instructions and 48 related questions. A second question changes the intended source each time. This includes negative policy answers, ambiguous language, changes at midnight and a mix of time formats. The key indexes each pair from zero. The same authoring process created the text and the key. It is not independent human validation.

The normalized duplicate screen spans 714 distinct earlier questions and all 108 new ones. It cannot detect all paraphrases or establish the training history of public models. No source was filtered by model performance. We will not change this selection after scoring.
