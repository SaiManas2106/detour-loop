# Prospective test of requested facts

This plan and [the candidate](../request_review.py) precede selection of the next pages. The comparator is the second flag of `condition_review.challenge` at `18317c3`. Keep the two local models, their input text, the margin, the trip checks, BM25 and the lift reader fixed. No retrieval service or tuning run.

## Decision and safeguards

An editor proposes one passage. Should the system ask for a missing fact or draw attention to another passage? Distinguish an explanation, a prerequisite or checklist, a price and a yes/no fee policy. A topic can just be background. Only retire specified incidental keyword prompts with positive evidence in the selection for a single request. Keep separate demands and trip conflicts. A unique alternative may merit review on model agreement or a clear document or price contrast. Retain every previously visible line. No output certifies an answer.

Development includes the earlier FAQs, constructed condition pairs and station exercises. None count as fresh evidence. Treat every previously useful warning individually. Record any that disappear, even if gains elsewhere compensate.

## Sampling before any scores

- Choose six public English operator FAQ pages from domains outside the earlier question panels, with at least 15 extractable question and answer pairs each. Order by page position. Skip empty or oversized items (2,048 question and 4,096 answer characters), repeated answers on that page and repeated normalized questions across panels, including the previous 882 questions. Record positions, fingerprints and skips without republishing the text.
- On each page use the first 15 eligible questions. To improve coverage of rarer requests, also take the first eight eligible later questions if present that contain a whole word or phrase matching `why|how come|reasons?|purpose|costs?|fares?|prices?|charges?|fees?|how much|need|needed|require|required|requirements?|must|have to|documents?|proof`. Use case-insensitive matching, independent of the classifier.
- For each question pair the published answer with the highest BM25 scoring other answer among the initial 15 at that operator. Keep both presentation orders. Label the passages separately before running either policy, using D for directly resolving the question, I for insufficient, U for uncertain. A clear policy or explicit instruction can be direct. A link alone, a different condition or an answer to only one part is insufficient. Assign the main request independently as reason, requirements, cost, mixed or other. The builder assigns the key. It is not a rider study.
- Commit source fingerprints, key and scoring code before inference. No changes to either policy after seeing the questions. Compare the same two passages with the same two local model scores. Never pass the key, operator, position or topic label to either policy.

## Decision rule

Pool all unambiguous D/I or I/D pairs as primary. Report initial, extra, topic and operator breakdowns and show exclusions. One useful prompt challenges the insufficient passage. A false prompt interrupts the direct one. Precision is useful prompts divided by all prompts on these pairs. Recall is useful prompts divided by pairs. Require positive hits, `100 × hits ≥ 95 × (hits + false)` and **zero** old hits lost. Keep all misses and false alarms available by row. Compare also on the development material, separately. A balanced paired test with shared operators and reused passages cannot establish live precision or exclude pretraining exposure.
