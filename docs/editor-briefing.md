# What changes for a bulletin editor?

A station bulletin is a short passenger notice. An editor needs to find every instruction and catch any conflicting directions before publishing.

## Which fact would an editor see sooner?

Open the [decision exercise](https://saimanas2106.github.io/detour-loop/demo/#decision). At Glen the editor needs both directions and proof of payment. Choose the list that covers both. At Forge try the same check for two successive lifts. The winning search changes.

Each method gets the same two lines of screen space. Both sets were already known before this [paired comparison](directory-plan.md). The reference key scores the lists only after ranking. The 32 development questions are excluded.

| Fictional questions | Answerable | Both complete | Pinecone only | BM25 only | Neither complete | No answer in draft |
|---|---:|---:|---:|---:|---:|---:|
| Earlier 40 | 25 | 19 | 3 | 0 | 3 | 15 |
| Later 45 | 27 | 23 | 2 | 1 | 1 | 18 |
| All 85 | 52 | 42 | 5 | 1 | 4 | 33 |

**47 vs 43 of 52** answerable questions had every fact visible in two lines. All 33 unsupported questions still consume two slots per method. Search results cannot prove a fact is missing. Inspect the complete draft before making that call.

### Every incomplete pair on an answerable question

| Question | Required line absent from Pinecone | Required line absent from BM25 |
|---|---|---|
| glenQ06 | glen09 | glen09 |
| pierQ02 | pier06 | pier06 |
| pierQ07 | Complete | pier07 |
| canalQ04 | Complete | canal09 |
| orchardQ01 | orchard08 | orchard09 |
| orchardQ02 | Complete | orchard12 |
| forgeR01 | forge03 | Complete |
| glenR04 | Complete | glen10 |
| canalR05 | canal09 | canal10 |
| orchardR01 | Complete | orchard08 |

### Does one station explain the difference?

Each row removes that station from both batches together. The same documents can appear in both batches. These omissions test sensitivity within this sample. They provide no independent human timing or new-operator test.

| Station omitted | Remaining answerable | Pinecone complete | BM25 complete | Difference |
|---|---:|---:|---:|---:|
| Canal | 44 | 40 | 37 | +3 |
| Elm | 49 | 44 | 40 | +4 |
| Forge | 49 | 45 | 40 | +5 |
| Glen | 44 | 40 | 37 | +3 |
| Larch | 49 | 44 | 40 | +4 |
| Marsh | 49 | 44 | 40 | +4 |
| Orchard | 44 | 40 | 38 | +2 |
| Pier | 44 | 40 | 37 | +3 |
| Summit | 44 | 39 | 35 | +4 |

## When should the editor stop and verify?

**South Station, 901.** The Simplified Chinese model reading proposed 901. The English reading marked it unavailable. The original source identifies 901 as affected. This was an extraction error. The flag asks a person to check the original. It does not accuse the operator of giving conflicting directions.

The local check groups 77 language views into 14 source events. It flags 8 events for an ID disagreement or missing heading. All 15 views with wrong or incomplete replacement sets belong to flagged events. So do 38 of 46 views with closure errors. At Lynn all eight versions missed the same closure IDs. Agreement alone cannot catch that failure.

Across 3 events, 21 descriptions lack a heading in their language. In 14 views the affected number is absent entirely. Check the original heading separately. Never silently insert another language's text.

This review rule was designed after observing these errors. It cannot change the frozen reader's results. The [locked labels](notice-language-plan.md) come from one historical Boston feed, with AI-assisted interpretation. Repeated language variants do not establish precision on unfamiliar operators.

### Frozen ID extraction on the same captured text

Each group shows correct, extra and missed ID links. Empty denominators remain undefined. English is included in the full group. The other language tags are regional or script variants.

| Views | Replacement before | Replacement frozen | Affected before | Affected frozen |
|---|---|---|---|---|
| all (77) | 20/1/25 P=95.24% R=44.44% | 20/1/25 P=95.24% R=44.44% | 13/0/58 P=100.00% R=18.31% | 17/0/54 P=100.00% R=23.94% |
| en (14) | 10/0/0 P=100.00% R=100.00% | 10/0/0 P=100.00% R=100.00% | 13/0/2 P=100.00% R=86.67% | 13/0/2 P=100.00% R=86.67% |
| other (63) | 10/1/25 P=90.91% R=28.57% | 10/1/25 P=90.91% R=28.57% | 0/0/56 P=undefined R=0.00% | 4/0/52 P=100.00% R=7.14% |
| es-419 (9) | 1/0/4 P=100.00% R=20.00% | 1/0/4 P=100.00% R=20.00% | 0/0/8 P=undefined R=0.00% | 1/0/7 P=100.00% R=12.50% |
| fr-FR (9) | 2/0/3 P=100.00% R=40.00% | 2/0/3 P=100.00% R=40.00% | 0/0/8 P=undefined R=0.00% | 2/0/6 P=100.00% R=25.00% |
| ht-HT (9) | 1/0/4 P=100.00% R=20.00% | 1/0/4 P=100.00% R=20.00% | 0/0/8 P=undefined R=0.00% | 0/0/8 P=undefined R=0.00% |
| pt-BR (9) | 1/0/4 P=100.00% R=20.00% | 1/0/4 P=100.00% R=20.00% | 0/0/8 P=undefined R=0.00% | 0/0/8 P=undefined R=0.00% |
| vi-VN (9) | 0/0/5 P=undefined R=0.00% | 0/0/5 P=undefined R=0.00% | 0/0/8 P=undefined R=0.00% | 0/0/8 P=undefined R=0.00% |
| zh-CN (9) | 1/1/4 P=50.00% R=20.00% | 1/1/4 P=50.00% R=20.00% | 0/0/8 P=undefined R=0.00% | 0/0/8 P=undefined R=0.00% |
| zh-TW (9) | 4/0/1 P=100.00% R=80.00% | 4/0/1 P=100.00% R=80.00% | 0/0/8 P=undefined R=0.00% | 1/0/7 P=100.00% R=12.50% |

## Reproduce

Run `python -B tools/editor_briefing.py` and open `artifacts/Editor-briefing.html`. Use `--check` to compare the export. The page uses archived readings and fictional search questions. No accounts or network calls are needed.

Run `python -B tools/language_queue.py` for the recorded queue, or add `--feed path/to/alerts.pb` for a local GTFS Realtime protobuf snapshot with the optional GTFS bindings installed. The latter compares language fields within each alert and reports original IDs and flags without sending data. Keep private feed results local. The [directory recount](../tools/directory_screen.py) and [language replay](../tools/notice_languages.py) accept `--captures artifacts` only with the original private captures.

Data provided by MassDOT through the MBTA. Historical editorial exercise. No service or travel guarantee.
