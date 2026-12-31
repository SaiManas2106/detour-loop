# Does opening two suggestions first help readers check a bulletin?

[Volunteer study](https://saimanas2106.github.io/detour-loop/review/) · [Original design](evidence-trial-plan.md) · [Task source](evidence-trial.md) · [Scorer](../tools/timed_review.py)

## Plan locked before recruitment

The earlier [notice pilot](volunteer.md) measured decisions only. This separate unpaid exercise is for adults who read English, have not done these tasks and have not seen the worked answers. Each volunteer makes six decisions about fictional station bulletins. No travel or professional experience is required. Participation is optional and can end at any time.

Chance assigns one of two forms. In each, three questions start with all 12 draft lines, and three start with two recorded Pinecone suggestions with the remaining ten a click away. The questions swap views across forms. Each view contains one complete, one partial and one unsupported search result. Each station appears once per reader. There is no live API call or model serving cost.

**Primary outcome.** Count exactly correct selections and correct calls that evidence is absent. Separately count verified exact decisions, giving no credit for absence when the full draft was never opened. Report incomplete, unsupported, excessive, unnecessarily deferred and unsure decisions alongside openings and lines exposed. The tool measures how people check drafts. It cannot establish lift identification precision.

**Timing.** Start after the question is rendered. Stop on confirmation. Pause while hidden and between questions. Include mistakes and uncertainty. Visible-page time can include interruptions. Show the median of readers' mean milliseconds per question in each view, plus total milliseconds divided by verified exact decisions when nonzero. For each reader subtract mean assisted time from mean full-list time. Take the median difference within each form, then average the two medians equally. Positive means quicker with suggestions. Require both forms for this comparison. Report the two form results and counts faster with and without a loss of verified decisions. Treat mixed results and speed bought with errors as inconclusive. Keep small, self-selected samples descriptive. No conversion to staff savings.

**Privacy and eligibility.** The page asks for consent and has no automatic upload. The optional code encodes assignment, choices, openings and visible time. It can be read by anyone who sees it. A private Reddit reply reveals a username to the recipient. Exclude withdrawals, repeats, prior exposure, builder tests, automation and unverifiable submissions. Check distinct senders and keep only the first eligible complete response per reader. The check digits catch mistakes only. Do not copy usernames, conversations, codes or participant records into Git or logs. No hidden analytics. The hosting platform handles normal page requests.

## Two introductions, separate results

The revised introduction defines a station bulletin, explains why readers compare two displays and says that the draft contains all the information they should use. It gives no worked answer. The six questions, consent, assignment, suggestions, time measurement and scoring remain fixed. A [regression test](../tests/test_timed_review.py) checks the unchanged sections against the earlier page.

The original introduction produces TR1 codes. The revised one produces TR2. Analyze each version separately, even if a reader still has an old tab open. Check prior participation across both versions. Never combine one assignment from each introduction to estimate a timing difference. The scorer rejects a mixed batch. A public comment, page view or automated run is not a completed study.

## Reproduce

Run `python -B tools/timed_review.py` to build the self-contained page, then repeat with `--check`. With Playwright and Chromium available, run `node tools/check_timed_review.cjs` or add `--published` to check the public copy. Automated clicks with a controlled clock test the mechanics only.

For private analysis provide one code per line on protected standard input to `python -B tools/timed_review.py --stdin`. It validates the complete batch and withholds scores until the reviewer has checked eligibility and supplied `--verified-external`. Never pass response codes on the command line. The code reader rejects impossible selections, times outside 1 ms through 24 hours per question, transcription errors and exact repeats. A new task set requires a new response version.
