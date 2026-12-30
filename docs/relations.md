# What changes when a number appears before the word “elevator”?

## Failure and design

The earlier [reader](https://github.com/SaiManas2106/detour-loop/commit/9be7a2d) failed on a real [pair of ferry alerts](closure-results.md). A classifier cannot assign roles to equipment its candidate reader never sees. With a coordinated subject, even recognizing the final ID leaves the first one behind. A location can be present in the correct sentence without being recognized as the distinguishing part.

[The new path](../lift_relations.py) keeps a set of printed IDs or one location attached to one subject. Its four-way classifier separates passenger instructions, closures, offers and other text. It can read a marked bank either side of the noun, share a predicate across that bank, and use the exact positions in the original text to reconcile the evidence with the earlier reader. Full-width letters and digits retain their offsets. Dates, ranges, directions and conditional access still have dedicated checks. Explicit scope vetoes and abstention keep ambiguous evidence with the editor. Wording such as “staff only” can invalidate a previously overbroad suggestion. An offered alternative still needs verification.

The model uses regularized multinomial logistic regression on 105 authored contrasts with 39 distinct labeled feature vectors. It learns weights over shared, manually designed features. It never trains on an agency, a station, a raw ID or a downloaded passage. Lexical coverage and clause segmentation still matter. The score and margin cutoffs are engineering gates, not probabilities of passenger safety. [Training](../tools/train_relations.py) · [Weights](../data/relation-model.json) · [Tests](../tests/test_relations.py)

The separation of mentions and relations draws on [Zhong and Chen](https://aclanthology.org/2021.naacl-main.5/). Masking equipment identities addresses the shortcut risk discussed in [research on entity bias](https://aclanthology.org/2022.naacl-main.224/). The controlled contrast design draws on [CheckList](https://aclanthology.org/2020.acl-main.442/). The separation of source groups reflects [WILDS](https://proceedings.mlr.press/v139/koh21a.html). These are design influences. Their published scores do not apply here.

## Development evidence

Both readers used all 1,403 earlier distinct texts. Exact source fingerprints linked 1,185 to a usable passenger-ID reference and 657 to an affected-ID reference. Missing labels do not imply a negative. The [paired readings](../data/relations/replay.json) retain only fingerprints and IDs. A document contributes once per distinct ID per role. Agreement with the project labels measures a familiar retest, including previously failed cases.

| Role | Correct | Extra | Missed | Precision | Recall | Exact sets |
|---|---:|---:|---:|---:|---:|---:|
| Passenger, earlier | 542 | 8 | 27 | 98.55% | 95.25% | 1,165/1,185 |
| Passenger, revised | 548 | 7 | 21 | 98.74% | 96.31% | 1,170/1,185 |
| Affected, earlier | 138 | 2 | 54 | 98.57% | 71.88% | 629/657 |
| Affected, revised | 148 | 2 | 44 | 98.67% | 77.08% | 637/657 |

No previously correct link was lost. Six passenger IDs and ten affected IDs were recovered. This represents **seven fewer passenger link errors** across the labeled material. Material includes different languages, facilities, guides and transit notices. Earlier source selection and label policies vary across cohorts. None of these counts is a claim of 95% transfer to new operators.

In the 15 earlier [closure cases](closure-results.md) the revised reader found seven of seven distinguishing locations, up from two. The same extra prompt remained on a negative. The seven ferry draft checks moved from identical manual holds to a blocked ID, two listed choices, an unlisted choice, a preserved side, a changed side and an omitted side. All still require review. The draft checks were written after seeing those cases.

The development challenge rotates 12 assignments of three IDs across two word orders and nine roles or layouts. Exactly correct sets for both roles rose from 102 to 216 of 216 constructed cases. This exercise was used to debug the reader. These examples are correlated and provide zero new operator observations.

## Prospective rule for the next field test

Keep [the original protocol](operator-holdout.md). Freeze source and weights before searching for further operator notices. Lock original-language labels and fingerprints in Git before the first prediction. Search for public outages with passenger alternatives and include controls. Count explicit directions and offers of a substitute to passengers during an outage. A normally operating unit on an unrelated journey is insufficient. Report direct operators separately from venues, authorities, indexed text and previously encountered networks. Check normalized text, masked number patterns, passage containment, known aliases, operator groups and each result with one operator omitted. Include every locked case and abstention. Preserve all first results, including errors.

The primary target requires passenger precision at least 95%, evaluable recall with no decline and no lost previously correct passenger link on direct new operators. Report affected equipment and distinguishing places separately. Report undefined denominators. An exact binomial lower limit can illustrate sample size under independent sampling, but several IDs from one bulletin are clustered. For perspective, 59 independent correct predictions with zero errors would just clear a 95% one-sided lower bound of 95% under that assumption. Targeted samples cannot justify a population guarantee. [NIST exact limits](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbici.htm)

## Later checks

The [first transfer test](relations-field.md) exposed a document-level problem. A heading can identify the subject of a later sentence. The [historical Boston test](lamp-wording.md) and [line wrapping study](reflow.md) separate original notices, input perturbations and corrected retests. None adds a new operator with a numbered positive. The [wider stress test](reflow.md#all-65-additional-widths-scored-once) reports both the precision target and individual links lost.

## Reproduction

Run `python -B tools/train_relations.py` to reproduce the weights and `python -B tools/relation_study.py` to recompute the constructed challenge and recount every saved link. Add `--captures artifacts` to the latter for a full local inference replay, contextual invariants and seven editor checks. Raw notices and participant responses stay outside the repository.
