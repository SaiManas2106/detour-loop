# One municipal transport operator with numbered replacement cabins

Before either reading on 30 December 2026, freeze the passenger relation reader [c55d8b2](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2), its weights and the earlier closure reader [9be7a2d](https://github.com/SaiManas2106/detour-loop/commit/9be7a2d). Both receive the same unaltered Portuguese body, with markup and the publication line removed, joining nonempty paragraphs with one newline. These [reference labels](../data/relations/cabin-labels.json) are AI-assisted and have no independent human adjudication.

Salvador's municipal mobility department (Semob) identifies itself as the operator of Elevador Lacerda, which carries passengers between the upper and lower city. Otis maintains it. Here a numbered cabin identifies the elevator passengers board. This tests an unfamiliar term in an actual transport service. The [operator protocol](operator-holdout.md) separates municipal evidence, so retain this slice even if it scores poorly and keep it out of the main rail and bus operator result.

| Official notice | Affected cabins | Numbered passenger alternatives |
|---|---|---|
| [12 August 2022](https://mobilidade.salvador.ba.gov.br/elevador-lacerda-passara-por-manutencao-a-partir-de-segunda-feira-15/) | 1 and 2, inner tower | 3 and 4, outer tower. One instruction in one event. |
| [11 June 2018](https://mobilidade.salvador.ba.gov.br/apos-manutencao-elevador-lacerda-estara-funcionando-totalmente-no-periodo-junino/) | 1 and 2 | None. The two functioning cabins are unnamed. The alternative inclined railway is a separate service. |

The archive search for `cabines` returned 20 posts. Three matched the numbered or spelled-out cabin screen. Exclude the [2024 construction update](https://mobilidade.salvador.ba.gov.br/com-80-de-conclusao-requalificacao-do-elevador-lacerda-deve-ser-entregue-em-dezembro/) on physical replacement of cabins, which gives no passenger maintenance detour. Count the two passenger bulletins once each. The 2018 date follows the printed publication line, one day before the archive timestamp. Ignore news syndication. We found no prior operator or host match, shared digit-masked template or text containment against 1,582 previous passages. Both cases come from a single operator and have distinct templates.

Count unique passenger (notice, ID) links with [the existing rule](relations.md#prospective-rule-for-the-next-field-test). Report correct, extra, missed, precision, recall and losses versus the previous reader. Require at least 95% precision with nonempty denominators, no recall decline and zero previously correct links lost. Report affected cabins separately. Dropping this operator leaves no cases in this slice. Neither a perfect score nor two IDs from one sentence could demonstrate general performance across agencies.

## First reading

[Where the reader missed identifiers in the expanded panel](reader-coverage.md) · [Private Portuguese review](operator-panel.md)

[Reference lock](https://github.com/SaiManas2106/detour-loop/commit/404ac8d) · [Predictions](../data/relations/cabin-readings.json) · [Reproduction](../tools/transit_cabins.py)

Both versions returned empty sets for both roles on both notices. The 2018 passenger set is correctly empty. Missing the 2022 instruction means passenger recall is **0/2**. Affected cabin recall is **0/4** across the two events. Neither role has a predicted link, so both precisions are undefined. Zero earlier successes were lost because there were none to preserve. The 95% target remains unverified. Keeping the first notice per template changes nothing.

The Portuguese notice identifies the elevator by name and calls the individual units cabins. The [relation reader](../lift_relations.py) finds no equipment context in the 2022 body, and neither notice produces a numbered mention or a document binding. Lowering a classifier threshold alone cannot rescue a missing candidate. The operator and these passages are now exposed. Any future fix must face a new test elsewhere.

Run `python -B tools/transit_cabins.py` for the offline recount. Use `--fetch` to rerun inference directly from the two public operator posts. This optional read verifies the exact source digests and keeps text in memory. It stops on changes. Use `--captures artifacts` with the original private archive to repeat the additional overlap checks. Both routes reproduced the first readings.
