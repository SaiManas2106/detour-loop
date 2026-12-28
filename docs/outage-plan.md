# Prospective test on actual outages

The preceding [model test](local-results.md) included navigation guides. This test requires genuine English outage notices, including closures for maintenance, repairs or replacement. The unit is a published notice or an intact outage passage from a larger document. Public agencies or operators absent from previous scored sets are the primary transfer test. Keep familiar operators, third-party copies and non-transit facilities separate. Exclude routine guides and hypothetical examples. Never pool transit and campus performance. A negative-only network can measure false alarms, never precision or recall.

## Baseline and decisions

Freeze the [previous version](https://github.com/SaiManas2106/detour-loop/commit/3861295e7ec23043cc1d7ac2b32a6eeb782cf746) as the comparison. Use the highlighted Llama reader for whole notices. The one-step station prompt has no way to distinguish a broken lift from its recommended alternative in another step. Score model votes alone. Never take the union with the desk rules. Count every explicit alternative or intermediate lift code passengers are told to use. Exclude the failed equipment, status, exit, floor, platform, bus, capacity, inventory, landmarks, staff-only use, negation and conditional reopening. A missing candidate or failed call cannot turn a missed target into a correct answer.

Test a revised Llama prompt and a separate supervised text classifier trained locally on earlier labeled material. Compare each to the prior Llama on identical inputs. Report the desk reader separately for context. Shared candidate detection and literal ID normalization are preprocessing. No postprocessing by the desk's recommendation rules, selective deferral or model-generated IDs. No threshold or prompt adjustment after the test starts. Preserve all first results, including errors.

## Evidence standard

Collectors work independently of model outputs. Seek both named alternatives and difficult controls. Log source, selection and transformations locally. A second AI reading receives text without prior labels or predictions. Resolve conflicts before inference and disclose them. Check for exact and normalized overlaps, group repeated templates, and report how many reference IDs survived a one-per-template check. Publish source pointers, digests and predictions, keeping the notices themselves private. “Unseen” means excluded from the project development data and prompt examples. Public-text exposure in Llama pretraining is unknown.

Report true, extra, missed and lost correct references, precision, recall and descriptive Wilson intervals. A sample passes only with positive references, at least 95% precision, at least the baseline recall and no lost baseline-correct links. Distinguish an improvement from a tie. Neither a small sample nor repeated templates justify a network-wide claim. No automatic change to release decisions, no new subscriptions or paid inference.
