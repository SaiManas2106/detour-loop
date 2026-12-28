# Can an editor trust a second reading on this laptop?

**On 54 fresh Osaka routes the reader met the sample target with 11 correct references out of 11.** Only three of the true references had model inputs that never appeared in earlier route tests. The revised local model by itself had 52.38% precision. The previous prompt had 61.11%. Both retained all 11 links. The 95% goal is still open across unfamiliar publishers and ordinary outage prose.

**Decision, 28 December 2026.** Keep the updated English reader in the desk. Keep local Llama as an optional experiment. It can miss real alternatives or label the entrance number as an elevator. It never removes an existing reader link or releases a hold. All model calls used the installed Llama 3.2 3B Q4_K_M on a separate loopback-only Ollama process with cloud functions disabled. No model download, billable endpoint, training or external submission was needed.

## How to read the evidence

Each case is a source passage. One correct link means one distinct lift ID correctly identified for that passage. Repeating an ID within the passage counts once. Precision divides correct links by all reported links. Recall divides correct links by all expected links, including when there was no candidate and inference was skipped. A zero denominator is unmeasured. To reach the [sample goal](local-model-plan.md) a method needs 95% precision or better and must retain every correct baseline ID on the same passages. Tests of entry versus exit have different labels and are reported separately.

Two AI readings, one without the initial labels, checked the ID references before inference. No human or agency certified them. Real examples include routine wayfinding, accessibility guides and outage controls. They cannot establish whether a route is physically accessible, whether an elevator is currently operating or whether public text occurred in model pretraining. “New” refers to the project. Each report includes source URLs or station codes, hashes, expected sets, predictions and errors. The recorded Wilson intervals assume independent trials. Repeated stations, vocabulary and templates make them descriptive only.

## Station routes with the heading intact

