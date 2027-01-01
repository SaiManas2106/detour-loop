# Which question does the passage answer?

An editor has two questions about the airport coach. Can a small dog ride loose? Where does the coach stop? A sentence about a bus outside customs looks promising, but it describes another route. Ask the reader to inspect the two questions separately. Then remove the one sentence that names the airport bus.

```sh
python -B tools/linked_editor.py --example W15
python -B tools/linked_editor.py --example W15 --withdraw pier11 --show-all
python -B tools/linked_editor.py --example W10 --withdraw canal10
```

In W15 the carrier rule remains available and the pickup question reopens. In W10 the 8 pm question stays open after removal of the evening rule. A 7 pm cutoff cannot establish the evening frequency. These are familiar fictional examples from [recorded Pinecone searches](witness-review.md). The replay uses the three recorded matches for each part. Withdrawing an ID hides it everywhere in this local replay. It does not update the Sprite, retrieve replacements or persist any review decision.

**What changed.** The [optional reader](../linked_review.py) tries alternate wording and can resolve a follow-up from the preceding question. It checks the resulting request against each candidate individually. It cannot borrow evidence from the first answer. A displayed interpretation is tentative. It can drop a modifier, mishandle singular and plural or attach a reference to the wrong noun. Always check the original question. The optional `--show-all` view sorts the complete remaining list even when the reader declines to suggest a passage. The ordering has no approval authority.

For your own draft, use `python -B tools/linked_editor.py --stdin --models artifacts/semantic79` with the existing [local model files](reading-order.md). Pass a JSON object with `question` and `lines` on standard input. Lines map unique source IDs to text. The tool prints the question and matching text to your terminal. It makes no network calls. The automatic reader, published replay and saved decisions are unchanged.

## New questions and what the numbers mean

Precision counts valid suggestions over all suggestions. Recall counts valid suggestions over answerable parts. Each method can suggest at most one passage per part. A questionable passage counts against precision. An editor can still inspect the others. Both methods used the same local model weights and score cutoff. The revised method can also recognize narrowly defined answer forms in a single sentence. Its decisions never use answer keys.

| Separate comparison | Earlier precision | Revised precision | Earlier recall | Revised recall |
|---|---:|---:|---:|---:|
| 48 published questions, two settings each | 23/27 | 23/27 (85.2%) | 23/47 | 23/47 (48.9%) |
| 15 new two-part questions, first five sites | 15/15 | 15/15 | 15/25 | 15/25 |
| 12 new two-part questions, three further sites, original key | 11/12 | 12/13 (92.3%) | 11/21 | 12/21 (57.1%) |
| Same 12 questions, separate annotation correction | 12/12 | 13/13 | 12/22 | 13/22 (59.1%) |

The last two rows describe the same predictions. The 27 two-part questions were written for these tests against real passages. Only the first row uses the operators’ original FAQ questions. All judgments are project judgments. The sample is clustered by website, repeated passages and related questions. A perfect small-sample count does not establish 95% precision on future questions. No previously correct suggestion or correct indirect suggestion was lost on these primary tests. **Keep the feature optional.**

### Original questions from five sites

