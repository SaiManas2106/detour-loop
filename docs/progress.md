# Follow the changes

The [copying experiment](field-loss.md) exposed a blind spot in the metric. A body-only copy preserved all 51 passenger links in 110 Boston revisions while losing 96 specific warnings. The [December 31 checks](copy-results.md) also exposed a partial ID in Toronto. A separate diagnostic flagged that fragment. The model and earlier scores remain frozen.

The [structured lift comparison](board-review.md) addresses an earlier gap between a general hold and an equipment-specific warning. The operator’s two reports have the same 115 lift identities in different orders. The private editor can now distinguish the one changed report from continuing stops and unresolved IDs.

The project starts with a plan and a hypothesis. Each version below records a decision that changed because of evidence. The links point to the measured runs. No fine-tuning, selection or prompt adjustments on an already scored example can count as a new first result.

| Milestone | Evidence | What changed |
|---|---|---|
| Initial [editorial problem](plan.md) | Five archived incidents, one version at a time | An editor can hold affected bulletin sentences and reopen them when notices change. |
| [Archive transfer](new-sample.md) | 33 expected links found, two expired targets retained | The engine excludes elapsed targets. Open-ended notices remain uncertain. |
| [Second archive test](confirm-results.md) | 24 of 25, no extras | A heading-only instruction was missed. The fallback reads the heading when the body is blank. |
| [Connector](search-quality.md) | Hybrid search ranked 8 of 10 difficult answers first versus 7 for text search | The connector still suggested answers on unsupported questions. Search only proposes a review. |
| [English challenges](language.md) | First runs matched 32/48, 35/48 and 63/80 exact ID sets | Each set was written independently. The difference across sets is not a controlled growth estimate. |
| [Same 80 messages](language.md) | The numeric reader matched 30, literal matching 32 and contextual rules 63 | Precision 78.1%, recall 90.9%. Editors can correct an extraction without changing the source. |
| [Private integration](verification.md) | Twenty decisions and version digests reproduced using a live Sprites connector | The historical review is independently runnable offline. |
| [Human evaluation](editor-trial.md) | Two balanced forms, no participants yet | Measure the cost of checking suggestions and whether they improve decisions. |

## Transit-only transfer and conflicting alternatives