The [route protocol](route-plan.md) tested published [Osaka Metro directions](https://subway.osakametro.co.jp/en/station_guide/) separately. The model was asked whether one highlighted code in a route step names a lift. Gate, entrance, platform and line numbers were included as distractors. Identical marked strings shared one inference per sample. The combined method keeps every rule match and only allows a model addition on a literal lift step.

* [Chuo](../data/steps-osaka.json) supplied 14 routes from seven pages. All 38 candidate occurrences were controls. The first experiment had no false alarms. Positive performance was unmeasured.
* [Midosuji and Tanimachi](../data/steps-metro.json) supplied 64 routes on 36 pages before removing six previously seen instances and five duplicates. On 53 distinct routes the [step-aware rules](https://github.com/SaiManas2106/detour-loop/commit/a2134eb605f8a49a4ae4b14ece3f6fdd2de2a591) recovered six of the eight labels the earlier rules missed. Precision was 100% (six of six, interval 61.0% to 100%), recall 75%. Two Esaka steps used a lowercase letter. Annotators agreed after case normalization. Local Llama alone found six and added eight entrance numbers. The same outcomes held on 47 distinct step sequences after removing headings.
* [After fixing lowercase codes](https://github.com/SaiManas2106/detour-loop/commit/c291a6d36d17abf9259eb6099153dae4808062a7), the [known 53 routes](../data/route-metro.json) gave eight correct and zero extra for the reader, eight correct and eight extra for the model. The revised model also added two false positives on [Chuo controls](../data/route-osaka.json). The combined check retained the rule output.

### Final reserved routes

The fixed station list for six remaining lines included 73 line pages. Thirty were excluded under the prior-access rules. We collected 75 directions from 43 pages covering 40 stations. We removed 16 exact overlaps with earlier text and five duplicates within this sample. All [54 remaining directions](../data/route-remaining.json) had matching reference sets after case normalization. Route text and station names were checked against the earlier two samples. The same operator and layout recur, so this is a transfer to new stations in a known format. It cannot certify performance on other agencies.

| On the final 54 routes | Correct | Extra | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Original prose reader | 0 | 0 | 11 | Unmeasured | 0% |
| Previous step-aware reader | 11 | 0 | 0 | 100% | 100% |
| Updated reader | 11 | 0 | 0 | 100% | 100% |
| Earlier Llama step classifier | 11 | 7 | 0 | 61.11% | 100% |
| Revised Llama step classifier | 11 | 10 | 0 | 52.38% | 100% |
| Updated rules with checked model additions | 11 | 0 | 0 | 100% | 100% |

**The reader met the sample target and tied its step-aware predecessor.** The [earlier prompt and prose comparison](../data/steps-remaining.json) ran after the final model assessment on identical input. The prompt change cost three extra false positives without improving recall. Neither Llama version was promoted to the desk. All eleven expected IDs came from nine positive routes at three stations and represented six distinct station and label pairs. The precision interval for 11/11 is 74.1% to 100% even before accounting for that repetition. No model addition improved the reader. Among 45 distinct sequences after removing headings, the model still gave nine extras and the reader gave none.

There were 181 candidate occurrences and 75 distinct model prompts with no failed calls. The [overlap audit](../tools/step_overlap.py) found **38 previously unseen marked inputs**. For a conservative sensitivity check, remove a candidate ID from a route's expected and predicted sets if any marked occurrence of that ID was used in either earlier route study. Keep all misses with no candidate. This leaves only three true links. The reader found all three with no extras. The model found all three with two extras. The small denominator prevents a general 95% reliability claim.

## From unconstrained answers to source evidence

The [original prompt](https://github.com/SaiManas2106/detour-loop/commit/b5200fe28e3e133707fb4ec8db433bbbaa0389ef) ran on [37 passages from eight publishers](../data/local-first.json). Only three passages directed a traveler to a named lift. They were airport or coach directions. The rules found all three but raised three false alarms from station listings. Llama found all three with 60 extras, **4.76% precision**, ten unusable responses and only two valid exact answers. The public file replaces unrelated generated strings with distinct placeholders so an invented contact detail cannot be republished. A similar Magical Shuttle instruction appeared in discovery. [Excluding that passage](../data/local-audit.json) leaves two correct IDs and 59 extras for Llama, two correct and three extras for the rules.

The [next comparison](grounded-plan.md) asked only about literal ID candidates. The original 37 are development data from here on. On the [rerun](../data/grounded-retest.json) the revised rules kept the three IDs and removed all three false alarms. The binary model rejected all three true links. Thirty passages carried no candidate and required no call.

| First use of each new passage | Expected IDs | Earlier reader, correct / extra | Tested rules, correct / extra | Local model, correct / extra | Calls |
|---|---:|---:|---:|---:|---:|
| [Six new publishers](../data/grounded-confirm.json), six passages | 3 | 1 / 5 | 1 / 5 | 1 / 0 | 7 |
| [Tokyu Hotels](../data/grounded-extra.json), 12 Shibuya routes | 8 | 4 / 0 | 4 / 0 | 3 / 0 | 6 |
| [SBB](../data/focused-final.json), five passages at Bern | 2 | 2 / 0 | 2 / 0 | 2 / 0 | 2 |
| [Tokyu Bus and Osaka Metro](../data/focused-transit.json), three passages | 4 | 2 / 0 | 2 / 0 | 0 / 0 | 2 |

The first two rows used [one binary decision per ID](https://github.com/SaiManas2106/detour-loop/commit/fa073ca1a6ff4c5ea7c1a456382448882922c778). The six publishers include a car hire company and a shuttle map. The collector had disclosed some locations and the presence of numeric labels. The Shibuya passages are hotel directions from a station. The last two rows used the [highlighted ID prompt](https://github.com/SaiManas2106/detour-loop/commit/3a313e717e748ba450def2372ef8495b608ccab7). SBB is a new agency. **Both correct IDs were alternatives in the same [Bern instruction](https://www.sbb.ch/en/travel-information/stations/find-station/bern-station/bern-station-description.html)**. Four controls had no candidates. The sample precision interval is 34.2% to 100%. The Japanese sample includes a new publisher at a familiar station. No model additions changed the rule output in these four first readings.

**Known rerun only.** Brackets around numbered alternatives, nearby boarding instructions and letter-first route steps restored eight missed links. Bare directory rows and truncated identifiers stopped four false alarms. On the [same 63 passages](../data/local-audit.json) the desk moved from 12 correct, eight extra and eight missed to **20 correct, four extra and zero missed**. Precision rose from 60% to 83.33% and recall from 60% to 100%. All four extras come from [one KLIA shuttle map](https://mopklia.com.my/static/pdf/MOP_Shuttle_Bus_Schedule_100221.pdf#page=2). The collector treated the map as descriptive. The second reader counted four options for reaching a level. With that interpretation the result is 24/24 with no extras. The application preserves these possible directions for the editor. We kept the stricter score primary.

## The missing heading problem

The [BART protocol](direction-plan.md) removed the operator's entry and exit headings from 44 reserved station pages. Two independent extractions agreed. Of 142 eligible bullets from 43 pages, 123 full texts were distinct, one overlapped discovery and one remaining body had both labels. The [first run](../data/directions-first.json) therefore scores 123 labels in 122 unique instructions.

| Method | Correct | Extra | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Literal cues | 87 | 0 | 36 | 100% | 70.73% |
| Local model | 89 | 23 | 34 | 79.46% | 72.36% |
| Model on unresolved instructions | 97 | 22 | 26 | 81.51% | 78.86% |
| Exploratory entry-only additions | 96 | 0 | 27 | 100% | 78.05% |

The final row is [post hoc](../data/local-audit.json). Every false addition in the first combination was an exit. Only allowing entry additions recovered nine correct labels without a false addition on those same instructions. This needs a new test. For one example per distinct six-word opening the initial combination gave 42 correct, eight extra and 12 missed. Preserve the published heading whenever possible. There is no automatic heading replacement.

## Reproduction

Run `python -B tools/verify.py` from the repository. It checks stored predictions, recalculates metrics and rebuilds the offline demo without contacting a model. Each study also supports `--inputs` locally for the original passages and browser checks where applicable. The complete passenger text stays out of Git. The public package can verify numerical consistency but cannot independently repeat original-source inference without the same snapshots.

The device configuration, model digest, prompts, examples and schemas are versioned with the [local reader](../local_reader.py), [binary verifier](../grounded_reader.py), [highlighted verifier](../focused_reader.py) and [step classifier](../route_steps.py). For a clean local run with the pinned model already available, isolate Ollama on `127.0.0.1:23187` with `OLLAMA_NO_CLOUD=1`. The capture commands deliberately refuse to overwrite a first run. A different machine can produce different answers even with fixed options. No model is required to use the desk.
