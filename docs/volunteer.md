# Six-notice volunteer pilot

Adults (18+) can privately review six historical Boston notices. This exercise is
for feedback only. It gives no current travel advice.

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