[The transit study](transit-results.md) separates operator announcements from municipal works and entrance closures. The [first reader](https://github.com/SaiManas2106/detour-loop/commit/4cc2c7d) found all 22 operator references but introduced two false alarms. The [field revision](https://github.com/SaiManas2106/detour-loop/commit/bc6f89a) added a warning for the same ID appearing as both affected and recommended. The [map revision](https://github.com/SaiManas2106/detour-loop/commit/d04c210) preserved printed groups and removed a false prediction in a new municipal notice. Three further railway controls had no named alternatives. The 95% transfer objective is still open.

## Named alternatives at new publishers

[Four consecutive studies](agency-transfer.md) preserved both failures and gains. The [first revision](https://github.com/SaiManas2106/detour-loop/commit/c1ddf88) lost recommendations in tables. The [structured model](https://github.com/SaiManas2106/detour-loop/commit/6d8e355) missed printed ranges. The [group model](https://github.com/SaiManas2106/detour-loop/commit/d46ccbf) missed all ten alternatives in a Milan snapshot. The [layout model](https://github.com/SaiManas2106/detour-loop/commit/c31b252) reads equipment status on each part of the trip. It found both substitutes at two additional Milan stations and all five in a separate small test of new facility publishers. The latter tied the last two readers. [Inspect individual predictions and the test for lost IDs](../data/layout-transfer.json).

## Standalone models on outage notices

[The plan](outage-plan.md) compares each model by itself. We [trained an offline classifier](https://github.com/SaiManas2106/detour-loop/commit/ec129f1) and [froze a new Llama prompt](https://github.com/SaiManas2106/detour-loop/commit/43014e2) before opening the first 42 passages. The [first run](../data/outage-first.json) exposed missing three-letter identifiers. A [candidate expansion](https://github.com/SaiManas2106/detour-loop/commit/0e2c09b) and [19 additional passages](../data/outage-followup.json) showed that identifying codes and interpreting them are separate problems. The trained classifier recovered both Seattle alternatives, misclassified an Atlanta concourse and lost one previously correct campus ID. [Review the release decision](outage-results.md).

## Local model and unfamiliar operators

The [local comparison](local-results.md) began with [a fixed plan](https://github.com/SaiManas2106/detour-loop/commit/cb3e51146dd19d132559bf4ca6242da68b2292be). The first on-device model returned 60 extra lift IDs across 37 passages. The [directory check](https://github.com/SaiManas2106/detour-loop/commit/37239b5d536fb9564a6c615d23f87122bb0edd9f) removed three false alarms from the existing reader. The [next reader](https://github.com/SaiManas2106/detour-loop/commit/3a313e717e748ba450def2372ef8495b608ccab7) recovered bracketed options and adjacent boarding instructions. We published [the Swiss and Japanese readings](https://github.com/SaiManas2106/detour-loop/commit/ada89e083a8902585cab1e7a3e6fa3b383291ab8) before supporting letter-first lift steps.

On [53 new Osaka routes](https://github.com/SaiManas2106/detour-loop/commit/88efe01e26f8299d385dd0f7c2871acb00e149e9) the step reader found six of eight with zero extras. The [last revision](https://github.com/SaiManas2106/detour-loop/commit/c291a6d36d17abf9259eb6099153dae4808062a7) recovered the two lowercase codes on those same routes. On another 54 distinct routes the two versions tied at 11/11. Llama still produced ten false positives. A separate [walkthrough fix](https://github.com/SaiManas2106/detour-loop/commit/163ebd0dfcc4c43a606c4f465180e34f6484ecef) keeps the restore action visible when opening the tour and notice tab together.

## Search across unfamiliar drafts

We [locked the comparison](https://github.com/SaiManas2106/detour-loop/commit/1c7c9a58c677852d6f594ffe5f0e417a464181ea) before scoring. The [station filter](https://github.com/SaiManas2106/detour-loop/commit/4a81abed5653fbf00d62ad07e62e1cf82a813ab4) increased recall from 28.57% to 57.14% on five new stations. A [further revision](https://github.com/SaiManas2106/detour-loop/commit/cbee83f717cc2f4f3c5628010ef0cb9b3c5644ce) fixed the known examples. On [45 new prompts](unfamiliar-drafts.md#follow-up-result-and-release-decision), it lost precision against the station filter. The [desk](https://github.com/SaiManas2106/detour-loop/commit/95dfd5700cfc16e313c20e85188ce130277ec430) now shows unfiltered results first. Inspect the [recorded error](station-search.png), then [edit a local copy](draft-trial.png).

## What changed when we tested real notices

[GitHub history](https://github.com/SaiManas2106/detour-loop/commits/main/) · [Plan frozen before testing](precision-plan.md) · [Evidence screen](evidence.png)

| Version | First result or retest | Decision |
|---|---|---|
| [5513d91](https://github.com/SaiManas2106/detour-loop/commit/5513d91e35fd253e9217674f15586c9557f0207a) | Retest on the same 80 authored messages. Correct links rose from 50 to 55 and extras fell from 14 to zero. | Freeze before reading the new agency sample. |
| [73d1ab0](https://github.com/SaiManas2106/detour-loop/commit/73d1ab03b24a48b6cd968e4301fb8e32974e8f69) | [215 real advisories](agency-evaluation.md), 171/173 with no extras. Both versions tied. | Fix two missed steps in multi-lift trips. |
| [d0d7d46](https://github.com/SaiManas2106/detour-loop/commit/d0d7d46c0f3e6a1b88d31fd866d9b4d9fab87694) | The same 215 now match, including both missed steps. | Remove the source ID for the next test. |
| [adc28eb](https://github.com/SaiManas2106/detour-loop/commit/adc28eb8aae8ee6a783968dc858c65e186a78b76) | [12 network notices](network-study.md), 11/11 plus one closed elevator. Precision fell short at 91.67%. | Preserve this error. Investigate a location phrase that separates an ID from its status. |
| [188f6e8](https://github.com/SaiManas2106/detour-loop/commit/188f6e8b2b4aac8d6c4b4b1b4feb82ef6fea693e) | Rerun on the same 12 removes the extra link and keeps every correct suggestion. | Freeze again before scoring 57 whole notices. |
| [5aa8f50](https://github.com/SaiManas2106/detour-loop/commit/5aa8f502b12c1af66db9c9d47d69d9991ae73b2d) | [57 full notices](whole-study.md), precision rose from 88.89% to 100% at 100% recall, with 16 positive links. | Keep the 22-notice wording audit visible. Both versions tied when repeated sentences were excluded. |
| [68d1743](https://github.com/SaiManas2106/detour-loop/commit/68d1743e5dc7b19026ff239beeddd2a73f131eca) | Three first runs in the desk. Browser and Python checks cover 553 records. | Show which cases are now familiar and why the 95% target remains uncertain. |
| [3e7963e](https://github.com/SaiManas2106/detour-loop/commit/3e7963e74c1c5bb8bf209b4a2bcfbf04c1a6b968) | [Separate blind review packets](human-review.md) and paired scoring against the same answers. No human sessions yet. | A solo dry run is possible. Independent label validation and editor effort are separate questions. |

## Transfer to Sound Transit and search failure analysis

| Stage | First evidence | Change or remaining limit |
|---|---|---|
| [Initial 20 notices](https://github.com/SaiManas2106/detour-loop/commit/7aa57e21e5111511aeeb216cf927085dffa279f8) | Seven missed garage lift IDs | [Read letter prefixes and lists](https://github.com/SaiManas2106/detour-loop/commit/133fafcf1e1d57cff011ba1f07cb5fee80bf1bd8) before testing other stations. |
| [22 notices at new stations](https://github.com/SaiManas2106/detour-loop/commit/d783b64d78f015115b835c0ef75bc5315419bc05) | 15 correct, two extra, 88.24% precision | [Separate the next step number from the elevator](https://github.com/SaiManas2106/detour-loop/commit/cc2f357df8acd419c754e4353fedae9b90c1e448). |
| [20 unseen alerts on new archive pages](https://github.com/SaiManas2106/detour-loop/commit/093aae1b1cbddadf8cc714f2e885cef3b865e3a6) | 20 correct, one extra, 95.24% precision and 100% recall | [Repaired the remaining status error](https://github.com/SaiManas2106/detour-loop/commit/0da311de37b4f518350dc48238904978ba798153) after scoring. All positives at three prior stations. [Selection details](cross-agency.md). |
| [30 new Pinecone prompts](https://github.com/SaiManas2106/detour-loop/commit/c5732747f0d17fcd76c2a780bf8c7a57f84f59e4) | Strict matching preserved just 2/25 target lines | Revised the filter before the [next 20 prompts](https://github.com/SaiManas2106/detour-loop/commit/eb81d37641667a75db8c5e5927b17b184e44c180). Recall still fell from 80% to 53.33%. |
| [Current desk](https://github.com/SaiManas2106/detour-loop/commit/84518c690bcd430a665ea86026a2107d7ed6f097) | [Known rerun](search-quality.md) recovered 69/70 target lines | Display all original results beside suggestions. Start a [separate pilot](volunteer.md) on historical Boston notices. |

## Which changes held up on new material?

The [next test plan](next-transfer.md) separates the [operator results](operator-results.md) from [search](search-quality.md). Keep the original result visible for each correction.

| Before inspecting each new set | First observation | Resulting decision |
|---|---|---|
| [Atlanta and London](https://github.com/SaiManas2106/detour-loop/commit/f946549976301276afd4808970fe59142216666b) | Four exact-set errors on 22 examples | Read single-letter names and distinguish ride counts. Preserve hyphens between numbers. |
| [32 synthetic signs](https://github.com/SaiManas2106/detour-loop/commit/6dcc6d845300c34ed1cde8dd57667f265070340c) | 20 of 20 directions recovered, three extras | Recognize future service and directly withdrawn instructions. |
| [25 additional searches](https://github.com/SaiManas2106/detour-loop/commit/c4601669b54717c931f592c4b2e9342e51a0a3a8) | One fewer unsupported result than the prior selector, all 19 previous correct hits kept. Raw top two still found 22. | Highlight labeled omissions in the evidence view. Keep every original line accessible. |
| [174 reserved Delhi stations](https://github.com/SaiManas2106/detour-loop/commit/e453852898682f995c0774db1881dd678f6ef45b) | 264/269 directory IDs with no extras. Five prior correct links lost. | [Fix omitted cells and trailing qualifiers](https://github.com/SaiManas2106/detour-loop/commit/6e107bd6074ed9c53271af6fe0546fe2fda27e02). No inference of availability. |
| [Interactive check](https://github.com/SaiManas2106/detour-loop/commit/ecf9e191cb948ebb2574b74726deaddb17820d60) | Similar names can refer to distinct equipment. A wrong merge can manufacture a loop. | Let reviewers compare IDs against a pasted directory row without changing holds. |

## Verify the history

From a trusted full clone, run `python -B tools/check_history.py`. This [optional check](../tools/check_history.py) retrieves the original Python reader and rule file from each of four fixed commits into an isolated temporary directory. It compares all 284 baseline predictions and all 284 first-test predictions with the stored results. It requires local Git history. For a source ZIP, run `python -B tools/verify.py` instead to reproduce the measurements from the included rule snapshots.

## Publication history

The first 26 commits were created locally. Before the first public push, GitHub noreply metadata replaced the private email. All 26 file trees, commit messages, author and committer names, dates, and ordering were checked against the originals. The IDs below connect early evaluation notes to their public commits. Subsequent commits use public IDs directly.

| Original short ID | Public commit |
|---|---|
| `840b9f3` | [`6c4ae38`](https://github.com/SaiManas2106/detour-loop/commit/6c4ae38482a7c060bd566f212f56974056af8102) |
| `f60b87e` | [`75d15c3`](https://github.com/SaiManas2106/detour-loop/commit/75d15c31d598288dfc4b73710c752a489680ae6e) |
| `ec387b8` | [`2364591`](https://github.com/SaiManas2106/detour-loop/commit/23645917bcb3367c69f52f901cf187f135da4eda) |
| `ff4e4a5` | [`27c6177`](https://github.com/SaiManas2106/detour-loop/commit/27c6177f6f3b9da682756d5442c17a0c0aaef818) |
| `1a59f76` | [`7766e74`](https://github.com/SaiManas2106/detour-loop/commit/7766e74d8c2a593c43c6c472441a3f0dbcd71889) |
| `d15e724` | [`c3d7135`](https://github.com/SaiManas2106/detour-loop/commit/c3d71357b8adbcc7f41c256e9b4d5b7b72606fd7) |
| `1aab671` | [`0efe0c9`](https://github.com/SaiManas2106/detour-loop/commit/0efe0c9ad67ddd0c955ca2d5fec405e39f9146bc) |
| `ce72c6e` | [`24a0d86`](https://github.com/SaiManas2106/detour-loop/commit/24a0d86ad8fe7350edb2ce25c677e7ad4a4178e6) |
| `15fe3c1` | [`5c93617`](https://github.com/SaiManas2106/detour-loop/commit/5c936177ac9e3fa24ff15b19421eead7c523dced) |
| `b9713a0` | [`2c1db96`](https://github.com/SaiManas2106/detour-loop/commit/2c1db96c07e5d9b70a7123d9cfb834cd4f30a6b8) |
| `3840ad2` | [`07f1800`](https://github.com/SaiManas2106/detour-loop/commit/07f180033f9ee753752ad60fa3766ba55fa40a92) |
| `9a98b2b` | [`109f2ea`](https://github.com/SaiManas2106/detour-loop/commit/109f2eaf7596ff90e4386029811f1e7e33548d25) |
| `7d8afe5` | [`8b13e5c`](https://github.com/SaiManas2106/detour-loop/commit/8b13e5ce61f6ce444f32835cbffbc94681aa6002) |
| `3dc45d9` | [`a36e7b7`](https://github.com/SaiManas2106/detour-loop/commit/a36e7b7200611ffb5ab9f5cefa60730a839364c0) |
| `a0eaed4` | [`d042f30`](https://github.com/SaiManas2106/detour-loop/commit/d042f30c4b4bad851f85825997f327d40bd219d7) |
| `c76e513` | [`aeb6176`](https://github.com/SaiManas2106/detour-loop/commit/aeb61760928e939dfd4d9f11c98d08b5cf447e74) |
| `c5f1283` | [`cbd2921`](https://github.com/SaiManas2106/detour-loop/commit/cbd2921456ffe0d3efdb702d402398f3a3e1e580) |
| `aecf564` | [`5e803f9`](https://github.com/SaiManas2106/detour-loop/commit/5e803f91628f6e111954578db984ab2efd0f0092) |
| `751dda0` | [`34e067c`](https://github.com/SaiManas2106/detour-loop/commit/34e067ccc17dd340713588f1ce2f57264cfa468d) |
| `c8d8a92` | [`b9ba745`](https://github.com/SaiManas2106/detour-loop/commit/b9ba745068fa07edb5a470b2d1301a55532fa0b0) |
| `6cea080` | [`d0ea9ca`](https://github.com/SaiManas2106/detour-loop/commit/d0ea9caf22ac1ffcbd5a01231d9584b55dd14d56) |
| `61593ce` | [`b950c9c`](https://github.com/SaiManas2106/detour-loop/commit/b950c9ccfcecbc1437a463a53a2c98a2c484254b) |
| `f49e712` | [`08b6ff6`](https://github.com/SaiManas2106/detour-loop/commit/08b6ff6345f0b5db4ff86c38cde1b6f6aa163ba0) |
| `d284132` | [`2720629`](https://github.com/SaiManas2106/detour-loop/commit/2720629ff18686a4f66c597733484e88c718246f) |
| `18978eb` | [`98a6f88`](https://github.com/SaiManas2106/detour-loop/commit/98a6f88da09f8f64e10357e433f665aa5cb1ad28) |
| `5b5a165` | [`e9e2389`](https://github.com/SaiManas2106/detour-loop/commit/e9e2389a0a8291d571e4c7c5f75e8ec8a13ad41f) |

## From a ranked list to an editorial decision

A second notice pushed a relevant draft sentence down to third place at each of two stations. The [original measurements](retrieval.md) are preserved. [Eight comparable policies](impact.md) show how the extra review question changes when ambiguous lines count. The [revised shortlist](https://github.com/SaiManas2106/detour-loop/commit/ae4a245) recovers both examples. A simple digit-free lift rule tied it. The [interactive desk](https://github.com/SaiManas2106/detour-loop/commit/4d8cdba) lets readers inspect each sentence and reconsider the labels.

The [warning check](https://github.com/SaiManas2106/detour-loop/commit/344ee79) separates direct prohibitions from suggestions under a detour heading. The [bounded cache](https://github.com/SaiManas2106/detour-loop/commit/12e19e5) reuses the text reading and recomputes all time checks. [Six paired runs](../data/workload.json) compared all 8,664 hourly outputs. These improvements were tested locally.

## Following a source over time

[The audit](revision-audit.md) tested exact publication, start, end and withdrawal boundaries. The [first run](https://github.com/SaiManas2106/detour-loop/commit/3271cd0) distinguished 133 timing changes without a new notice. The [desk](https://github.com/SaiManas2106/detour-loop/commit/9d47bcc) shows which sources changed between observations.

The [updated-text study](updated-text.md) fixed labels in [9f71e67](https://github.com/SaiManas2106/detour-loop/commit/9f71e67). Keeping the previous lift list would have missed nine changes. The desk and local reader tied. Familiar Boston language limits the generalization claim.

## Following a detour across notices

[The new comparison](context-results.md) uses [precommitted labels](https://github.com/SaiManas2106/detour-loop/commit/d39206a) and [first predictions](https://github.com/SaiManas2106/detour-loop/commit/5eb6d46). The [desk](https://github.com/SaiManas2106/detour-loop/commit/a95084d) shows how four number matches in the Dortmund archive narrow to one pair at the same station. Reviewing the original highlights revealed a missing opening-hours condition in Nuremberg. The [fix](https://github.com/SaiManas2106/detour-loop/commit/f9aa863) keeps the entire condition and preserves the first result for comparison.

## Checking omitted exits and unfamiliar numbers

[The transfer audit](role-results.md) keeps separate [first readings](../data/role-results.json), [corrections](../data/role-retest.json) and a [later four-passage test](../data/location-verify-first.json). A [real municipal example](exit-comparison.png) shows what the editor can verify before shortening a bulletin. [The identifier check](../data/id-swaps.json) changes numeric labels on 65 familiar passages, holding the wording fixed. These comparisons do not yet establish precision on additional operators with numbered alternatives.

## Comparing two captures of one status page

We [split the Prague stations](https://github.com/SaiManas2106/detour-loop/commit/908b228) before testing the guides. The [first reading](https://github.com/SaiManas2106/detour-loop/commit/e53b0fc) found 64 of 73 indexed lifts at reserved stations. A [retest](https://github.com/SaiManas2106/detour-loop/commit/45d9022) recovered the nine missed references without losing any of the original matches. The [desk comparison](network-watch.md) retains all five additional numbers for investigation. The underlying reports do not supply a numbered substitute lift, so they cannot settle the cross-operator precision question.

## Measuring copied lift numbers

The [evaluation plan](copy-check-plan.md) preceded both batches. A [first repair](https://github.com/SaiManas2106/detour-loop/commit/18365e4) separated physical landmarks from instructions. The [later first reading](../data/copy-confirm-first.json) still missed a Korean instruction and one member of a Japanese pair. A [small model and rules](https://github.com/SaiManas2106/detour-loop/commit/16115a0) recovered both on retest. The [new exercise](copy-decisions.md) shows exactly which editorial errors changed. A [source history check](../tools/operator_gate.py) also catches prior directory exposure and familiar operators reported under new hosts.

## When the only number belongs to the outage

The [six-feed collection](https://github.com/SaiManas2106/detour-loop/commit/6e081ba) supplied 42 explicit outages. A separate [Boston first run](https://github.com/SaiManas2106/detour-loop/commit/3c2ed89) exposed one false recommendation and one missed ID. The [repair](https://github.com/SaiManas2106/detour-loop/commit/9ce954f) preserves the input offsets and shows which reported outage number a draft copied. We locked the [later sample](https://github.com/SaiManas2106/detour-loop/commit/42d14ac) and [earlier extension](https://github.com/SaiManas2106/detour-loop/commit/359da60) before measuring confirmation. The [scale test](https://github.com/SaiManas2106/detour-loop/commit/c47f124) and [paired control](https://github.com/SaiManas2106/detour-loop/commit/e346d4a) quantify the change in decisions. [Try both outcomes](feed-results.md) and see why the one numbered recommendation that survived strict confirmation at a familiar operator cannot establish transfer to new operators.

## When matching the list is insufficient

The [first reading](https://github.com/SaiManas2106/detour-loop/commit/dca44ec) recovered four of ten unnumbered directions. A [maintenance error](https://github.com/SaiManas2106/detour-loop/commit/ec150ff) also promoted the lift under repair. The [first revision](https://github.com/SaiManas2106/detour-loop/commit/ea80334) recovered the six missing instructions and separated the two lift roles.

[Four more metro articles](https://github.com/SaiManas2106/detour-loop/commit/5258860) exposed a larger gap. The [first run](https://github.com/SaiManas2106/detour-loop/commit/8431e51) missed all 12 lift recommendations in Italian. The [next revision](https://github.com/SaiManas2106/detour-loop/commit/271ee00) recovered the numbers, kept four sequences separate and flagged both staff restrictions. [See the sources and retest](unnumbered-results.md). The [volunteer comparison](https://github.com/SaiManas2106/detour-loop/commit/0439f56) is fixed separately so later fixes cannot change what the original readers predicted.

On 29 December we [fixed the labels and draft edits in advance](https://github.com/SaiManas2106/detour-loop/commit/bbbce7c). The [first run](https://github.com/SaiManas2106/detour-loop/commit/a2d3b80) preserved two false passenger recommendations for moving goods. The [next version](https://github.com/SaiManas2106/detour-loop/commit/e8a6896) corrected both on retest and located changed directions in four of four scripted edits even when every ID matched. [Six rail controls and the separate building test](purpose-results.md) leave the independent precision target open. A [private Sprite rerun](verification.md#29-december-2026) after [d18e058](https://github.com/SaiManas2106/detour-loop/commit/d18e058) reproduced all 62 candidate scores and checked both additional editorial reviews.

The [review queue](https://github.com/SaiManas2106/detour-loop/commit/38615ec) separates changes to wording from checks on timing. The [two-year comparison](attention.md) keeps unchanged withdrawals out of the default baseline. That choice explains why the difference is much smaller in 2021.

After the [Blackfriars check](https://github.com/SaiManas2106/detour-loop/commit/86a91c4), [twenty locked directions](https://github.com/SaiManas2106/detour-loop/commit/600ba11) exposed [eight deferrals](https://github.com/SaiManas2106/detour-loop/commit/34c0302) at a familiar operator. The [repair](https://github.com/SaiManas2106/detour-loop/commit/bb38d61) retained 55 numbered recommendations across 62 known notices. [See the evidence and scope](steps.md).

## When a draft sends passengers to the wrong lift

The [plan and source labels](https://github.com/SaiManas2106/detour-loop/commit/333b6b1) preceded a [first reading](https://github.com/SaiManas2106/detour-loop/commit/55712f5) that missed one of two lifts in Seoul. The [repair](https://github.com/SaiManas2106/detour-loop/commit/8030ab1) recovered it on retest. Both versions already distinguished 132 simulated swaps in Boston. The [follow-up](https://github.com/SaiManas2106/detour-loop/commit/4487fca) checked three harmless rewrites per notice. The [desk](https://github.com/SaiManas2106/detour-loop/commit/5447482) now compares prose and shows the conflicting roles without manual ID entry. [See the four draft variants and limits of the evidence](prose.md).

## When the numbers match but the directions change

The [first comparison](https://github.com/SaiManas2106/detour-loop/commit/ebebe9b) missed 73 scripted changes on 35 Boston notices. [Comparing instructions within each direction](https://github.com/SaiManas2106/detour-loop/commit/9e1fe09) caught all 73 on retest. On Sound Transit edits the desk [showed 6 of 12 changes](https://github.com/SaiManas2106/detour-loop/commit/bc9bc38). The [revision](https://github.com/SaiManas2106/detour-loop/commit/faba575) showed all 12 and kept movement checks visible. On five Odakyu and Seibu notices, [9 of 14 details](https://github.com/SaiManas2106/detour-loop/commit/9891b36) appeared on the first attempt and [14 of 14](https://github.com/SaiManas2106/detour-loop/commit/8f8a853) on retest. [Review the controls, demo and limits of these results](instructions.md).

## When a loop begins between publications

The [study plan](https://github.com/SaiManas2106/detour-loop/commit/db77347) separated unfamiliar Danish status entries from the Boston timing comparison. The [first run](https://github.com/SaiManas2106/detour-loop/commit/ae5ba45) missed the two unavailable lift IDs at København Syd. The [status check](https://github.com/SaiManas2106/detour-loop/commit/414b24e) flagged both on retest. No replacements were specified. The [schedule replay](https://github.com/SaiManas2106/detour-loop/commit/1f49fc3) covered 19 pairs and the [interactive comparison](https://github.com/SaiManas2106/detour-loop/commit/de61d5c) shows how the result changes when an editor responds late. [Inspect the controls and calculations](recheck.md).

## When the second closed lift appears in the draft

The [regional plan](https://github.com/SaiManas2106/detour-loop/commit/f85aafe) and [first reading](https://github.com/SaiManas2106/detour-loop/commit/da4afa7) exposed six missed warnings on paired closures in the Sound Transit archive. [Binding the status to the list](https://github.com/SaiManas2106/detour-loop/commit/4f85942) recovered all six. The [locked follow-up](https://github.com/SaiManas2106/detour-loop/commit/edd2f55) had no new positive transit recommendations. In the [separate invented cases](https://github.com/SaiManas2106/detour-loop/commit/e9cf468) one word order caused 24 misses. The [word order repair](https://github.com/SaiManas2106/detour-loop/commit/d2d3d30) recovered those IDs and two in a known hospital notice. [Try the comparison](https://github.com/SaiManas2106/detour-loop/commit/7d85dad) or [read the source breakdown](regions.md).

## When a familiar paragraph becomes wrong

The [14-passage plan](https://github.com/SaiManas2106/detour-loop/commit/6ce5b4d) and [initial results](https://github.com/SaiManas2106/detour-loop/commit/ba3d282) exposed nine missed recommendations. [Binding letters to travel instructions](https://github.com/SaiManas2106/detour-loop/commit/108f144) recovered them on the same passages. The [frozen follow-up](https://github.com/SaiManas2106/detour-loop/commit/c6e6e03) and [first results](https://github.com/SaiManas2106/detour-loop/commit/2af9b56) preserve the missed floor option and two restrictions. The [paragraph comparison](https://github.com/SaiManas2106/detour-loop/commit/ca0d0a7) sent every matching paragraph to review. The [offline exercise](https://github.com/SaiManas2106/detour-loop/commit/e368784) shows what changes when the full header stays in the draft. The [last two station sources and eight controlled patterns](https://github.com/SaiManas2106/detour-loop/commit/c9abcf4) produced [one missing location and no errors on the invented variations](https://github.com/SaiManas2106/detour-loop/commit/7bcfa88). [See the operator results](passages.md) · [Try the decision](carryover.md)

## When a repair date moves forward

A revised campus bulletin reversed the recommended lift for December 22–30, nine calendar dates. The [plan](https://github.com/SaiManas2106/detour-loop/commit/3943eef) and [initial readings](https://github.com/SaiManas2106/detour-loop/commit/1c36a45) preserve three missed recommendations. [Keeping each role with its dates](https://github.com/SaiManas2106/detour-loop/commit/82110d7) recovered the three on retest, with no change across 828 earlier readings. The [follow-up plan](https://github.com/SaiManas2106/detour-loop/commit/4df0509) and [results](https://github.com/SaiManas2106/detour-loop/commit/088f462) show that a condition and multiple restrictions still went undetected. The [interactive example](https://github.com/SaiManas2106/detour-loop/commit/260cc29) makes the change in roles visible. [Check the timeline, denominators and outstanding errors](windows.md).

## When a draft drops the condition

The [test design](https://github.com/SaiManas2106/detour-loop/commit/c11ec11) and [baseline](https://github.com/SaiManas2106/detour-loop/commit/3bb7d3c) preceded the [conditional and closure changes](https://github.com/SaiManas2106/detour-loop/commit/8ff469a). A [comparison fix](https://github.com/SaiManas2106/detour-loop/commit/7c5a14a) kept the older direction checks working. The [12-passage follow-up](https://github.com/SaiManas2106/detour-loop/commit/15f81da) yielded [one additional correct warning and one newly held condition](https://github.com/SaiManas2106/detour-loop/commit/12976f6). Four affected IDs and two conditions were missed. The [interactive example](https://github.com/SaiManas2106/detour-loop/commit/b82653e), [omission plan](https://github.com/SaiManas2106/detour-loop/commit/7031088) and [draft results](https://github.com/SaiManas2106/detour-loop/commit/9230ba3) show why matching lift numbers alone cannot settle the decision. [Review the full comparison](qualifiers.md).

## When matching lift numbers hide a changed instruction

The [access plan](https://github.com/SaiManas2106/detour-loop/commit/1e6ce6c) and [earlier reader](https://github.com/SaiManas2106/detour-loop/commit/80c1dc9) preceded the [ID, place and audience checks](https://github.com/SaiManas2106/detour-loop/commit/f127bec). The [new source list](https://github.com/SaiManas2106/detour-loop/commit/7d82411) preceded [scoring](https://github.com/SaiManas2106/detour-loop/commit/c5e13f2). [Two examples](https://github.com/SaiManas2106/detour-loop/commit/acf0ef7) show a switched passenger group and a changed platform. The [report](access.md) separates four familiar scripted omissions from the fresh 15-passage test. Two new conditions were detected. Numbered recall was unchanged and a freight instruction remained a false positive.

## Separate work instructions from passenger advice

The [initial plan](passenger-plan.md) tested an editor’s ability to distinguish staff use, loading and a passenger escort. The [first sample](passenger-followup.md) reduced extra passenger IDs from four to one. The reader still confused one loading instruction with a passenger direction. On the [next mixed sample](contexts-followup.md), an interval no longer produced a false recommendation. One freight suggestion and six missed passenger IDs remained.

We [froze the third reader](https://github.com/SaiManas2106/detour-loop/commit/bc15ac8) and [registered 16 additional passages](https://github.com/SaiManas2106/detour-loop/commit/c7e6aac). Against the original reader, complete passenger lists rose from 2/6 to 4/6 with no extra IDs. All three new transit sources in that sample lacked a numbered replacement. The [full results](passengers.md) retain the failed location, condition, closure and freight checks. Try [the mobile example](passenger-mobile.png) to see the editor’s decision.

## December 29, 2026 · Freight, eligibility and location checks

The [first revision](https://github.com/SaiManas2106/detour-loop/commit/32b4725) kept table headings with their rows, separated destinations from lift locations and retained access requirements. The [first independent follow-up](layout-followup.md) exposed false passenger suggestions on goods and worker instructions. It also exposed two missed campus outages. We preserved the [original scores](../data/assistance-layout-results.json).

The [second revision](https://github.com/SaiManas2106/detour-loop/commit/113704e) improved those same passages and kept the printed identifier in a prior alias conflict. On the [next 17 new publishers](roles-followup.md) both versions found only 1 of 18 intended passenger IDs, with two extra. The [review guide](layout.md) shows those limitations and the new [phone exercise](layout-mobile.png). The editor can inspect unlabelled numbers in context. No manual cue counts as an automatic result.

### December 29 · Checking what transfers across publishers

The [reader](https://github.com/SaiManas2106/detour-loop/commit/4333f9c) now connects a lift to its own heading and action. The [first comparison](clause-transfer.md) recovered one more of 21 passenger IDs on 17 new publishers, with four extra and no change to the number of complete lists. All seven conditions were missed. Neither transit control named a substitute lift. The cue baseline matched all recorded readings.

An [overlap audit](../tools/clause_novelty.py) exposed a weakness hidden by the shared vocabulary. Withholding entire families and matching classifier inputs together produced 63 errors in 292 authored phrases. Fourteen were staff instructions read as passenger directions. The original measurements remain in the history. We fixed a separate regression in closure and range handling and verified the same saved field predictions.

### December 29 · Keeping passenger and work directions separate

The [frozen reader](https://github.com/SaiManas2106/detour-loop/commit/ad7df93) follows changes in audience and repeated lifts across a short set of instructions. We [registered 25 passages](handoff-followup.md) before scoring. On 22 new publishers, correct passenger IDs rose from 9 to 13 with two extras in both versions. Six of 11 positive passages matched every annotated field, up from four. All six access conditions were missed.

The [field comparison](handoff.md) identifies which changes mattered, including where simple rules tied the learned selector. The standalone report now shows the staff and passenger occurrences separately, with an explicit review message when a unit serves both purposes.

### December 29 · Keeping the lift tied to its starting point

The [earlier comparison](arrival-plan.md) could detect swapped IDs. It treated dropped approach labels and harmless line reordering alike. The [interactive example](arrival.md) shows those decisions separately on desktop and phone. In 72 fictional comparisons, the desk explained 36 changes or omissions and recognized 36 preserved assignments. All retained human review.

We [registered the next 16 passages](arrival-followup.md) after freezing the reader. Both versions found the same six of seven passenger IDs at ten new publishers and missed all five conditions. The revised desktop and offline views show the limitation. For paragraphs with unresolved entrances, a separate local check highlights the words an editor should compare. This was added after the field test and receives no credit in it.

### December 29 · How much to open before copying a sentence

The [recorded search comparison](review-depth.md) lets an editor inspect all 85 questions and six different lists. On the follow-up set the combined pairs covered all 27 answerable questions with 23 fewer lines than always opening three. Pinecone tied at the same list size per question. Two earlier examples still lacked evidence. The demo shows both missing facts and questions no draft can answer.

After a [development retest](paragraphs.md), we registered 18 more passages and preserved both readers’ first results. On twelve new publishers, both had 13 correct IDs, one extra and three misses. Only one of six access conditions triggered a hold. A later local safeguard caught four extra suggestions across three passages, including two related sources. It changed no suggestions on 1,021 earlier texts. This check still needs fresh evaluation.

### December 29 · Which steps depend on access?

The [frozen revision](instruction-results.md) recovered three additional IDs and flagged five additional conditions on 18 familiar passages. The same test on 22 newly collected passages yielded no improvement. The two new transit outage notices named no alternative lift ID. Later checks separate sign codes and credential requirements. The [54 scripted changes](../tools/scope_stress.py) are regression tests.

The [business exercise](evidence-trial.md) now models reading the rest of the draft. The 23-line advantage over starting with three falls to 12 on 45 fictional questions under selective checking and to zero under full review. Two counterbalanced forms let volunteers check six decisions privately. No human performance claim follows from scripted checks.

### December 29 · Can the backup fail too?

The [free-text comparison](conditions-results.md) caught 13 of 14 conditions in development, up from two. It did not improve the first readings at 10 new publishers. We kept both results and added an [independent review sheet](field-review.md).

[Busan’s operator-labelled plans](busan.md) supported a separate test on 72 reserved station names. The detour field reader matched all 641 category decisions. The strongest simple rule missed two related staff cases. The new simulation shows 84 pairs with source references, two cross-line questions and a [sensitivity check](../data/busan-review.json) for joins that ignore the journey.

The [first multilingual freeze](multilingual-results.md) recovered four missing Korean lift IDs in development and one ID in a new indexed caption. [The next freeze](linked-results.md) recovered three further IDs on one new guide. Access conditions remained the larger gap. The [assistance pass](actions-results.md) recovered six of ten previously missed conditions and just one of six on fresh operator pages. The [publisher sensitivity check](../tools/transfer_summary.py) shows why none of these gains supports a broad performance claim.

The [five-draft exercise](draft-shift.md) turns one of those gaps into an editorial choice. Two extra reviews reveal two deleted instructions. The [private paired form](field-panel.md) separates first readings from later repairs and human disagreement from system errors.

### December 29 · What is an extra check worth?

The [next 20 transport sources](advice-results.md) exposed a tradeoff. Linking a passenger need to a nearby action raised correct referrals from four to seven of 14. Simple keywords found all 14 at the cost of three unnecessary checks. An optional prompt leaves the automatic decision intact. On [19 different publishers](cues-results.md), eight extra checks found three more instructions. Five Swedish and Danish passages were still missed.

We froze a Scandinavian check on invented examples before collecting [16 new sources](nordic-results.md). Six of 11 instructions now triggered holds, up from zero. The [interactive policy comparison](draft-shift.md#compare-real-passenger-guidance) shows the cost of surfacing three more. The two remaining Norwegian misses are reasons to continue the routine source check. We observed no time saving. None of the three assistance rounds supplied new numbered alternatives.

Across all six rounds, a facilitator can check how many of the 95 versions still need a second reading without looking at the votes. The scorer distinguishes improvements from reversals on agreed answers. Software checks and public pilot codes cannot replace independent judgments on those sources.

### December 29 · Which prompts can the editor trust?

A [Norwegian assistance check](priority-results.md) surfaced three of six instructions as holds and left three for optional review. One fewer facility description entered the queue. Excluding two airlines leaves only one useful hold out of four instructions. The new comparison in **Review five drafts** lets an editor see both results.

A second question was whether the same logic works on a detour for a rider who needs a lift. Only one of [five quoted Oslo passages](detour-controls.md) reached the editor initially. After adding checks for travel actions, all five produced a hold in development. On [eleven new publishers](travel-results.md), both additional holds involved building entrances. One caught an instruction the earlier queue missed. There was no improvement on the transport subset.

The numbered outage evidence remains insufficient. The archive retains missed Japanese replacement IDs and the missed Albany warning. The [offline two-reader check](field-panel.md) now distinguishes useful and unnecessary prompts using only matched, definite independent judgments. The focused Norwegian session has twelve passages. We report no participant results from software checks.

The [first 19 publishers](works-results.md) exposed missing Japanese closure warnings and indirect Norwegian instructions. The [next 16 publishers](dated-results.md) tested dated rows and boarding limits. Against the starting version, the editor queue retained eight useful Norwegian passages and dropped two unnecessary prompts. The last step alone improved one hold and two warnings. Each of those gains disappears if the contributing publisher is excluded. We still have no new qualifying transit replacement IDs in either round.

### What survived the next two changes of publisher?

We [froze the first update](https://github.com/SaiManas2106/detour-loop/commit/df27fb8) before looking for more examples. The [21 new publishers](banks-results.md) exposed two missed Japanese closure lists and a Norwegian access barrier. The [follow-up](sections-results.md) recovered those cases during development. Among the 22 later publishers, a single boarding restriction moved from a prompt to a hold. All 14 useful Norwegian passages were referred before and after. Neither endpoint of a Japanese range was recognised. Two new rail operators supplied useful controls. Neither provided a numbered replacement direction.

The combined changes preserved the three earlier operator replacement IDs, gained four useful referrals across the 197 earlier passages and dropped none. The [private paired review](field-panel.md) now supports long lists, 204 passages and thirteen languages. Browser rehearsals tested the form without participant data.

## December 30 · Printed ranges and shared roles

The [range comparison](ranges-results.md) records two freezes and two later source registrations. When a draft names 7 and a Japanese notice closes 4 through 12, an editor now sees the conflict and the original interval. Circled labels keep their printed positions. Freight instructions and rotating work schedules caused four false suggestions in the first reading. A follow-up removed those four on replay, and replaced a single suggested endpoint with the printed group.

On the 14 later direct publishers the reader still referred all seven Norwegian instructions. It showed one additional upper-floor restriction within an existing hold. Neither version caught the four Japanese access conditions. The civic-centre reprint demonstrates why the tool must show the relevant dates. One lift is both a replacement and a later work item. Neither version established which phase applied. The offline review form passed with 245 passages. No time savings or independent accuracy are inferred from those checks.

## December 30 · Rotating closures and date swaps

[Compare the source and draft](phases-results.md#try-a-date-swap) with the same two IDs and reversed dates. The editor sees both missing assignments. Checks cover duplicate phases, reordering, undated alternatives, misleading counts and overlapping days. The two versions each caught 120 generated date swaps.

The [first comparison](phases-results.md#two-first-readings) showed no gain on nine primary publishers. The follow-up held seven additional facility conditions at 14 further publishers. It missed the three transport conditions and all seven affected IDs. A section number still produced a false passenger suggestion. Removing four capacity-only examples leaves three additional holds. The private form covers 268 passages in 13 languages. Neither sample contains the numbered operator substitutions needed to validate the precision target.

## December 30 · From the notice to the editor’s decision

The [public guided review](https://saimanas2106.github.io/detour-loop/demo/) opens with the two Boston instructions, tests a second closure in Busan, rechecks an edit locally and shows the saved search results. The complete review desk remains available. The [longer guide](../RESEARCH.md) preserves the experiments and their limitations.

The [equal-length comparison](impact.md#how-much-should-i-open-first) shows four questions where at least one of the searches missed a step. The new page rebuilds from the current replay. A freshness check rejects stale exports. The offline browser test covers the four steps and the return from the desk at five widths from 320 to 1,366 pixels. The [Pages release](https://github.com/SaiManas2106/detour-loop/commit/eb9190d14062d6077cfb71a550171db013ba990c) added just the demo. The original volunteer page and the new demo matched their expected bytes when fetched without credentials. Keyboard checks include lift directions and decision announcements in forced colors. These are engineering checks. Independent editor decisions remain unmeasured.

A [fresh Sprite run](verification.md) of [29a9643](https://github.com/SaiManas2106/detour-loop/commit/29a96432545b4c38a91fccf317911e17039ce06d) reproduced 20 observations, the two additional review prompts and all 62 candidate ranks and scores. The public HTML matched the clean laptop build and the private Sprite build. The original trace is unchanged.

## December 30 · Make the results inspectable

The [fifth step](https://saimanas2106.github.io/detour-loop/demo/#impact) lets an editor inspect all 22 sentences from five fictional drafts. The 12-line shortlist includes all 12 original references. Counting only clear references leaves nine useful lines and three extra questions. A [fresh paired replay](impact.md) confirmed identical engine decisions at 8,664 hourly checks. The demo shows each of the six earlier timing pairs separately from the editorial workload.

We committed the [comparison plan](https://github.com/SaiManas2106/detour-loop/commit/f3b7e71) before replaying 268 familiar passages across 13 languages. All three fields matched the project labels in 226 readings, up from 128 across earlier versions. Seven passenger lift IDs returned and one was lost. The [full comparison](field-panel.md#what-changed-across-the-268-passages) separates these results from operator outages. Each example in [the language view](https://saimanas2106.github.io/detour-loop/demo/#languages) links to a pinned source note.

The [updated demo](https://github.com/SaiManas2106/detour-loop/commit/241eeb09bb01fe9f16cbff39aee45c4417510d4d) passed the signed-out checks. Only the demo HTML changed on Pages. The [original Sprite recording and volunteer page](verification.md) are unchanged.

## December 30 · Let the editor judge the evidence

[Choose between two lists](https://saimanas2106.github.io/detour-loop/demo/#decision) before revealing the search method. Try the first five cases or select any of the 85 original evaluation questions. The page highlights the required evidence, reveals the next lines on disagreement and offers all twelve draft sentences. No answers leave the page.

In each batch the [conditional third line](second-look.md) retained every required line found by always opening three while showing 23 fewer sentences at first. The comparison also runs with local word search first. It tied on the later batch. The [live page](https://github.com/SaiManas2106/detour-loop/commit/b85006f929230812e5fe883ac5a9409ae058dbc1) passed the signed-out checks. The volunteer page and recorded Sprite inputs are unchanged.

The [separate outage check](authority-check.md) added Hungarian and Swedish authority notices and a new Chinese notice from a familiar operator. No track, date or ordinal became a recommended lift. Both readers missed a direction to the opposite lift. No named replacement qualified for measuring transfer.

## December 30 · When a lift has no number

The [reader comparison](location-transfer.md) now checks the printed place before leaving the decision with an editor. The [guided ticket hall](https://saimanas2106.github.io/detour-loop/demo/#location) lets reviewers move a lift, erase its location or keep it in any of nine languages. On the [42 controlled edits](impact.md#when-the-only-clue-is-a-landmark), the number of specific problems explained rose from two to 28.

The [first outside check](wayfinding-results.md) found no initial transfer gain. A comparison against longer archived texts caught an embedded repeat. The revised reader recovers the missed street and footbridge in a retest. A [new group locked after revision](wayfinding-confirmation.md) gave three exact locations in five instructions, up from zero. It includes a city notice about a familiar rail network. Two entrance descriptions were unresolved at that point.

An end-to-end regression found a separate problem on a Boston passage with a number and a landmark together. The [repair](https://github.com/SaiManas2106/detour-loop/commit/4b0789e) preserves the matched status for a wording-equivalent copy without weakening the human hold. All 792 prior comparisons passed again. The [private comparison](location-review.md) separately tests human decisions with and without highlights.

## When holding a draft is not enough

A [planned revision](closure-transfer.md) recovered the two Japanese entrance descriptions and two previously missed closure IDs in a retest. Four of 1,388 earlier readings changed. In a separate [controlled demonstration](https://saimanas2106.github.io/detour-loop/demo/#closure) the editor gained a specific warning in 24 of 48 drafts, with no incorrect reuse warning on the other 24.

The [next 15 passages](closure-results.md) included two new ferry operators. Only one venue location improved. Two numbered alternatives and the closed lift at one terminal were still missed. All seven follow-up drafts went to manual review. Preserve those first results. This exposed errors in grouped IDs, reversed word order and contrasting locations. The [private paired exercise](location-review.md#compare-decisions-privately) now counts improvements, mistakes and the presentation order separately.

The [equipment role model](relations.md) now reads grouped IDs on either side of the noun, separates offers from closures and gives a reason on all seven ferry drafts. Six additional passenger links and ten affected links were recovered on the familiar archive. The [next 16 passages](relations-field.md) exposed false suggestions across headings. Document structure raised the passenger count from five correct with two extras to eleven with none on retest.

On [151 historical Boston notices](lamp-wording.md), both releases found all 124 links including one self-reference. [Changing line breaks](reflow.md) then exposed a failure that clean text concealed. The reader now reconnects a probable soft wrap and keeps the original highlighting coordinates. First readings, retests and new operator observations stay separate.

In the [65 additional widths](reflow.md#all-65-additional-widths-scored-once) the minimum precision rose from 79.27% to 96.88%. Recall improved at every width. The two individual losses remain documented. The operator question is separate. A frozen test still needs multiple new operators that direct passengers to a numbered substitute.
