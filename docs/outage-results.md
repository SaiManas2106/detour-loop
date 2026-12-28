# Standalone AI on actual elevator outages

**Release decision, 28 December 2026.** Neither standalone model earned a general 95% precision claim with recall preserved. Keep both out of automatic decisions. The desk continues to use its existing reader. The commands below let an editor inspect either model independently.

## Results that matter for transport

We studied **28 actual transport notices or intact outage passages from 18 publishers**. Only two passages named substitute equipment, two IDs each. The rest were useful tests of false alarms. All 28 were fresh to this project, including some from familiar operators. Airport notices, temporary closures and maintenance announcements are included. These results concern what was written and convey no current travel advice.

| First reading of each sample | Method | Correct | Extra | Missed | Precision | Recall |
|---|---|---:|---:|---:|---:|---:|
| 16 notices, 12 new operators | Earlier Llama | 0 | 0 | 2 | — | 0% |
| Same 16 | Revised Llama | 0 | 0 | 2 | — | 0% |
| Same 16 | Trained linear classifier | 0 | 0 | 2 | — | 0% |
| 5 later notices, 4 new airport operators | Earlier Llama | 0 | 0 | 2 | — | 0% |
| Same 5 | Revised Llama with wider ID detection | 0 | 0 | 2 | — | 0% |
| Same 5 | Trained linear classifier with wider ID detection | 2 | 1 | 0 | 66.67% | 100% |

A dash means zero predictions. There is no precision estimate. Each error is included in the denominator even if the candidate list was empty. On the [first 16](../data/outage-first.json), the original detector could not represent the two three-letter IDs in the [Toronto Pearson advisory](https://cdn.torontopearson.com/-/media/project/pearson/content/airport-employees/airport-bulletins/advisories/g02-2020-a-037.pdf#page=1). Ten notices had no candidate. One long control exceeded the previous model's input limit and counted as a failed reading. We expanded quoted and multi-letter IDs in a [separate version](outage-followup.md). On the **known** Toronto rerun, both classifiers still missed both recommended IDs even when given the candidates.

On the [fresh airport sample](../data/outage-followup.json), the trained classifier correctly identified both alternatives on [page 2 of the Port of Seattle bulletin](https://www.portseattle.org/sites/default/files/2025-02/This%20Week%20%40%20SEA%20%28February%2012%20-%2019%29%20.pdf#page=2). Its only false alert was a concourse letter in [an Atlanta notice](https://www.atl.com/media-center/press-releases/read?id=689a044efc401f0013b4d986). Precision was 2/3 with a descriptive 95% interval of 20.8% to 93.9%. Both true links were in the same bulletin. Llama classified both as incidental. Wider ID detection alone did not resolve the wording.

The other seven transport controls came from operators treated as familiar. On four Australian controls the revised Llama returned no false IDs and the linear classifier added three. On three later airport controls, including two distinct Seattle items from a partial archive, the same methods added zero and one respectively. A sample with no positive examples cannot measure recall.

## Other facilities and contingency guidance

These outcomes are reported separately from actual transport notices. They show why precision alone can be misleading.

| First reading | Earlier Llama | Revised Llama | Trained linear classifier |
|---|---|---|---|
| 16 Canadian campus outages, 9 expected IDs | 5 correct, 3 extra | 5 correct, 0 extra | 5 correct, 2 extra |
| 11 US campus outages, 15 expected IDs | 5 correct, 1 extra | 3 correct, 0 extra | 7 correct, 0 extra |
| 5 [World Trade Center contingency directions](https://www.explorewtc.com/en/local/plan-your-visit/getting-here/elevator-outage-wayfinding-assistance11.html), 2 expected IDs | 2 correct, 2 extra | 2 correct, 0 extra | 2 correct, 5 extra |
| 1 municipal parking item, 2 expected IDs | 0 correct | 0 correct | 2 correct |

* In Canada the revised model raised precision from 62.5% to 100% while retaining five of nine links. The 95% precision interval for five correct predictions is 56.6% to 100%. One disputed notice only described a working lift's coverage. We used the strict label and included the alternative interpretation in the first report.
* On the US campuses the revised model's 100% precision came with **20% recall**, down from 33.33%. The trained model reached 100% precision and 46.67% recall, but lost a previously correct ID, E8. The [predeclared test](outage-plan.md) rejects that loss. Four references from one notice lacked an equipment noun and never entered the candidate set.
* The five contingency pages concern the same equipment and do not document five separate incidents. The parking item comes from an indexed council preproduction page. Neither is included in the transport totals.

## What changed in development

The [earlier prompt](../focused_reader.py) saw the full notice and made a yes/no decision for each highlighted candidate. The [revised prompt](../outage_reader.py) asks Llama 3.2 3B to classify the marked lift in one or more local excerpts as unavailable, recommended or incidental. The shorter context reduces some false alarms but can lose the connection between sentences. The [second model](../lift_classifier.py) uses logistic regression on nearby words, their positions and shared vocabulary classes. It was fit from scratch on 546 earlier or authored examples, including 30 new training exercises. No model weights were downloaded or fine-tuned for Llama.

On the [same 20 earlier Sound Transit examples](../data/outage-development.json), the previous Llama model found six of 20 expected links and added nine false IDs. The revised model found 19 with zero extras. The linear classifier found all 20 with zero extras. These examples informed development. Their scores do not estimate transfer. Earlier files named “test” that now serve as training inputs are listed in the [weight manifest](../data/lift-weights.json).

## Audit and reproduction

We [froze the comparison](https://github.com/SaiManas2106/detour-loop/commit/a1de963) and kept the [first 42 passages](../data/outage-first.json) separate from the [19 new passages](../data/outage-followup.json). The latter report also carries the 42 known reruns, tagged with the prefix `retest_`. The first sample contains 20 actual transport passages, 16 campus notices, five contingency directions and one parking item. The next contains eight actual airport passages and 11 campus notices. Each group retains its full first-pass errors and a one-per-template sensitivity calculation. One template groups whitespace and number variants, so it cannot identify every paraphrase.

Two AI readings, one without initial answers, checked the references. The 61 normalized texts were checked against one another and retained earlier material. Public-text exposure in Llama pretraining is unknown. The search was purposive. Multiple passages may share a station, building, publisher or wording. No human validation or claim of representative sampling. The reported intervals assume independent trials and should be treated cautiously.

Both classifiers share lexical candidate extraction. Neither uses the desk's recommendation rules, user corrections or a union of model predictions. The Llama output is constrained to candidate roles. Its inference ran on an isolated local Ollama process with cloud functions disabled. Local-only experiments required no new paid service. Historical service notices remain outside the repository. Public results include source links, hashes, candidate decisions and scores.

Run the dependency-free classifier with Python from the repository root in PowerShell.

```powershell
'Lift AB09 is unavailable. Please use lift XY04 or XY05 to reach the concourse.' | python -B tools/read_outage.py --model linear
python -B tools/train_lift.py
python -B tools/verify.py
```

The example is fictional. Output includes selected IDs, classifier scores and character offsets. Scores are uncalibrated. For the separate Llama option, use the already installed pinned model with Ollama listening only at `127.0.0.1:23187` and `OLLAMA_NO_CLOUD=1`. Switch the command to `--model llama`. A missing server or failed vote returns a nonzero exit code without substituting a rule prediction. The service used for testing was shut down afterward.

The verification suite regenerates the learned weights and checks the published numbers offline. Local source replay adds `--inputs` to the study scripts and requires the original private snapshots. The public package cannot repeat original-text inference from hashes alone.
