# Six-notice volunteer pilot

Adults (18+) can privately review six historical Boston notices. This exercise is
for feedback only. It gives no current travel advice.

The [private operator form](operator-panel.md) separately supports blind review of 205 source passages. Keep its judgments separate from the six-notice pilot.

The [offline location exercise](location-review.md) separately compares draft decisions with and without highlights. Its six fictional pairs and private codes are different.

The [independent source sheet](field-review.md) is for checking multilingual labels before revealing the predictions. It has no answer key.

The [separate private evidence exercise](evidence-trial.md) measures draft review on fictional questions. Keep the forms, consent and results of the two studies separate.

Run `python -B tools/build_volunteer.py` to recreate the single offline page at
`artifacts/volunteer/index.html`. The chosen sample covers alternatives, addresses,
track numbers, a shuttle and a multi-lift notice. This is a fixed convenience
sample from the [Boston full announcements](whole-study.md). No answers are
embedded in the page. `node tools/check_volunteer.cjs` checks the flow in Chrome.

The GitHub Pages site receives no answers. It makes a short code in your
browser. You can stop there or send just the code once to the invitation author
in a private Reddit chat. Your Reddit username will be visible to the author.
No personal details are requested. Please keep codes out of public comments.
Feedback stays private. Raw messages and codes will never be published.

## Local review by the invitation author

Keep one submission per person. Copy only the codes, one per line, to a private
UTF-8 text file outside the repository. Keep the report private too. Small
groups can make individual answers recognizable. Delete the file after review.

```sh
python tools/volunteer.py "/private/path/responses.txt"
```

The tool rejects the entire file on any invalid line. It counts matching codes
once and warns about repeats. Different people can give identical answers.
Use `--count-repeats` only after confirming each line came from a different
adult. The participant count is an estimate based on submissions. Codes cannot
prove that people answered independently.

Coverage counts definite answers out of all six answers per counted submission.
“None” is definite. “Unsure” is unresolved. The agreement denominator includes
only notices where at least two people answered and everyone was definite.
Both readers are compared only on notices where everyone selected the same
set. These counts describe the pilot and cannot establish reader performance.

## Compare the frozen standalone reader

The existing summary above uses the two historical language rules. The [predeclared comparison](unnumbered-plan.md#human-panel) also checks the standalone reader. Verify its saved input and prediction digests with `python -B tools/panel.py --check`. The command does not read responses. The published DL1 form is unchanged.

Accept only a code intentionally contributed for the adult pilot. Do not recruit twice from the same person, add builder or scripted replies, or treat a request to exchange surveys as a result. Exclude known prior exposure to worked answers. Honor withdrawal requests before aggregation. Keep Reddit handles and chat text out of every input.

~~~
python -B tools/panel.py --file /private/path/responses.txt
python -B tools/panel.py --file /private/path/responses.txt --verified-external
~~~

By default this counts answer patterns only. Use the second command only after checking that each line represents a different eligible external contributor. Two people may choose identical answers. Use `--stdin` instead of `--file PATH` to avoid a saved file. Do not put codes in command-line arguments. A single verified person can reveal usability problems but cannot form a consensus. With two or more, the tool reports aggregate agreement, coverage, uncertainty and disagreement. One unsure vote keeps the entire item out of both accuracy denominators. Do not post the input, private output, or small-group results from which individual choices could be inferred. No participant score is included in CI.