The [reader and plan](https://github.com/SaiManas2106/detour-loop/commit/d9e3769613ddb9438435736204a2a2a9ee2368db) preceded the [source and label freeze](https://github.com/SaiManas2106/detour-loop/commit/b84b0e44c97e6c40e49b3b52b06568af55ef0c10). [Sampling records](../data/linked-sources.json) cover [A2B](https://a2bshuttle.com/faq/), [Busify](https://busify.com.au/bus-hire-faq-melbourne/), [Captain Cook](https://www.captaincook.com.au/info/faq/), [Combined Cars](https://combinedcars.com/about-us/faq/) and [Cole’s](https://colescoaches.com.au/faq/). Each question was shown with the posted passage and one competitor, then with both competitors and no posted passage. A competitor can independently answer the question. The same questions in reverse passage order count once.

| Setting | Valid / shown | Valid / available | Indirect hits | Suggestions on clear gaps |
|---|---:|---:|---:|---:|
| Posted passage and first competitor | 22/24 | 22/43 | 3/11 | 0/4 |
| Both competitors | 1/3 | 1/4 | 0/3 | 1/43 |
| Additional controls, all three and removal of the first competitor | 45/48 | 45/86 | 6/22 | 0/8 |

No choice changed between original, wording-only and linked readings. Leaving out each website gave 19/23, 20/24, 17/19, 17/19 and 19/23 correct suggestions in source order. Three errors involved ambiguous scope. A general wheelchair statement appeared twice for a specific cruise and vehicle insurance was ambiguous for chauffeur coverage. The remaining error concerned a public holiday versus an after-hours fee.

**Why simply relaxing the cutoff is risky.** Of 23 answerable presentations left open, 20 already ranked a valid passage first. The same reader also withheld a suggestion in 46 presentations with no clear answer. Ranking alone would still place something first in all 46. The next technical priority is distinguishing a complete indirect answer from a related passage that leaves a condition unanswered.

### Follow-ups from the same five sites

The [first paired key](../data/linked-pairs.json) was locked before inference. All three methods answered both parts on 2 of 10 fully answerable questions. They left all five missing facts open but missed all five indirect answers. Removing each passage once produced 30 valid suggestions out of 31, with 50 answerable facts and one error on 40 clear gaps across repeated settings.

An exploratory ordering check found the right text first for 23/25 answerable parts with original wording, 24/25 with wording alone and 24/25 with the linked query. The two revised methods helped different cases. The linked reader recovered the adult escort requirement when the subject became children. It declined to rewrite an ambiguous reference to a baby seat. These are conditional ordering results, never a precision measure.

### Further check on three additional websites

The [second plan, questions and ordering rule](https://github.com/SaiManas2106/detour-loop/commit/e2fc6d60892a05aef750565f7e50c705728e1baf) were locked before running new inference. These sites were in the same initial search but outside the first panel. They are [Crown Coaches](https://www.crowncoaches.com.au/faqs/), [Chappy Ferry](https://chappyferry.com/faq/) and [OASIS](https://oasiscruising.com.au/faq/).

The linked reader recovered an off-season comparison by carrying forward the last ferry. Indirect suggestions rose from 3/9 to 4/9. Wording alone did not recover that fact. The first-ranked text improved on the ferry and regressed on a school pickup approval question that both readers left open. Each method still ranked 20/21 first and got both first ranks on 8/9 answerable pairs. Dropping Crown, Chappy or OASIS gave 14/14, 13/14 or 13/14 first ranks for the linked method. The apparent ordering improvement did not repeat.

**Annotation correction.** After scoring, checking the full [Crown Coaches FAQ](https://www.crowncoaches.com.au/faqs/) showed that the passage about card payment explicitly specifies a 2% surcharge. The [frozen key](../data/linked-transfer.json) mistakenly labels the second part of `crown.4` as missing. Both readers selected that passage. The separate sensitivity calculation changes just that grade, with no change to any model, score or decision. This leaves two genuine gaps and zero suggestions on them. All three readers then place 21/22 answerable parts first. Keep both versions visible pending independent review.

## Reproduce the checks

```sh
python -B tools/linked_audit.py
python -B tools/linked_eval.py
python -B tools/linked_transfer.py
```

These commands recount the saved decisions offline. The audit checks the 3,184 earlier source fingerprints against 126 in the first panel and 63 additional ones. No exact overlap appeared across panels. Pretraining exposure is unknown. The same audit keeps the historical 20-question practice replay separate. It went from 17 valid suggestions out of 18 to 19 out of 19 on 35 answerable facts. Removing each of those 35 sources reduced unsupported suggestions from one to zero. This targeted exercise informed development.

To recover public passages and check decisions from recorded scores, add `--online` to the last two commands. Run `python -B tools/linked_diagnostics.py --online` for the initial error analysis. These modes stop on changed text fingerprints. Add `--models artifacts/semantic79` to the online evaluation commands to recompute scores with the original local models. The source pages and model files are excluded from Git. Reproducing the original sampling history requires the local research archive.
