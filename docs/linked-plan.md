# Can a follow-up keep its subject when the wording changes?

The [manual ranking comparison](reading-order.md) still confused an evening question with a daytime service rule. Several earlier two-part questions lost the subject in the second part. All earlier material is development evidence.

Freeze [the local reader](../linked_review.py) before collecting new websites or writing paired prompts. Keep the alignment coefficients, CPU models, one-passage budget and log(3) score threshold. Use four additional checks.

- Expand clear references from the preceding **question** only. Never copy a preceding answer or supply an unstated fact. Distinguish an unresolved reference from evidence.
- Try equivalent wording as a second query. Preserve the earlier high-scoring choice unless it clearly conflicts with a clock or distance requirement. Check any newly proposed subject against its own source.
- Test explicit answer forms such as frequency over a time interval. A lower-scoring passage may be offered only when one sentence has the required form and subject anchors, no other passage qualifies and it leads the new reading or the leader has the wrong scope. This is a separate rule, not a threshold change.
- Show a separate decision for each part. Leave publication, citation and existing automated requests unchanged.

## Public comparison

Select the first five further qualifying English-language passenger FAQ websites with the [existing sampling policy](../tools/reading_panel.py). Exclude domains checked previously, screen similar questions, and exclude exact training or later development passages. Freeze labels and fingerprints before inference. Use the same raw published questions and three passages per question for both readers. Score the two primary settings separately and together, posted answer plus first competitor, then the two competitors alone. Include the third removal and all three texts as controls. Never count the reversed input order as a second observation.

## Multi-part transfer

Before scoring, write three new two-part questions per selected website, using public passages from that website. Use a shared three-passage pool for the two parts. Include two fully answerable questions and one with a missing second fact per site. Use linked references and alternate wording. Record the question and both sets of passage judgments before inference. These are project-written probes using real passages. Do not mix their scores into the public FAQ total. Score the original split question versus the revised approach, with each part graded independently. Count complete pairs and unsupported choices on missing parts. Remove each source once as additional stress tests. Also compare equivalent wording alone with the full contextual version.

Report correct suggestions over suggestions, valid choices over available answers, indirect hits, individual gains and losses, gaps with unsupported suggestions and results without each site. A suggestion on ambiguous text counts against precision. Require at least 95% precision, no lost valid or indirect choice, and no increase in suggestions on clear gaps for each primary comparison. Undefined precision fails. A small successful sample cannot establish population precision. Do not change the reader or grading keys after the freeze. This is an opt-in editor aid.
