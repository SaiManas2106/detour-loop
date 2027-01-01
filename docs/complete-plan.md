# Can an independent reading recover a missed answer?

The [withdrawal test](replacement-review.md) changed five weak selections into correct requests, yet only one of eight answerable cases was found with the published reply removed. A filter that can only reject answers cannot repair these misses. Compare [the earlier reader](../answer_form.py) with [a two-stage reader](../complete_answer.py). This study concerns passenger FAQ passages, separate from elevator detection and station retrieval.

## Decision fixed before searching

Use the five unchanged local signals and the earlier [fitted support model](../sufficiency.py). Independently classify each question and passage with the locally installed, digest-checked Llama 3.2 3B model. Only four outputs are valid. A direct answer or a sufficient implication can recover a unique supported passage. A partial reply or a different topic cannot supply that positive vote. Count versus names and time versus distance are additional type checks. A disagreement alone does not disqualify an indirect answer. No rereading the answer key, ranking metadata, automatic publishing or generated travel advice. An unavailable or malformed response stops the comparison.

We tried letter labels and two yes/no formats on earlier questions. One largely rejected everything. Another accepted irrelevant material. The final prompt still missed some indirect answers on that practice set. Prior examples, including Glasgow, are development material. Score the generated labels alone as well as the combined decision. A label applies to one passage in isolation regardless of rival or ID order.

## Prospective test

- Use the first eight qualifying English passenger FAQ sites after [exclusions](../tools/complete_history.py) covering 309 sites, 2,941 normalized signatures and 2,287 archived questions. Reuse the [fixed selection procedure](../tools/independent_panel.py). Screen for exact repeats of questions and answer passages across the ten recent panels. Log attempts. Keep raw text local.
- Commit sources, [project judgments](booking-plan.md), indirect tags and scoring code before inference. No tuning on this set. Use the same frozen inputs in both orders. The questions are new to project evaluation. Neither pretraining exposure nor related operators can be ruled out.
- Show the posted answer with a nearby rival, then two rivals without it. Pool those two presentations as the primary comparison. Report the three-passage check separately. Show every decision change, correct gains, losses and site omissions. Count uncertain selections against precision. An explicit request requires a clear gap. Silence never detects a gap.
- Require at least 95% precision on suggestions and requests before rounding on the paired comparison. Undefined rates fail. Require fewer unsupported suggestions on clear gaps with both rivals, no lost valid suggestion, no lost correct request and no loss of a previously selected indirect answer in any setting. Keep the comparison optional until validated.
