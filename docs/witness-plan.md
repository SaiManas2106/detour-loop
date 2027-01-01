# Can we cite the words that answer each part?

Freeze [the local comparison](../sentence_witness.py) before selecting new questions. Earlier [passenger examples](complete-review.md) and [the four named repairs](fact-desk.md) are development material. The default editor and earlier metrics stay fixed.

## Pinecone and Sprite

Use the ten existing fictional station pools and two newly written two-part questions at each station. Each station gets one fully supported question. Five get another fully supported one, five get a partly answerable one. Exclude reused two-line combinations, repeated wording and repeated components from the earlier 322-question search history. Show wording similarity. Label the exact source for each part or null for a missing fact before retrieval. Mark indirect answers before scoring. The writer has seen the drafts. This is a question holdout on familiar material with project labels, separate from independent human validation.

Use [the existing splitter](../evidence_chain.py) and the [unchanged fact desk](../fact_desk.py). Compare full-text, semantic and fused channels. The primary comparison is semantic coverage of **both** required lines at two slots, whole question versus first hit per part with no backfill. Also count first hits on individual parts, lost and gained pairs, answers suggested on absent facts and actual searches. Include the local lexical baseline. Report regressions. Reread all 60 rankings after program restart with access disabled. Keep the key off the Sprite.

Compare the previous optional reader with the new one on the first two semantic results for each of the 40 parts. Also simulate removal of each required source by filtering the saved ranking and taking the next two active lines. Use the same candidate set and local votes in both comparisons. Recheck in reverse order. Count retrieval misses against end-to-end recall. Report evidence errors after withdrawal separately. Retrieval and local reading are different measurements.

## Public passenger questions

Use the first four qualifying new English passenger FAQ sites under the prior selection and overlap checks. Record exclusions and lock the project judgments before inference. Compare the earlier and new readers with the same model scores, both input orders and the same two paired settings as in the earlier study. Report the three-passage control separately. No independent adjudication or claim about pretraining exposure.

For each panel count suggestions supported by the key divided by all suggestions. A request is correct only when no sufficient answer remains and every passage is insufficient. Report correct suggestions, requests, indirect successes, losses and deferrals. Require at least 95% precision for both actions on each primary evaluation, fewer unsupported suggestions on clear gaps and no lost correct answer, request or indirect success. Undefined precision fails. A small successful sample cannot establish population precision. No changes to the reader after locking the new questions.
