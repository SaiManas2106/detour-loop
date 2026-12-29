# A bulletin can send someone to the second closed lift

A notice lists two unavailable elevators. A draft sends passengers to the second one. Searching for the number succeeds because the number is right there in the notice. The editor needs to know **what the notice says about that number**.

In **Test notices → Inspect one notice with the local AI → Two lifts closed together**, switch the draft between 18 and 14. Both are affected. Then select **Keep the location only**. The specific conflict disappears, but an editor still needs to confirm which lift the operator meant. The example is invented. [Run the offline desk](../README.md#try-the-decision-in-one-minute).

![Two closures, the draft that reuses lift 18 and the archive comparison](groups.png)

## What changes for an editor?

Try each affected ID as the proposed alternative and each recommended ID as a control. A specific warning must name the affected lift. A general request to check the text earns no credit. The [eight Sound Transit archive passages](../data/assistance-regions.json) produced 11 such decisions.

| Method | Conflicts identified | Lifts missed | False outage warnings |
|---|---:|---:|---:|
| Flag every proposed ID | 8/8 | 0 | 3/3 |
| Previous reader | 2/8 | 6 | 0/3 |
| Revised reader | 8/8 | 0 | 0/3 |

**Six more drafts identify the exact problem.** The extra warnings came from three pairs at [Judkins Park](https://stlive.net/alert/23391), [Symphony](https://stlive.net/alert/21568) and [Northgate](https://stlive.net/alert/22929). The three controls came from [one Shoreline alert](https://stlive.net/alert/23280). Keeping one passage per template gives 1/7 before and 7/7 after. This is a replay of scripted edits to historical text. It measures the specificity of a warning. A correct warning does not prove a faster review, a safer trip or a financial return.

## Did the reader stop finding valid replacements?

In the [first 22 passages](regions-plan.md), the earlier and revised readers both found every numbered transit recommendation, **7/7 with no extras**. All seven come from three familiar passages. The checks include reposts and wording previously encountered in development. Even treating seven IDs as independent would give a 95% Wilson lower bound of only 64.6%. IDs in the same instruction are related. **95% precision at unchanged recall on unseen transit operators remains unproven.**

| Source | Passages | Correct recommendations before → after | Specific warnings before → after |
|---|---:|---:|---:|
| [STASY](https://www.stasy.gr/elevators/) and [Wiener Linien](https://www.wienerlinien.at/betriebsinfo?future=true), new | 8 | None named | No numbered restrictions tested |
| [Sound Transit](https://www.soundtransit.org/ride-with-us/service-alerts/kent-station-garage-elevator-1-unavailable-until-further-notice-due-to), known | 3 | 1 → 1 of 1 | 3 → 3 of 3 |
| ST Live archive, known | 8 | 3 → 3 of 3 | 2 → 8 of 8 |
| [Taipei city repost](https://dtdo.gov.taipei/News_Content.aspx?n=F49D72A99FF01E6D&s=AD358C959C4CEC95&sms=EF042250E10B7F6C) | 1 | None named | 0 → 3 of 3 |
| [Rideau repost](https://otranspo.ca/en/alerts/31e34265b6dbef9df7e342ca8c0b1e7e) | 1 | 3 → 3 of 3 | 0 → 1 of 2 |
| [Keelung hospital](https://www.cgmh.org.tw/tw/News/Info/A/202608140041), separate | 1 | 1 → 4 of 4 | 0 → 4 of 4 |

Transit warnings rose from **5/16 to 15/16**. None of the seven recommended IDs triggered an outage warning. One miss remains. Rideau's heading uses 02, while the body ties the outage to 2. A leading zero can matter. Leave the conflict for the editor until the operator confirms the mapping. At Keelung, the four restricted lifts skip a particular floor. An affected ID is a reason to check scope and timing, never a building-wide service claim.

## What was held back?

After the first repair, the [second plan](boundaries-plan.md) locked 12 [passages](../data/assistance-boundaries.json) before scoring. The six [Los Angeles Metro](https://thesourcearchives.metro.net/2011/02/02/daily-transit-forecast-for-wednesday-feb-2/) notices and two [DB InfraGO](https://db.info/hamburg-hbf/aufzuege) boards were new direct operators. Five Los Angeles bus alternatives shared one pattern, and both German boards shared another. The four remaining items were [Metra](https://www.transit.land/explore/stops/s-dp3tru1eky-southchicago93rd) and [LA](https://www.delayedtrains.com/la-metro/d) reposts. Neither version invented an ID in either role. None supplied numbered alternatives. A correct empty answer on these sources cannot measure recall or establish improved precision.

A separate diagnostic put different IDs, including zero-padded IDs, into ten invented patterns. Eight rotations per pattern are dependent. The eight staff-only examples caused all the earlier extra recommendations. All 24 misses after the first change came from one pattern with the lift noun after the numbers.

| Invented patterns only | Correct IDs | Extras | Precision | Recall | Exact passages |
|---|---:|---:|---:|---:|---:|
| Earlier reader | 40/88 | 8 | 83.3% | 45.5% | 48/80 |
| First change, frozen | 64/88 | 0 | 100% | 72.7% | 72/80 |
| Word order repair, retest | 88/88 | 0 | 100% | 100% | 80/80 |

The same error surfaced in the [Chinese notice at Kaohsiung](https://802.mnd.gov.tw/articles/115-6-11-1000-1230-1-5). The [English version](https://802.mnd.gov.tw/articles/115-6-11-1000-1230-1-5?locale=en) in the [earlier study](../data/structured-transfer.json) was already familiar. The revised reader recovered both alternatives and the timed restriction on retest. Both hospital notices stay outside the transit results. All labels were AI-assisted and have no independent human confirmation.

## Reproduce the comparison

The [reader](../lift_lists.py) binds an explicit plural status to the listed equipment. An instruction with an accepted model prediction can extend to printed list members. For reversed word order it moves the noun in a temporary view, checks the same model at the same threshold and reports the original offsets. Additional members share an anchor. They have no invented scores. No transit agency, station name or known label is an input feature added by these changes.

```text
python -B tools/regional_check.py
python -B tools/regional_check.py --current
python -B tools/regional_check.py --holdout
python -B tools/list_challenge.py
python -B tools/replay.py
```

The public checks recompute metrics from [first readings](../data/assistance-regions-first.json), [retests](../data/assistance-regions-retest.json) and [follow-up readings](../data/assistance-boundaries-results.json). The diagnostic reruns the readers against invented texts and checks the [first results](../data/assistance-rotation.json) and [retest](../data/assistance-rotation-retest.json). With the original local captures, add `--captures artifacts` to each regional command to check text hashes, model output and evidence spans. The local replays also retained 580 earlier readings on the tracked fields and all 55 expected IDs in a separate, overlapping regression check. The raw captured pages stay out of the public repository. Search indexes and status boards can change.

The next decisive test needs independently labeled positive notices from operators with no prior exposure. Lock the sources and expected roles before scoring. Report performance per operator and template, keep every miss, and reject a change that loses previously correct IDs. Human decision time and mistakes belong in the [editor trial](editor-trial.md).
