# How much should an editor open first?

[Starting point](https://github.com/SaiManas2106/detour-loop/commit/1c978c6) · [Earlier search study](unfamiliar-drafts.md) · [Previous lift test](arrival.md)

A correctly ranked first line can still leave out a second required fact. Compare the cost of opening candidate lines with the number of questions for which **all** the annotated evidence appears. Keep unanswerable questions in the workload. A result on one of those is an unhelpful lead. No system can establish that a fact is absent merely by opening a few lines.

## Recorded search comparison

Use the untouched [40 questions at five originally reserved stations](../data/wide-test.json) and [45 follow-up questions](../data/hold9.json) on familiar documents. Both sets and earlier results were visible before this analysis. Report separately. These are authored scenarios and recorded connector rankings. No searches, tuning or new training. Keep the 32 development questions out. A station has twelve lines. Label keys enter scoring only.

Compare two results from each of local BM25 and Pinecone, three from Pinecone, both top-two lists combined without duplicates, the same number of results from Pinecone alone for each question, and the full station draft. Preserve connector order for the initial two and append missing local candidates in their local order. Do not select a default by looking at the results. Start with the existing Pinecone pair. Test every question including unsupported ones. Show the difference in total lines, fully covered questions, partial answers, completely missed answers and irrelevant leads. Preserve every omitted line and the original ordering. These quantities measure exposure to the evidence. They cannot establish time savings or decisions by people.

## Separate check on the notice reader

Treat the [previous 16 passages](arrival-followup.md) as development data. Check whether ordinary prose can retain entry conditions and whether a cargo heading can govern directions separated by intervening measurements or steps. Preserve prior correct recommendations and closure warnings. Never derive new passenger IDs from a floor, exit, access cue or retrieval rank. A review hint receives no credit as an assignment. Keep unresolved cases explicit. Freeze the reader before collecting additional public passages and register their labels before scoring. Report fresh passenger ID precision and recall, evidence for new transit operators, conditions, and prior issuers separately. Check previous archived texts and invented controls. No model weights, search credentials or cloud resources change.
