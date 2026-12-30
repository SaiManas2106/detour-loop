# Can editors recover the missing evidence?

[Timed volunteer study](timed-review.md) · [Plan](evidence-trial-plan.md) · [Recorded search comparison](review-depth.md) · [Exercise builder and private scorer](../tools/evidence_trial.py) · [Separate six-notice pilot](volunteer.md)

## A business question worth measuring

A bulletin editor can waste time checking unrelated search results or overlook a restriction in a draft. Suppose the editor opens the whole draft whenever a suggestion lacks required evidence or the draft cannot answer the question. Count each newly exposed line once per question. That scenario requires perfect knowledge of when to expand. It estimates reading workload under an explicit assumption. It cannot establish time savings or accuracy by people.

In the offline replay choose **Quick tour → Find the missing step → What if I open the rest?** The first two results leave 20 of the 45 questions without enough evidence. Two answers are partial and 18 are absent from the draft. The third result completes both partial answers. Switch approaches or select **Double-check every question**. When every draft must be read in full the advantage disappears.

| Questions | Starting list | Initially shown | Extra for missing evidence | Extra for no answer | Total shown | Always read all |
|---|---|---:|---:|---:|---:|---:|
| 40 earlier | Two | 80 | 30 | 150 | 260 | 480 |
| 40 earlier | Three | 120 | 18 | 135 | 273 | 480 |
| 40 earlier | Combined | 97 | 19 | 142 | 258 | 480 |
| 45 follow-up | Two | 90 | 20 | 180 | 290 | 540 |
| 45 follow-up | Three | 135 | 0 | 162 | 297 | 540 |
| 45 follow-up | Combined | 112 | 0 | 173 | 285 | 540 |

The combined list initially shows 23 fewer lines than always opening three on each set. After selective checking the differences are **15 lines on the earlier set and 12 on the follow-up**. Compared with opening two and then checking gaps, the differences shrink to two and five lines. Ranking alone offers limited evidence of business value. The bigger question is whether a reader recognizes the need to open the rest.

## Run the private exercise

Build with `python -B tools/evidence_trial.py`. Open `artifacts/Evidence-check.html`. The page works offline. This study uses fictional drafts and previously recorded rankings. It does not evaluate routing or lift availability.

1. Ask a willing adult reader of English who has not seen the worked examples. Explain the question and get agreement before retaining any responses. Participation is optional and they may close the page. No public recruitment or submission occurs here.
2. Assign one form per person. Alternate A and B, recording withdrawals before any analysis. Avoid coaching, looking up answers or showing the product tour beforehand. A builder rehearsal and automated checks stay separate.
3. Each reader handles six different stations. Three tasks start with all twelve lines, and three start with two suggestions and an option to see the rest. The other form reverses each assignment. Both views include one fully supported question at two results, one incomplete question and one question absent from the draft. This deliberate balance tests failure modes. It does not reflect their real frequency.
4. Choose all and only the supporting lines, explicitly indicate missing information or select **Unsure**. Answers may change until confirmed. The timer runs during the question while the page is visible. It stops between questions. It cannot tell whether the person was actually reading. Closing the page sends nothing.
5. Saving is optional. Only retain a file if the contributor agrees. Keep files and results on a private device outside Git. A download contains form ID, task indices, choices, expansion flags, elapsed milliseconds and the release name. Files cannot establish independence. No free text, identity or automatic upload. The participant page contains no answer key. With permission, score complete files locally.

```sh
python -B tools/evidence_trial.py --score /private/answer-a.json /private/answer-b.json
```

The scorer rejects unexpected fields, incomplete sessions, impossible selections and repeated identical exports. It cannot detect participants who respond more than once with different files. Exclude known duplicates manually. Honor withdrawal requests. Reports are private. Do not pool responses with the unrelated DL1 survey or upload files to a public issue.

## Read the results cautiously

- **Exact** means selecting the full reference set without extras, or recognizing a missing answer. A correct absence guess without opening all twelve lines is also counted separately. **Verified exact** excludes these guesses.
- **Incomplete** means at least one required line was missed in a selection. **Overselected** means every required line was included with irrelevant lines. **Unsupported** means an assertion where the draft had no answer. **Unnecessary deferral** means the person claimed information was absent despite a complete source. **Unsure** stays separate and counts against exactness.
- Compare exact and verified decisions, the types of error, number of expansions, exposed lines and visible time. Time per exact decision includes time spent on mistakes and remains undefined if none were exact. A faster but less accurate result is insufficient evidence of value.
- Check balance and study each reader's paired results before interpreting totals. Do not infer independence from six answers by one reader. An experienced editor and a general volunteer may make very different choices. Small samples and repeated task formats limit generalization.

[Browser checks](../tools/check_evidence_trial.cjs) drive both forms at 1366 and 390 pixels and repeat A at 320. They verify the page offline, hidden-tab pauses, edits, expansion, discarded responses and local export scoring with scripted selections. [Unit tests](../tests/test_evidence_trial.py) include mistakes, abstentions, duplicate files and the workload arithmetic. These results establish that the experiment works. No human performance result is claimed.
