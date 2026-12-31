# Does the discounted ticket answer the rider’s question?

A draft confirms that students get a discount. That answers **whether it exists**. It leaves **how much** unresolved. Ask the second question about the same sentence and the trial points to the line with the percentage. An editor can check the price, the qualification rule and the booking conditions separately.

## Try it in a minute

Run these commands from the repository root with Python. The five fictional examples use [recorded local scores](../data/semantic-fare-demo.json) and make no network requests.

```sh
python -B tools/review_question.py --example discount
python -B tools/review_question.py --example amount
python -B tools/review_question.py --example proof
python -B tools/review_question.py --example inclusion
python -B tools/review_question.py --example booking
```

Read the **current editor** first. Then inspect the **experimental fare check**. Both show the source lines. Nothing is approved, published or saved. With [the two local models](request-review.md), use `--stdin --models <directory> --fares` with the same JSON input as `--intent`. The [newer intent check](detail-review.md) now supplies the current editor view. The optional `fare_trial` field adds the proposed view and two flags, `prior_prompt` and `proposed_prompt`. The display compares `editor_prompt` with `proposed_prompt`. The original `prior_prompt` is fixed to this study’s reference. The old trial remains separate from the active editor.

## Release decision

**Keep the fare check opt-in.** In the fresh six-operator test it produced five fewer false prompts, but one useful warning disappeared. The total number of useful warnings stayed the same because a different warning was gained. Neither 95% precision nor retention of every previous useful warning was achieved. This is a question–passage review test. It cannot establish rider safety, editor time saved, lift detection accuracy or live retrieval quality.

| Frozen test | Questions sampled | Clear pairs in primary analysis | Useful warnings | False prompts | Precision | Recall | Lost / gained useful |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Broad fare topics, first candidate](fare-plan.md) | 94 | 51 | 23 → 24 | 4 → 5 | 85.2% → 82.8% | 45.1% → 47.1% | 1 / 2 |
| [Separate concession screen, first candidate](discount-plan.md) | 25 | 20 | 10 → 12 | 4 → 2 | 71.4% → 85.7% | 50.0% → 60.0% | 0 / 2 |
| [Fresh topics, stricter candidate](fare-recheck-plan.md) | 82 | 53 | 31 → 31 | 22 → 17 | 58.5% → 64.6% | 58.5% → 58.5% | 1 / 1 |

Each row compares the [same original check](../answer_roles.py) with one frozen proposal. The first two studies tested [the policy recognizer](../fare_policy.py). A group discount was taken as evidence for a return-ticket discount in the first test. The [stricter proposal](../fare_guard.py) checks product, rider and booking channel together and requires agreement on rank for a new comparison. The first two studies were available during its design. Only the third tests this proposal on new sources. These results must stay separate.

The first screen included 62 matches and 32 controls. The 25 clear controls stayed at ten useful warnings and two false prompts. Of the 76 clear pairs overall, only three asked primarily about discounts. Their one useful warning disappeared and false prompts stayed at one. That limited coverage was why the separate concession screen was registered before either result was known. On the nine clear questions primarily about discounts in that second screen, useful warnings stayed at five and false prompts fell from four to two. The other eleven clear questions mentioned concessions while asking about other facts.

## Where the change helped and where it failed

The new test had 58 screen matches and 24 controls. Five matches and four controls had ambiguous evidence, two direct answers or no direct answer. They remain in the [key](../data/fare-recheck-key.json). The 20 clear controls had seven useful warnings and one false prompt with either method. Across **all 73 clear pairs**, useful warnings stayed at 38, false prompts fell from 23 to 18, precision rose from 62.3% to 67.9% and recall stayed at 52.1%.

| Primary question topic across all 73 | Clear pairs | Useful warnings | False prompts | Lost / gained useful |
|---|---:|---:|---:|---:|
| Discount | 11 | 9 → 8 | 8 → 5 | 1 / 0 |
| Fare inclusion | 3 | 1 → 2 | 0 → 0 | 0 / 1 |
| Eligibility | 6 | 4 → 4 | 2 → 0 | 0 / 0 |
| Booking | 31 | 15 → 15 | 10 → 10 | 0 / 0 |
| Other | 22 | 9 → 9 | 3 → 3 | 0 / 0 |

