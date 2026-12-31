# Why the Rouen closure codes disappeared

**An editor needs the original heading.** A French passenger notice can describe a closure in its body and identify the affected lift only in the title. In three Rouen incidents the processed feed lacked the code altogether. With the original text, the reader still missed each code. These are two separate failures. Neither provides evidence about how accurately the reader finds a passenger’s replacement lift.

## What reached the desk

We matched four incidents by event number across two archived releases on 30 December 2026 UTC. [The network feed](https://transport.data.gouv.fr/resources/83902?locale=fr) retains the original wording. [The other publisher](https://transport.data.gouv.fr/resources/82677?locale=fr) documents post-processing. We checked the rendered title and body, excluding feed IDs and other metadata. The [fourth notice](rouen-plan.md) concerned an assistance schedule and carried no affected ID.

| Original heading | Code still in processed text | Fits the reader’s ID pattern alone | Exact code linked to the closure in the original |
|---|---|---|---|
| [Joffre-Mutualité](https://www.myastuce.fr/fr/transport-public-info?context=DisruptionDetail&disruptionId=11279) · 1CMR5 | No | No | No |
| [Beauvoisine](https://www.myastuce.fr/fr/transport-public-info?context=DisruptionDetail&disruptionId=11303) · EK653 | No | Yes | No |
| [Théâtre des Arts](https://www.myastuce.fr/fr/transport-public-info?context=DisruptionDetail&disruptionId=11162) · 1CMR4 | No | No | No |

These codes are printed labels. We have no independent asset mapping. Both versions missed all three in the original notices. The comparison cannot identify which upstream transformation lost the codes. In the Joffre case the two sources also [differ about the destination](numbered-validation.md#what-did-a-second-feed-change).

On each of the three original notices, we gave the [editor](../notice_demo.py) a fictional draft directing passengers to the printed code in French and in English. **All six went to manual review. None got a specific warning against that code.** The draft reader recognized EK653 twice and missed both mixed codes twice each. Six more drafts with the unrelated number 82 all yielded the number and a general hold, with no specific warning. No comparison was unavailable. The control says nothing about whether lift 82 exists.

For an editor, the absence of a numbered warning leaves both the lift and the intended destination to be checked against the original. Do not copy a location or infer a usable route from an empty result.

## Where the reader loses the evidence

1. **Code shape.** The [relation reader](../lift_relations.py) accepts a letter prefix, digits and an optional final letter. It does not accept a digit followed by several letters and then another digit. Even the simplest placement fails for 1CMR5 and 1CMR4.
2. **Placement.** The headings put a station, direction and the abbreviation HS between the lift noun and a parenthesized code. Even EK653 never reaches the relation or [document](../lift_document.py) checks as an exact mention. Neither does it form an exact group in the [multilingual reader](../multilingual_review.py).
3. **Status.** The relation reader recognizes the unavailability cue in every body. Its closure pattern misses HS in every title. The body alone supplies no code to attach to that cue. Changing a score threshold cannot recover a missing candidate in these paths.

### Holding the fictional lift and wording constant

The [design](https://github.com/SaiManas2106/detour-loop/commit/2694cfe) fixed 90 constructed examples before the run. The same six IDs occur in every row of each comparison. They include 47, BX47 and EK653 plus three codes with a digit on either side of a letter group. Counts below are exact affected-ID matches.

| Placement after the lift noun | HS | hors service | indisponible |
|---|---:|---:|---:|
| Immediately after the noun | 0/6 | 3/6 | 3/6 |
| In parentheses | 0/6 | 0/6 | 0/6 |
| After a place name | 0/6 | 0/6 | 0/6 |
| In parentheses after a place name | 0/6 | 0/6 | 0/6 |

For the remaining 18 controls, HS before the parenthesized code yielded 0/6. A direct English closure yielded 3/6. A French instruction to use the lift yielded 3/6 in the passenger role. The same three simpler IDs succeeded each time. There were no additional ID predictions.

A [follow-up test](../tests/test_closure_trace.py) outside the planned grid explains an extra failure in the *simple* example `Ascenseur 47 HS.`. The initial match finds 47, then a guard discards it because an uppercase two-letter token follows. Lowercasing HS or adding a colon lets 47 through with the role `other`. Spelling out `hors service` assigns the closure role. The actual titles have the code **after** HS, so this guard alone cannot explain the original failures.

## How widespread is the problem?

Of the 211 passages, 151 Boston passages have no closure reference. Among the remaining 60, 30 explicitly have no affected IDs and 30 contain 38 affected links. The earlier reader matched 3, the frozen reader matched 7, with four gains, no losses and no extra IDs. The 31 remaining misses break down as follows.

| Was the exact code present anywhere in either text check? | Misses | What to investigate |
|---|---:|---|
| No | 28 | 17 on Buenos Aires station boards, 4 in Salvador municipal notices, 3 in Genoa, 3 in Rouen and 1 at [Fuorigrotta](frozen-operators.md). Check input structure and candidate generation first. |
| Yes | 3 | Check which occurrence was found and why its role was lost. |

The two checks examine [relation mentions and document bindings](../tools/reader_coverage.py), only part of the reader. A matching string may refer to a different occurrence. This mixed diagnostic includes known sources and structured boards. It does not estimate future performance. The [passenger target](numbered-validation.md) remains separate.

**Priority for a future model revision.** Preserve original titles beside any processed wording. Test an extractor that keeps a complete mixed code tied to its source span and its heading. Require evidence for each role separately. Challenge it with counts, routes, exits and bay numbers from [the new controls](alert-search-plan.md), then freeze again before testing at different operators. No training, threshold, model or production-input change was made here.

## Verify the findings

Run `python -B tools/closure_trace.py` offline. It verifies the frozen reader, reruns the 90 constructed cases and recounts the [recorded traces](../data/relations/closure-trace.json) against the labels. Add `--captures artifacts` with the original local feed archive and GTFS Realtime bindings to repeat the paired feed, exact-span and editor checks. The public records contain digests, code references, spans and decisions. Raw notices stay outside Git. The [plan](closure-trace-plan.md) distinguishes retrospective diagnosis from transfer testing.
