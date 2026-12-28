# Reading a structured station route

Two Osaka Metro discovery examples showed that [a code can follow the noun](https://subway.osakametro.co.jp/en/station_guide/N/n19/) or [precede it on a separate route step](https://subway.osakametro.co.jp/en/station_guide/N/n20/). A general prompt that expected a sentence rejected both visible numeric targets in the first Japan sample. The first release also missed both letters at N20. This new experiment is restricted to navigation steps. A route label cannot establish equipment identity in another source or confirm current service.

## Freeze before opening the test material

Use all distinct English barrier-free routes collected from the Chuo line after discovery exclusions. Freeze its file digest at 57330903560e70396c86cb58b2c4984fc0c8ce578c811bd27b268b0cf4072c79. In a separate sample request the Midosuji and Tanimachi lines with prior stations and exact route overlaps removed. Keep controls, conflicts and errors visible. Record exclusions, compare two AI annotations without showing predictions and disclose any disagreement before scoring. Check duplicates by exact text and station. Compare one per repeated route template as a sensitivity check. No score-driven selection.

For each route count the IDs printed as a lift step. Exclude exit, floor, platform, gate and line numbers. Compare the previous reader, the updated reader, local Llama independently classifying candidate codes in a single step and the updated rules with strictly matched model additions. The code pool includes letters and numbers on steps and headings unrelated to lifts. Reuse an answer only for identical highlighted strings. Include missed candidates in the denominator. Count failures as no vote. Report both false additions and missed links. Require at least 95% precision and no lost correct links versus the previous reader on identical text. A helpful result requires enough examples and variation. No claim about the full network or live outage prose.

This uses a previously unseen set of stations in a **known operator format**. The first readings from other operators are separate. The model remains local and optional.

## Last holdout

After the first two route samples, fix the lowercase prefix reader and distinguish entrance numbers from the lift code in worked examples. Freeze the readers again before accessing any new route. Request all eligible remaining English guide pages on Y, K, S, I, P and N, excluding previous stations and exact overlaps. Preserve the same labels, error treatment, disjointness and precision criterion. Report both prior samples as retests and the new sample separately. Show a sensitivity analysis restricted to genuinely new marked model inputs, since station-level separation alone allows repeated step wording. Keep ties and losses visible, especially if one approach trades recall for precision. End testing with this holdout regardless of score.
