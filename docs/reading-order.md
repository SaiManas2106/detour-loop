# Which passage should an editor check first?

**Five more valid first choices at the same score cutoff, including one more indirect answer.** This is a separate manual ranking test on four new websites. The automatic reader and its request for confirmation remain unchanged. The [earlier six-site automatic decision test](alignment-review.md) showed no gain.

## Try it locally

From a clean checkout with Python 3.11 or newer, run the following without credentials or network access.

```sh
python -B tools/manual_crosscheck.py --example W10.2
python -B tools/manual_crosscheck.py --example W13.2
python -B tools/manual_crosscheck.py --example W13.2 --include-weak
python -B tools/reading_audit.py
python -B tools/reading_eval.py
```

In W10.2, the 8 pm question ranks a rule ending at 7 pm above the evening frequency. The [manual view](../tools/manual_crosscheck.py) flags the time boundary, displays both rules, and preserves the deferral. It treats an interval as a reason to compare the text. An interval can describe a closure. This display check was added after the ranking test and is excluded from all counts below.

W13.2 is the fictional [voucher example](https://saimanas2106.github.io/detour-loop/demo/#split). The original reader asks for evidence. Neither the issuer nor a nearby express stop establishes the fare. In this example the correct rule scores too low, so the default cross-check shows no candidate. Use `--include-weak` to inspect it anyway. The reader still asks for confirmation.

For an unpublished question, `python -B tools/manual_crosscheck.py --stdin --models PATH` takes JSON with a `question` and `lines` mapping at least two non-identifying IDs to text. This path requires the [existing offline setup](complete-review.md). Only IDs and review messages are printed. The cross-check cannot save citations, approve a draft or send a request.

## Separate prospective comparison

[Scorers and plan fixed before sampling](https://github.com/SaiManas2106/detour-loop/commit/6292b4d) and [labels fixed before inference](https://github.com/SaiManas2106/detour-loop/commit/569133c). The new sites were [Anacortes Airport Shuttle](https://www.anacortesairportshuttle.com/faqs/), [Conway Scenic Railroad](https://www.conwayscenic.com/frequently-asked-questions/), [Durango & Silverton](https://durangotrain.com/faqs/) and [Gold Runner](https://goldrunner.com/faqs/). The selector excluded 394 checked domains, screened similar question wording and found no exact matches against 3,064 earlier fingerprints. These English FAQs were new to project testing. Pretraining exposure is unknown. Labels were assigned for the project without independent human review.

We compared two frozen local scorers with the same one-passage budget. Each looked at the same passages without access to the labels or posted position. The earlier fit uses three CPU signals. The new one adds contextual word alignment and other evidence features. Neither used the automatic reader's final decision, Llama vote or live Pinecone search. This measures the score ordering across **all** test cases, not exclusively cases left unresolved by the actual workflow. It cannot establish how many operator requests the tool would avoid.

Each question appears twice in the primary comparison, once with the posted reply and a competitor, then with just the two competitors. The 80 observations come from 40 questions. Of those presentations, 45 had a sufficient answer, 33 had a clear gap and two were ambiguous. An indirect opportunity means at least one valid passage implies the answer. A direct answer can also be present. All 120 individual passage judgments were fixed before scoring.

| At the shared log(3) cutoff | Earlier fit | Alignment fit |
| --- | ---: | ---: |
| Valid choices / shown | 28/31 (90.3%) | 33/36 (91.7%) |
| Answerable cases found | 28/45 (62.2%) | 33/45 (73.3%) |
| Indirect choices / opportunities | 7/14 | 8/14 |
| Choices on clear gaps | 3/33 | 3/33 |

The cutoff is a threshold on the model score, not a probability. The five additional valid choices were `air.1`, `air.5`, `conway.1`, `conway.10` and `gold.1`. In `conway.10` an explanation that the locomotive is under repair with no confirmed return date gives the passenger useful timing information. No formerly valid or indirect choice was lost at this cutoff. With any site omitted, the gain was three to five valid choices. Removing Conway eliminated the indirect gain. The 95% goal was missed. The three remaining errors were `conway.3`, `conway.4` and `durango.2`. A schedule does not explain seat options. Dates for another excursion do not give the requested timetable. A nearby international airport does not establish a local airport.

| Always show the first passage | Earlier fit | Alignment fit |
| --- | ---: | ---: |
| Valid choices / shown | 44/80 | 44/80 |
| Answerable cases found | 44/45 | 44/45 |
| Indirect choices / opportunities | 11/14 | 12/14 |
| Choices on clear gaps | 33/33 | 33/33 |

The unrestricted order gained `air.10` and lost `durango.3`. It fails the individual preservation criterion. Across all four settings, including the third removal and all three texts together, thresholded correct choices were 76/79 and 91/94. Those are repeated controls, **not** a fresh precision estimate. Every choice was reproduced in reverse input order. The audit checks both settings and both modes. Keep the cross-check optional, the weak-text override explicit and the automatic workflow unchanged.

Run `python -B tools/reading_eval.py --online` to check original page fingerprints and repeat the decision comparison from saved scores. Add `--models PATH` to run the pinned CPU scorers again. Source changes stop verification.
