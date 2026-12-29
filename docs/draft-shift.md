# Review five drafts before the bulletin goes out

Open **Quick tour → Review five drafts** in the [local desk or portable replay](../README.md). Work through each draft. Choose whether the wording matches or needs a hold. The exercise keeps the choices in this window. It does not collect volunteer results.

A bulletin editor receives a message about a closed lift. In the first Spanish draft, the lift is still 03 but the audience has disappeared. Choose **Hold for review**, then **See corrected wording**. The second draft names the closed lift. The English edit drops a boarding step. In the Korean example a substitute is also marked for emergency and freight use. The editor needs the operator to confirm who may use it, at what time and to which floors.

| Check on five fictional drafts | Issues identified out of four | Issues missed | Unnecessary holds out of one unchanged copy |
|---|---:|---:|---:|
| Compare extracted passenger ID sets | 2 | 2 | 0 |
| Also check conditions, closures and restricted use | 4 | 0 | 0 |

**The tradeoff is two additional reviews.** The extra work brings two omitted instructions to the editor. Matching IDs alone missed both. Both methods flag the changed and restricted lifts. Neither method certifies a route. These drafts were chosen to illustrate the behavior, including the conflict seen in a [real Korean venue notice](linked-sources.md). The Spanish and Korean explanations are authored for this exercise. They are not automatic translations.

[The exercise](../draft_shift.py) passes original and edited wording to the same reader as Test notices. It uses the intended decisions only when computing the score. The portable copy contains precomputed outputs. To audit the counts run `python -B -m unittest discover -s tests -p test_draft_shift.py`.

**Measuring value in a pilot.** Ask editors to review two matched groups in opposite orders, with and without the tool. Use [the timed trial](editor-trial.md) for time and [independent review](field-review.md) for disputed evidence. Count unsafe approvals, unnecessary holds, unresolved cases and active review minutes per completed group. Report the cost of every extra review. Only claim a time saving when the measured workload falls and unsafe approvals do not increase. The scripted examples cannot answer that question.
