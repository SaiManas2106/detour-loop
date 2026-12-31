# Two real alternatives and one false fragment

The [December 31 search](copy-labels.md) screened 716 service alerts and identified 52 leads. No new transit operator supplied a verified numbered alternative. A separate search found two such instructions in **facilities notices in Sweden**. Both versions recognized one and missed the other. In Toronto both versions suggested part of a closed lift’s code as an alternative.

[References committed before inference](https://github.com/SaiManas2106/detour-loop/commit/e9843b6) · [First readings](../data/relations/copy-readings.json) · [Unfamiliar transit operators](numbered-validation.md)

## Two languages, one facilities publisher

| Notice | What the source says | Frozen reader | Editor with a draft reusing the closure |
|---|---|---|---|
| [Frescati, 6 September](https://www.akademiskahus.se/en/Campus-Real-Estate/Stockholm/frescati/issues/4215) | 87 unavailable | 87 unavailable | Specific warning on 87 |
| Same incident, 17 September | 87 still unavailable, use 86 if needed | Found 86, missed closure of 87 | Held draft for review without a specific warning |
| Same incident, 25 October | 87 back in service | No closure or recommendation | No draft probe |
| [Norrköping](https://www.akademiskahus.se/campus--fastigheter/linkoping/campus-norrkoping/issues) | H6B unavailable, use H6A | Found closure H6B, missed H6A | Did not recover the exact draft ID, general hold |
| [Freight lift](https://www.akademiskahus.se/campus--fastigheter/linkoping/campus-norrkoping/issues/5145/) | Scheduled work, no lift number | No IDs | No draft probe |

These are five passages from three incidents. Each dated English update is read in isolation. The two Swedish notices are unrelated to the Stockholm outage. The references were AI-assisted and prepared before running either reader.

Both releases made **one correct suggestion, no extra suggestions and one miss**. That is one correct prediction out of one and recall of 1/2. Neither version recovered both sides of either replacement instruction. The earlier reader recognized one of three closure links. The frozen reader recognized two, adding H6B. The draft comparison still missed H6B. Both drafts directing readers to the proposed replacements also received general holds. This is too little evidence to infer performance outside these notices, and facilities are outside the transit target.

## The Toronto error an editor could miss

The [Toronto feed](https://bustime.ttc.ca/gtfsrt/alerts) uses short headings. None of these three notices recommended another lift. Toronto was familiar from [earlier station material](../data/focused-retest.json).

| Station | Printed closure code | Suggested passenger ID | ID recovered from the constructed draft |
|---|---|---|---|
| Museum | 2Y1L | None | None |
| Forest Hill | ELV02-B | None | ELV02 |
| Cedarvale | 06-ELV-B | **06** | 06 and B |

Both versions missed all three closure codes. The frozen desk held each draft, with no specific warning. At Cedarvale it treated the first two characters of a longer equipment label as a separate passenger ID. The fragment was already present in the heading-only prediction. In the description alone the reader returned no passenger ID. The [Rouen investigation](closure-trace.md) found a related problem with mixed codes. The Toronto error adds a false recommendation.

## Does checking the surrounding characters help?

After seeing the Cedarvale result, we [fixed a diagnostic](https://github.com/SaiManas2106/detour-loop/commit/754b94a). Inspect the exact span supporting each passenger ID. Flag a letter or digit directly beside it or across one hyphen or en dash. This can also catch a valid range or list. Keep the original result, including the error.

| Group | Passage count | Correct predictions flagged / correct | Extra predictions flagged / extra |
|---|---:|---:|---:|
| Original panel with Charlotte and Rouen | 211 | 0 / 137 | None predicted in error |
| Boston revisions | 110 | 0 / 51 | None predicted in error |
| Quantity and location controls | 69 | No predictions | No predictions |
| Campus and Toronto supplement | 8 | 0 / 1 | 1 / 1 |

Every prediction had a usable source span. **Only the already known error triggered this check.** A reviewer could see why 06 needs attention, but the diagnostic does not identify the correct equipment or role. The check was designed after observing this example. The groups include related sources and repeated wording. They cannot establish future precision. The live reader, desk behavior and all original scores are unchanged.

## Reproduce

Run `python -B tools/copy_review.py` and `python -B tools/code_spans.py` from the repository root. They check the frozen reader and recount the saved [readings](../data/relations/copy-readings.json) and [boundary observations](../data/relations/code-spans.json). With the archived source files and GTFS Realtime bindings, add `--captures artifacts` to each command for full inference. The [tests](../tests/test_field_loss.py) include a case where two occurrences of the same number have different boundaries.
