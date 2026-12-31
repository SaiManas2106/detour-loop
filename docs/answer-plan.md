# Follow-up plan for answer requirements

The [initial candidate](request-plan.md) was fixed at [b0605d8](https://github.com/SaiManas2106/detour-loop/commit/b0605d8) and the [first key](../data/request-key.json) at [96ffac2](https://github.com/SaiManas2106/detour-loop/commit/96ffac2). Both policies produced 67 useful and 13 false prompts across 95 eligible pairs from 108 public questions. Precision was 83.75% and recall 70.53%. No gain, no lost useful warning and no pass. Recount with `python tools/request_eval.py`. Both a fresh download and a second CPU scoring run reproduced all directions.

## Why run a second trial?

Eleven of the thirteen false prompts arose from missing-detail checks. Two more came from comparisons. A required minimum can answer a group-size question, a relative offset can answer when to arrive and a quoted fee for one type of passenger says little about another. The first candidate left too much of that work to literal keywords.

The [revised interpreter](../answer_roles.py) identifies the requested form and checks whether a relevant passage supplies it. It keeps both the earlier evidence and independent warnings. An explicit, unique alternative can merit a comparison. The first 108 are now development material. Reusing the 95 clear pairs gives 78 useful and one false prompt with no lost hits. This diagnostic can explain a change, **never** validate it. On the preceding 144 clear FAQ pairs the comparison moved from 73 useful and 11 false to 79 useful and seven false, also without a lost hit. The 48 constructed condition checks stayed at 40 useful and one false. No score refit.

## One further trial

Freeze this version before choosing another six public operator domains absent from earlier panels. Follow the [same selection, key, paired scoring and decision rules](request-plan.md), now excluding 990 prior normalized questions. Use the same first 15 plus at most eight topic-screened extras at each site. Repeat the pre-inference commit. Compare against the original trip policy at `18317c3` and report the first candidate on the identical follow-up pairs too. Primary is the pooled follow-up alone. Check individual losses against both predecessors. Do not select the better of these trials, combine stages, or alter the follow-up policy in response to its results. Retain the opt-in manual workflow, independent of the recorded public demonstration.
