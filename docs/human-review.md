# Independent review of historical notices

This is a protocol and an offline collection tool. No volunteer responses have been collected by building or testing it. It measures agreement on the wording of archived MassDOT / MBTA notices. It cannot verify which lifts worked, how passengers traveled or whether an editor saved time.

## Start with a solo pilot

You can test the flow without recruiting anyone. Run `python -B tools/human_review.py build` and open **artifacts/Blind-whole.html**. Read all 57 notices without consulting predictions. Save progress during breaks. When finished, use **Download answers** and store the file under `private-reviews/` as `solo.json`. From the project root run this command.

```sh
python -B tools/human_review.py pilot --whole private-reviews/solo.json
```

The pilot requires a complete file and keeps **Unsure** separate. It reports both the previous and current reader against the same definite answers. Omit `--whole` for the separate 215-notice packet. Record the version and your prior exposure. As the builder you may have seen examples or scores. Call this a single-person development check and never enter it twice in a paired comparison. A pilot can reveal unclear instructions and practical problems even when independent review is unavailable.

## Before an independent review

1. Freeze the reader version, notice set and instructions. Run the following from the repository root with Python 3.10 or later.

   ```sh
   python -B tools/human_review.py build
   ```

2. Select one of the two packets built by this command. Recruit two consenting reviewers per packet who have not seen these examples, labels, suggestions, prior scoring or the assisted exercise. Keep anyone with prior exposure in a separate pilot. Do not mix the 16 synthetic timing cases, scripted checks, model annotations or any other sample with these results.
3. Give each reviewer only the selected HTML. Use the same packet for both reviewers in each pair. The files include public IDs and UTC creation dates in a fixed mixed order. They read no external resources. Do not show reviewers the project, results, reader, alternative answers or each other's work.

| Packet | Task | Comparison |
| --- | --- | --- |
| `artifacts/Blind-review.html` | Read 215 direction texts with source IDs supplied. | Default |
| `artifacts/Blind-whole.html` | Read 57 full announcements as an editor. Source IDs are withheld as separate metadata. | Add `--whole` |

## Instructions for each reviewer

Agree on voluntary participation, who can view the files, when they will be deleted and how to withdraw. Ideally use a transit communications editor and an accessibility reviewer. Ask each to try a short block before a break and use separate people for the [timed exercise](editor-trial.md). Do not combine a practice session with the final review.

Open the file locally and work independently. For each notice, enter every numbered lift the directions recommend for any passenger during the disruption. Include intermediate steps, alternative routes and directions for different platforms. Keep leading zeros and separate IDs with commas. Leave out the supplied source lift, closures, warnings, landmarks, addresses, descriptions, crew use and future reopenings.

For the full announcements, read the heading together with any directions. A heading may be the entire notice. Identify active alternatives from the wording alone. An ID in a closure announcement does not by itself establish a recommendation. No source ID is supplied separately or inferred for scoring.

Choose **No other lift** if no qualifying ID appears, or **Unsure** if the wording prevents a decision. Confirming an answer advances to an open notice. The menu lets you revisit any notice and **Review unsure** locates ambiguous ones. There is no timer.

Use **Save progress** before a break. Check that the download succeeded before closing the tab. To continue, reopen the same HTML, select **Resume from JSON** and choose your own latest download. Use **Download answers** at the end. The file contains a schema version, packet fingerprint and notice IDs paired with answers. No identifying fields, times or notice text are included. The page uses no persistent browser storage. Downloaded files remain on the device.

## Compare and adjudicate privately

Use the ignored `private-reviews/` folder or a separate private location. Keep all raw answers, comparison reports and worksheets out of GitHub. Keep the project version fixed until the review has finished.

Store the two exports privately outside version control under neutral filenames such as `a.json` and `b.json`. Keep the originals unchanged. The commands below use the repository root as the working directory. Substitute the private file paths for each filename. The program writes reports to standard output. Save the worksheet as UTF-8 JSON. In Windows PowerShell 5, use `| Set-Content -Encoding utf8 -LiteralPath decisions.json` in place of `> decisions.json`.

```sh
python -B tools/human_review.py compare a.json b.json
python -B tools/human_review.py compare a.json b.json --worksheet > decisions.json
```

Record the initial result before adjudication. Agreement is the fraction of identical ID sets among notices with **two definite answers**. Two empty sets agree. A missing row is an omission, `null` means unsure and `[]` means no other lift. Both unsure never counts as agreement. Report the denominator, omissions, unsure counts and unresolved count alongside agreement. If a reviewer needs to finish omitted notices, do so before revealing the comparison and regenerate the worksheet. Separate files alone cannot demonstrate independence.

A human adjudicator should reread the disputed or uncertain notices in `needs_review` without consulting reader output or old labels. In `decisions.json`, keep the pair fingerprint and every listed notice ID. Replace each second value with an array of quoted lift IDs, an empty array for none, or leave it `null` for unresolved. Omitted cases stay excluded. Review the initial agreements and the decisions before changing `"confirmed": false` to `"confirmed": true`. If an agreement is suspect, pause scoring and document the issue. The worksheet cannot silently replace an agreed answer. The program cannot verify human participation.

```sh
python -B tools/human_review.py compare a.json b.json --adjudication decisions.json
```

For the separate full-announcement review, use its own pair and worksheet throughout. Stop after the second command for manual adjudication as described above. Each page and the comparison command validate the packet fingerprint.

```sh
python -B tools/human_review.py compare --whole whole-a.json whole-b.json
python -B tools/human_review.py compare --whole whole-a.json whole-b.json --worksheet > whole-decisions.json
python -B tools/human_review.py compare --whole whole-a.json whole-b.json --adjudication whole-decisions.json
```

In paired mode, only a confirmed `--adjudication` scores the two versions. Both use the same initial agreements plus definite adjudications. Report each packet separately, including scored coverage out of 215 or 57, remaining exclusions and exact set matches. Precision divides true positives by predicted notice–lift pairs. Recall divides true positives by human-labeled pairs. Undefined ratios appear as `null`. Treat this as a check of interpretation on known material. A separate unseen sample would be needed to estimate generalization. Keep individual responses private and apply the retention period agreed with volunteers.

## Scripted checks

`python -B -m unittest tests.test_human_review` checks both frozen packets, validation and temporary scripted comparisons. After building, `node tools/check_human.cjs` optionally exercises both forms in offline Chromium with Playwright, including invalid uploads, cross-packet rejection, resume and completion. Neither command supplies volunteer evidence.
