# New questions on the existing station drafts

This is a forward test of retrieval. The documents and vocabulary are familiar. The [questions](../data/shift-questions.json) and [answer key](../data/shift-key.json) were written with AI assistance for this test after seeing the drafts and the previous study. They are separate from agency notices, human responses and the frozen elevator reader. No independent reviewer is claimed.

## Lock before querying

* Keep six questions at each of ten stations. Maverick has six candidate sentences. Nine fictional stations have twelve each. Each group has two questions needing one line, two needing two lines and two missing a requested fact. Count every question. Mark a request for a missing quantity or condition unsupported even if the topic appears.
* Compare against all 262 earlier editorial queries (145 original, 72 wide and 45 follow-up). Reject any duplicate after lowercasing and stripping punctuation, or any two-line reference pair already tested. Three initially similar phrasings were rewritten before retrieval. The final maximum word-set overlap with an earlier prompt was 0.3333 by Jaccard. Maximum character sequence similarity was 0.5644. These diagnostics cannot rule out semantic similarity. Some single facts recur.
* Freeze the [capture](../tools/shift_capture.py), [scorer and digests](../tools/shift_audit.py), questions and references on GitHub before retrieving. Use the existing index and exactly one filtered hybrid request per question, up to 60 searches. Send the question, station and collection version only through the search connector. Keep answers and scoring code off the Sprite. If the run is incomplete, report that. Never substitute old rankings.
* For the primary comparison, count questions with **every required line in the first two** of Pinecone’s semantic clause versus local BM25. Meaning led on the [older replay](citations.md). Count wins and losses on the same questions. Also publish full text and hybrid in the returned order, plus the existing rule that keeps all candidates tied with the second score. No padding an empty clause. Report coverage of one-line and two-line questions, references found, total lines shown, and lines shown on unsupported questions. Check each station separately. Never treat coverage as precision.
* Do not select or change a ranking based on this panel. Keep all misses available. This test has 40 answerable questions, 60 relevant lines and 20 unsupported questions. Its structure differs from the older 85 questions. Do not pool the scores.

## A separate Boston exercise

After all rankings have been stored, save four scripted editorial uses of the same Maverick draft. These reuse links are distinct from the test key and never enter ranking. Restart the program on the private Sprite with search disabled. Reuse the saved results. From the same initial state, withdraw each of the six lines independently. Check the exact dependent items, duplicate events, outdated saves and reinstatement of identical text.

The 05:05 conflict comes from the two historical notices. These withdrawals are what-if exercises on fictional copy. The December 30 Boston recording, the elapsed-time check and this fresh run must stay distinguishable. No text is published to passengers.

Run `python -B tools/shift_audit.py --screen` to inspect the split without reading any rankings.