- **Discount codes.** In `nyc-4`, the weaker passage explained how to request a code without locating it inside the portal. The stricter check treated that as sufficient to remove a price warning. The previous warning was useful by the passage label even though its reason was imprecise. [NYC Ferry](https://www.ferry.nyc/about/faq/)
- **Inclusions.** In `mag-15`, the comparison pointed the editor from a promotion to the actual contents of a vehicle fare. [Magnetic Island Ferries](https://magneticislandferries.com.au/frequently-asked-questions/)
- **Booking.** A needless prompt about a cancellation disappeared in `mag-11`. A new distraction appeared in `wight-14` when general pass restrictions outranked an answer about booking accessible travel. [Wightlink](https://www.wightlink.co.uk/faq/tickets)

Of the 17 screened false prompts, 13 came from detail checks and four from passage comparisons. The same mechanisms caught 19 and 12 insufficient answers respectively. Disabling either would discard useful signals. Six existing false prompts disappeared and one new one appeared. Omitting NYC Ferry leaves only one net false prompt saved. Omitting each domain in turn gives precision between 62.2% and 70.3%. These are sensitivity checks on the same data. The samples are small, clustered and deliberately challenging.

At the current 31 useful warnings, meeting the precision target would allow **at most one false prompt**. The next test should distinguish finding a code from redeeming it, and compare the specific ticket product and service before suggesting another passage. Keep these cases for regression tests and collect fresh data before making another performance claim.

## Reproduce the evidence

```sh
python -B tools/fare_audit.py
python -B tools/fare_eval.py
python -B tools/discount_eval.py
python -B tools/fare_recheck.py
```

The audit verifies the pinned records, counts lost warnings individually, removes each source in turn and checks 1,994 selections on 145 practice questions. Each study command prints its own operator and topic results. Add `--online` to a study command to reconstruct inputs from the published FAQs and replay decisions using recorded scores. Add `--models artifacts/semantic79` with local model files to recompute scores as well. If a source changes, reconstruction stops. Unchanged offline records remain available. Full pages, private drafts and model weights are excluded from Git.

The [first freeze](https://github.com/SaiManas2106/detour-loop/commit/f373fc5) preceded both [primary](https://github.com/SaiManas2106/detour-loop/commit/cd70981) and [concession](https://github.com/SaiManas2106/detour-loop/commit/dfb7f61) keys. The [second freeze](https://github.com/SaiManas2106/detour-loop/commit/67857fb) preceded the [six-domain key](https://github.com/SaiManas2106/detour-loop/commit/b6817ef). Each key was committed before scoring. The six-domain sample excluded all 1,207 earlier normalized questions. Unseen here means absent from prior project panels. Pretraining exposure is unknown. The questions are published operator FAQs with project-assigned labels. There was no independent human adjudication.

A positive is a request to recheck an insufficient proposed answer. Each question is tested twice, once per proposed passage. Its rival is the highest-ranked other answer from the same page by BM25. Precision divides useful warnings by all warnings. Recall divides useful warnings by insufficient proposals. The primary panel requires exactly one direct and one insufficient answer. Across all 164 proposed passages including exclusions, 43 of 80 insufficient answers were flagged with either check. Warnings on 79 direct answers fell from 27 to 22. Five sides had uncertain labels. The test measures whether the editor was prompted, independent of whether the reason was correct.

With the original local archives, `python -B tools/fare_audit.py --local artifacts` also reproduces the failure categories and development replay. On 415 previously seen clear public pairs, precision rose from 89.9% to 93.0% and recall from 59.8% to 60.5%. The fresh results show why those figures cannot be used to predict performance at another operator.

### Operator and program pages

- [First panel](../data/fare-panel.json) uses [Alameda CTC](https://www.alamedactc.org/programs-projects/studentpass/faq), [Cheshire West and Chester](https://www.cheshirewestandchester.gov.uk/residents/transport-and-roads/public-transport/concessionary-travel/concessionary-travel-faqs), [Nightjet](https://www.nightjet.com/en/buchung/faq/buchung-im-nightjet.html), [Wantas RORO](https://wantasroro.com/info/faq), [East Coast Heritage Rail](https://eastcoastheritagerail.com.au/frequently-asked-questions-faqs/), [SkyDrive](https://www.skydrive.co.nz/help/), [City Sightseeing Oxford](https://www.citysightseeingoxford.com/info/frequently-asked-questions/) and [Steam Dreams](https://steamdreams.co.uk/frequently-asked-questions/).
- [Additional discount panel](../data/discount-panel.json) uses [Airtrain](https://www.airtrain.com.au/contact-us/frequently-asked-questions/), [GoTriangle](https://gotriangle.org/faqs/), [Trailways](https://trailways.ca/faq/fares-discounts-ticketing-rules/) and [SimplyGo](https://www.simplygo.com.sg/faqs/cards-and-charms/simplygo/simplygo-concession-cards/).
- [Fresh panel](../data/fare-recheck-panel.json) uses [NYC Ferry](https://www.ferry.nyc/about/faq/), [Magnetic Island Ferries](https://magneticislandferries.com.au/frequently-asked-questions/), [Wightlink](https://www.wightlink.co.uk/faq/tickets), [BC Ferries Connector](https://bcfconnector.com/travel-information/), [Snow Express](https://www.snowexpress.co.uk/faqs/) and [North Shore Airport Service](https://www.nsas.com.au/faqs/).
