# Would you catch a swap if every number was still there?

Choose **Quick tour → Catch a lift swap**. The notice reports lift 12 unavailable and directs passengers to 37. The draft reverses those instructions. A search for either number succeeds. Read the two highlighted cells, then switch to **Corrected wording**. The numbers now play the same roles. The editor still needs to check where the lift goes, when the notice applies and whether assistance is required.

![An invented draft recommends lift 12, which the source lists as unavailable. Both lift roles have changed.](prose.png)

With `python app.py` on your computer, paste the source and draft into **Test notices → Inspect one notice with the local AI**. The desk checks both locally. The separate ID field can stay blank. The offline replay shows the same four invented draft variants with saved results. Neither surface publishes advice or confirms lift availability.

## What the editor gains

The editor can now paste two passages without transcribing the recommended lift numbers. The desk separates an explicit conflict from a different ID, a missing reference and a match of the identified roles. It never approves a draft. The previous reader could already extract the IDs in these Boston examples. The gain here is the comparison and explanation in the editor’s workflow. No human time saving has been measured.

## Controlled copying errors

We [fixed the design](prose-plan.md) before testing. Of 272 familiar Boston records, 139 had no reference recommendation and one failed the heading requirement. The remaining 132 source notices named 103 distinct unavailable lifts. Together they contained 188 labeled recommendations. Thirty-five notices named more than one alternative. No original archive record was modified.

| Draft compared with the notice | Printed number set changed | Previous reader’s recommendations differed | New comparison |
|---|---:|---:|---|
| Original against itself | 0/132 | 0/132 | 132 ID matches |
| Exchange the unavailable lift and first alternative | 0/132 | 132/132 | 132 conflicts |
| Replace the first alternative with the unavailable lift | 132/132 | 132/132 | 132 conflicts |

All 132 swaps kept every printed number by construction. The number check is a deliberately simple baseline. The stronger benchmark compares the earlier reader’s two outputs directly and ties the new comparison on these edits. A conflict requires evidence that a draft recommends an unavailable lift or contains an incompatible instruction. A referral for manual inspection alone earns no credit. Even an ID match leaves publication with the editor.

We created these errors for the test. We substituted whole numeric tokens throughout each working copy, so repeated occurrences of a number can change together. Masking digits and collapsing spaces leaves 132 distinct strings. Many follow the same operator’s templates.

## Can correct wording change without an alarm?

We [specified three rewrites](https://github.com/SaiManas2106/detour-loop/commit/ad98096) after seeing that identical copies matched. Each row uses the same 132 notices. We required the unavailable number and all recommended IDs to agree with the original labels on both sides.

| Wording change | Correct role matches | Incorrect differences or conflicts | Manual deferrals |
|---|---:|---:|---:|
| Elevator to lift, including plurals | 132/132 | 0 | 0 |
| Unavailable to out of service in the heading | 132/132 | 0 | 0 |
| Both changes together | 132/132 | 0 | 0 |

The 396 drafts test two vocabulary changes. They are correlated. They do not measure false alarms in independently written drafts. A generic ID comparison can miss reversed destinations, changes of time or a lost condition. Check the original and the [separate direction comparison](purpose-results.md).

## Real passages checked on 29 December 2026

The [seven references](../data/prose-sources.json) were labeled before the first run by a single AI-assisted reviewer. The [first readings](../data/prose-first.json) remain separate from the [retest](../data/prose-retest.json). We kept third-party prose out of the repository.

| Evidence | First reading | After repair |
|---|---|---|
| Two Lisbon Metro refurbishment notices at [Alameda](https://www.metrolisboa.pt/2023/09/05/alameda-recebe-elevadores-mais-modernos/) and [Baixa-Chiado](https://www.metrolisboa.pt/2024/03/04/estacao-baixa-chiado-recebe-elevadores-mais-modernos/) | No alternatives suggested. No work lists identified. | Five and three units tagged for work. No current outage inferred from the lists. |
| [Seoul passage closure toward Jayang station](https://j-bug.co.kr/bbs/common/view.asp?category=1&show_idx=17&table=bbs_notice) | Found 4 and missed 3 in a middle-dot list | Found 3 and 4. The reader normalizes the separator inside a numbered Korean unit list and preserves character positions. |
| [Overnight Oculus access](https://bpca.ny.gov/community/oculus-overnight-closures/) | Found 23 | Retained 23. The publisher relays guidance from a previously seen authority. |
| [Busan district inclined lift](https://www.bsdonggu.go.kr/board/view.donggu?boardId=BBS_0000023&dataSid=5012521&paging=ok&startPage=262), indexed wording | No recommended or affected ID | Identified 1 as affected. No alternative suggested. |
| Denver RTD, indexed [English](https://app.rtd-denver.com/route/T/schedule) and [Chinese](https://app.rtd-denver.com/zh/route/E/schedule?branch=E&direction=Northbound&serviceType=2) wording | Found alternative 28 in both. Found affected 29 in English only. | Both readings distinguish 29 from 28. One familiar event in two languages. |

The two positive access restrictions concern passages. The refurbishment lists and municipal outage supply no numbered replacement. RTD appeared earlier. **No new qualifying rail operator with a numbered alternative was added to the independent test.** Precision of at least 95% while retaining recall at unseen agencies remains unverified. First readings at an additional operator and independent human judgments are still needed.

## Reproduce the checks

Run from the repository root with Python 3.11 or later.

```sh
python -B tools/prose_audit.py
python -B tools/prose_audit.py --current
python -B tools/paraphrases.py
python -B -m unittest discover -s tests -p test_prose.py
```

The public audit recomputes the Boston variants and checks saved multilingual results against the manifest. The [rewrite data](../data/paraphrases-first.json) store recommended IDs, affected IDs and outcome for each variant, in that order. On the development computer, adding `--captures artifacts` to each prose audit also verifies the seven original passages by digest and reruns the reader. The private retest checked eight output fields across 580 prior readings and preserved 55 expected recommendations without extra IDs across 62 previously tested notices. Seven Sydney controls had no expected or predicted alternatives. These checks can overlap and are reported separately.
