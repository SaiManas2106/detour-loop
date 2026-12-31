# Which bulletin line would a search miss?

[Compare the methods in Boston](https://saimanas2106.github.io/detour-loop/demo/#shortlist) · [Check the labels](https://saimanas2106.github.io/detour-loop/verify/#drafts) · [Recount from source](../tools/shortlist.py)

At Maverick, alert 695484 lists elevator 966 as unavailable. The fictional station bulletin says “For step-free entry, use the Lewis Courtyard entrance.” Searching the bulletin for 966, *lift* or *elevator* misses this sentence. The alert heading names Lewis Courtyard. Detour Loop links that place to the lift and holds the direction for an editor.

[![The draft's Lewis Courtyard entrance and elevator 966’s alert heading appear side by side](shortlist.png)](https://saimanas2106.github.io/detour-loop/demo/#shortlist)

## Compare the same 22 sentences

Each method receives the same five fictional drafts and the notices available at the second recorded checkpoint for each station. Nine sentences unambiguously refer to affected lifts under the project labels. An extra line may still deserve a question. The editor can inspect the whole draft.

| First reading list | Lines opened | Clear references found | Other lines opened | Clear references missed |
|---|---:|---:|---:|---|
| Affected lift numbers | 6 | 6 of 9 | 0 | a01, c01, m01 |
| Lift or elevator keywords | 13 | 8 of 9 | 5 | m01 |
| Numbers and local places | 10 | 9 of 9 | 1 | None |
| Add recorded Pinecone leads | 12 | 9 of 9 | 3 | None |
| Add unnumbered equipment mentions instead | 12 | 9 of 9 | 3 | None |

The choice depends on what the editor needs to decide. With the local place list, ten lines cover every clear reference in these examples. An editor looking for indirect descriptions can also inspect the two ranked leads. Neither lead creates a new hold. The original, broader labels include all three ambiguous references, so the same 12 lines cover 12 of 12 under that definition.

## Inspect the exceptions

| Station | Evidence for the editor |
|---|---|
| Maverick | Line m01 names Lewis Courtyard and the heading for elevator 966 names the same place. Line m05 describes a courtyard lift more loosely. |
| Assembly | Line a01 names Revolution Drive. The heading for elevator 719 includes it. Line a04 mentions a paid lobby without naming a lift number. |
| Chinatown | Line c01 names Franklin Street at Downtown Crossing. The heading for elevator 891 identifies that location. A keyword search also opens c02, about a different lift. |
| Quincy Adams | Line q03 says “garage lift.” The local name matches both 806 and 807. Ask which lift the editor meant. |
| Wonderland | The two clear lines name 701 and 703 directly. Searching the numbers is sufficient here. |

## Reproduce the comparison

Run `python -B tools/shortlist.py` from the repository root with Python 3.11 or newer. Add `--json` for the matched phrases and line IDs. No account or downloaded archive is required.

1. For each [Sprite checkpoint](../data/sprite-trace.json), select the latest [notice](../data/advisories.json) published by that moment. Check that both lift outages were in effect in the historical record.
2. Search the [draft](../data/bulletins.json) for whole affected numbers. Separately search for whole words *lift* or *elevator*, including plurals, without regard to case. This keyword baseline is distinct from the separate BM25 question experiment and from the place-plus-word method in the [earlier study](impact.md).
3. Match affected lift numbers and [curated local names](../engine.py). Check each clear place against the actual heading. A name match alone cannot establish an outage.
4. Compare the [recorded review rule](../data/impact.json) with a rule that adds every unnumbered equipment mention. They selected exactly the same sentences here. Check both against the [original and ambiguous labels](../data/retrieval.json).
5. Run `python -B tools/entry_check.py` to cross-check the public demo against the recorded drafts, notice timestamps, headings, ranks and actions.

These are selected examples with project labels. The keyword comparison was added after examining them. No model tuning or new operator evaluation was performed for this comparison. An unfamiliar station needs verified local names. This test measures reading lists, with no estimate of human time saved, fewer publication errors or improved travel.

For a separate test of the connector, [vary the reading limit](https://saimanas2106.github.io/detour-loop/verify/#search) across 85 fictional questions. It compares ranked retrieval with word search. It does not evaluate whether an elevator is currently available.
