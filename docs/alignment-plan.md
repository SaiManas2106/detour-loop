# Can an independent passage check recover implicit answers?

The last [two withdrawal tests](changed-context.md) failed. In the second one only two of six clear-gap errors followed loss of a selected source. Reassess the evidence for the original question, whether or not a line disappeared.

## Freeze before selecting further sites

[Fit](../tools/fit_alignment.py) a regularized logistic model to 2,425 earlier direct or insufficient passage judgments from 825 questions in ten historical collections. Exclude 50 uncertain judgments. Use frozen local models, align individual question words to the passage, and retain sentence similarity, answerability, overlap and wording features. No names, passage IDs, retrieval ranks, site-specific coefficients or position of the posted answer are model features. The score for a passage is independent of its rivals. It is not a calibrated probability.

Use the 196 subsequent questions in complete, witness, context and selected-context only for **development**, including threshold selection. On the two primary presentations of those questions, five valid answers were added including one indirect answer, and four insufficient and two ambiguous suggestions were withheld. No valid choice was lost. This is not a generalization estimate.

[Compare](../aligned_evidence.py) with the unchanged complete reader. Defer a choice only with a score at most −log(3), an independent unrelated reading and at most half the subject anchors present. Recover a single eligible passage only from a deferral with score at least log(2), some independent topical support and no existing applicability or requested-value conflict. Never replace an active suggestion with its rival, change an operator request, or write a citation.

## Holdout

- Take the first six qualifying additional English passenger FAQ sites using the previous sampling, near-duplicate screening and exclusion of prior websites. Exclude exact repeats of any question or passage in the historical fit and development sets. Pin project sufficiency judgments and indirect tags before inference. No refit or threshold adjustment after this point.
- Primary comparison uses posted reply and first competitor, then the two competitors alone. Also test the third removal, the full three-way control and both input orders. Presentations of the same question are dependent. Report each change and the effect of excluding each site.
- Count ambiguous proposals against precision. Report correct suggestions over all suggestions, correct suggestions over cases with a sufficient passage, direct requests on clear gaps, unsupported suggestions on clear gaps, valid indirect choices and per-decision losses. Require at least 95% precision for suggestions and requests on the primary comparison, fewer unsupported suggestions, improved indirect recognition and no individually lost valid suggestion, indirect choice or correct request in any setting. An undefined metric fails. Keep this optional until independently validated.
