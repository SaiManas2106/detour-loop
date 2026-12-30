# Does showing the location help a person review a draft?

The [public example](https://saimanas2106.github.io/detour-loop/demo/#location) demonstrates the feature. This separate exercise tests whether it changes a person's decisions. The [existing pilot](volunteer.md) asks about printed lift numbers. Never pool its responses with this study.

## Before recruiting

The intended audience is adults who read English and have yet to see the study pairs or answer key. Treat volunteers and professional transit editors as different groups. The six cases are fictional. They share no exact sentences with the demonstration. Exclude project builders, anyone familiar with these cases and repeat attempts. Participation is voluntary and unpaid. Do not recruit without permission or collect names, contact details, disabilities or journey histories.

Run `python -B tools/location_review.py` from the repository root. Open `artifacts/Location-review.html` offline. Give a participant only this local file. Keep the scorer, source and public exercise out of sight until after they complete it. The page has a consent checkbox, an uncertainty option, no timer and no answer key. It neither contacts a server nor saves answers to browser storage. Clearing the page or reloading it discards the answers. Sharing a response is optional. Explain before they start that a private reply channel may still show their identity and they may request withdrawal before aggregation.

## Design

1. Ask the person to compare each proposed draft with its original and choose whether the location changed, disappeared, stayed the same or is unclear to them. Let them decide without prompting. A destination reached afterwards does not tell a passenger where to find the lift.
2. Each person sees six different pairs once, three with computer-selected highlights and three plain. A random switch reverses which pairs get highlights. Each condition contains one change, one omission and one unchanged place in new wording. The screen also repeats the highlighted words as text. No correct answer or system verdict appears.
3. Accept at most one voluntary completion per eligible person. In a private interactive terminal use `python -B tools/location_review.py --score` and enter the code at the hidden prompt. Do not use a command-line argument or a public issue. The check digit detects some typing errors. It cannot verify participation or identity. Keep any consent checks, exclusions, private tallies and replies outside version control.
4. The primary comparison is each person's exact decisions with highlights minus their exact decisions without them, out of three each. Also record how often they missed a real change or omission, sought an unnecessary correction, confused a change with an omission or chose uncertainty. These categories are mutually exclusive. Retain uncertainty in the denominator. A gain in correct decisions alongside more missed changes warrants investigation.
5. Check that both display orders are represented. Compare each pair across the two orders before claiming a benefit. The order can be read privately from the single letter following the version prefix of a response. Report the participant count and aggregate paired differences. Six decisions from one volunteer are dependent observations. Do not publish small groups that could identify choices. Keep this exploratory and avoid time, productivity or passenger safety claims.

The reference answers were authored with the scenarios. Independent readers may reasonably disagree. Review ambiguous cases separately and preserve the original rubric. The exercise tests attention to location wording. It cannot validate a route or prove the lift is operational.

Run `node tools/check_location_review.cjs` with local Chrome and Playwright to check both orders without sending anything. The [Python tests](../tests/test_location_review.py) cover all 8,192 combinations of order and choices. Automated runs provide zero human decisions.

## Compare decisions privately

Use `python -B tools/location_review.py --panel` in a private terminal. Enter one eligible first attempt per person and finish with an empty line. Use a separate run for each audience. Two people can make identical choices. Check participation separately instead of deduplicating by answer code. The program stores no results. Keep the terminal and its output private.

- Read **people** as the sample size. **Better**, **tied** and **worse** compare each person's correct decisions with highlights to their plain decisions. Divide the summed exact change by people for the mean difference out of three. A positive missed change means more problems went unnoticed with highlights.
- Check **both orders** and **balanced** before interpreting a difference. Pair-level counts appear only when both orders are present. Compare correct counts with their denominators. A difficult item seen mostly on one side can distort the totals.
- Treat a missing order, an increase in misses, conflicting item results or a small sample as reasons to collect more evidence before making a benefit claim. An invalid completion stops the calculation without a partial score.

This is a private analysis tool. It adds no respondents to the existing lift-number pilot.
