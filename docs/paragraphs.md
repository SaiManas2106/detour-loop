# Can the reader keep the right lifts and the conditions together?

[Plan](review-depth-plan.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/b6d21c6) · [Sources](paragraph-sources.md) · [Labels before scoring](https://github.com/SaiManas2106/detour-loop/commit/6c91d00) · [First readings](https://github.com/SaiManas2106/detour-loop/commit/1293d97)

**No measured gain on new publishers.** Both versions returned 13 correct passenger IDs and one extra, missing three. Precision was 13/14 (92.9%) and recall was 13/16 (81.25%). The target of 95% precision remains unconfirmed. Just six of nine passages with passenger IDs had exactly the right set. One of six access conditions triggered a review hold. A complete ID set can still be unsafe to copy.

## What changed before the field test

The [reader](../paragraph_reader.py) distinguishes an ordinal floor destination from a lift number, keeps an explicit fallback conditional, and tracks short blocks of driving, registration or goods directions. It can ask for manual review when several starting points appear in a paragraph without a clear assignment. It never uses the identity of a publisher as a feature. The fitted weights stayed fixed.

On [16 familiar development passages](../data/assistance-paragraphs-retest.json), correct IDs rose from 11 to 14 out of 14. The extra suggestion disappeared. Conditional holds rose from one to six out of seven. The reader recognized one cargo reference. Both versions missed all three warnings, both location checks and both restoration cases. Those results helped design the rules.

The archive comparison covered 1,005 earlier distinct texts from 113 local files. Passenger IDs and warnings stayed unchanged, with additional context for three texts. Six earlier control suites stayed stable. The Boston check retained 188 correct IDs and 132 warnings. These are regression checks.

## Before any repair to the new passages

We froze the reader, selected and labeled 18 additional passages and saved the first comparison. These targeted examples have AI-assisted reference labels. There was no independent annotator. Publishers are separate from transit operators, and station or venue overlap matters. The two versions gave the same ID counts and conditional hold counts on each group.

| Group | Passages | Correct | Extra | Missed | Exact positive passages | Conditions held |
|---|---:|---:|---:|---:|---:|---:|
| New publishers, original page or inspected PDF | 8 | 11 | 1 | 1 | 5/7 | 1/4 |
| New publishers, indexed excerpts | 4 | 2 | 0 | 2 | 1/2 | 0/2 |
| All new publishers | 12 | 13 | 1 | 3 | 6/9 | 1/6 |
| Related venues, feeds or operator | 6 | 5 | 3 | 0 | 2/3 | 1/3 |
| All sources including comparisons | 18 | 18 | 4 | 3 | 8/12 | 2/9 |

* The [festival guide](https://umanitoba.ca/st-pauls-college/sites/st-pauls-college/files/2026-04/know-before-you-go-the-herons-journey.pdf#page=1) recommended 6 and 4 and mentioned work on 5. The reader included 5 and missed the work warning. A separate walking guide for the same theater repeated this error.
* The hospital legend lost 5 and the university route guide lost 1 and 2. The indexed university excerpt accounts for two of the three misses. On original pages and inspected PDFs alone, both precision and recall were 11/12.
* The reader added context on the entrance example at Jordan Hall. Both versions already held it. That is the only conditional hold among the twelve new publishers.
* Both readers treated two lifts in loading directions as possible passenger lifts. Both caught one of three warning IDs across all 18 passages. The single correct warning came from a previously seen transit operator.

**No new transit operator here supplied an eligible outage with a numbered alternative.** The Shoreline North alert had the same operator and wording as a prior example. The two readers recognized 1, G1 and G2 and the warning for 2. Neither held the entry condition. The venue results cannot support a claim about unseen transit agencies.

## How the editor handles the failure

After keeping those first readings, we added an [editorial check](../entry_review.py) to the local desk and the `copy` command. It flags a suggestion when its ID also appears in explicit work wording, or when the instruction appears under a bounded loading heading with supporting logistics wording. It highlights the source and keeps the ID out of passenger suggestions for that passage. A human must confirm use and dates. The flag never declares an outage.

Try this invented example in the local desk under **Test notices → Inspect one notice with the local AI**.

> Take lift 01. Lift 01 is undergoing renovation.

Both occurrences should be marked for review. Try changing the second number to 19. Lift 01 remains a suggestion. The [automated controls](../tests/test_editorial_screen.py) also cover a question, a negation, a hypothetical, full-width digits, a conflict in the draft alone and the return to passenger instructions after a loading section.

On the same 18 passages used to design the check, it withheld the four extra suggestions in three passages and left every correct ID in place. It recovered none of the missed IDs. Across 1,021 earlier texts from 114 local files, it changed no suggestions. This is a retrospective check. An unfamiliar wording, a longer list, a different language or reused numbering in a multi-date notice can still defeat it. It needs a new, independently labeled test.

## Reproduce the comparison

Run these from the project root.

```sh
python -B tools/paragraph_check.py
python -B tools/paragraph_check.py --fresh
python -B -m unittest discover -s tests -p test_editorial_screen.py
```

The public scripts recalculate scores from [saved readings](../data/assistance-paragraphs-results.json) and verify previous controls. The original captured text remains private. With the local captures available, add `--captures artifacts` to reconstruct predictions and use `--history artifacts` on the development run to compare prior texts. The [search comparison](review-depth.md) measures another task and uses no field passages.
