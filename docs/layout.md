# Can an editor trust a numbered lift in a draft?

**Compare the draft with the original and retain human review.** The reader caught more freight, eligibility and location errors in development. Neither revision improved passenger ID recall on its next set of new publishers. We could not verify 95% precision on numbered substitutes at unseen transit operators.

## Try it in under a minute

Open **Test notices → Inspect one notice with the local AI**. The two examples are invented.

1. Choose **Which lifts are for freight?** A draft proposes 08. The notice groups 08 and 12 under freight. The editor sees the source and a reason to hold the draft. Switch to **Drop the card requirement**. The draft now gives the right passenger lift, 04, but omits the access card.
2. Choose **Which lobby?** The draft moves a lift from the lobby by platform 4 to the one by platform 6. Neither number is a lift ID. Then drop the eligibility condition. Keeping the original still requires a person to check it.

[Open the phone view](layout-mobile.png). All six variants keep the review hold. The point is to show an editor what to verify before publishing. These are scripted checks. No time, cost or safety savings have been measured.

When the notice or draft contains Han, Hangul, Katakana or Hiragana characters, the desk also prompts a manual check. Expand the unlabelled numbers, when present, for source snippets that may include exits, times and floors. These are visual cues only. A number already labelled by the reader can still be wrong. The manual check changes no predictions or scores.

## What happened on new text?

Each row is a separate first reading. The paired readers saw identical text within each row. Neither the fitted weights nor the thresholds changed. Input order, source URLs, labels and fingerprints were recorded before scoring. The scopes differ, so a change between rows is not evidence that the later model got worse. Each sample deliberately tests difficult wording. No score here estimates prevalence or general accuracy.

| Fresh publishers only | Correct IDs | Extra | Missed | Precision | Recall | Complete positive lists |
|---|---:|---:|---:|---:|---:|---:|
| [First batch](layout-followup.md), 16 passages, both versions | 6 | 6 | 4 | 50.0% | 60.0% | 3/6 |
| [Second batch](roles-followup.md), 17 passages, both versions | 1 | 2 | 17 | 33.3% | 5.6% | 1/6 |
| New direct transit operators explicitly recommending numbered substitutes | — | — | — | Unmeasured | Unmeasured | No qualifying passages |

**First batch.** The [Italian rail update](https://www.rfi.it/it/news-e-media/comunicati-stampa-e-news/2026/8/14/rfi---stazione-di-imola--sara-anticipato-il-rinnovo-dell-ascenso.html) reports a restoration without recommending a numbered substitute. The [Nanjing](https://mba.nju.edu.cn/62/f5/c11608a221941/page.htm) and [Kwangwoon](https://www-1.kw.ac.kr/ko/life/notice.jsp?BoardMode=view&DUID=52766&searchKey=1&searchVal=&srCategoryId=&tpage=13) campus notices contributed three missed replacements. Incorrect suggestions came from a rotating hospital repair, deliveries and restricted worker directions. The revised reader extracted part of a foyer location. That counts as one extra and one miss.

**Second batch.** The only correct new passenger ID was a direction for a visitor to Tokyo Shoken Kaikan. The two false suggestions came from handling goods at [Kudan](https://kudan-tokyo.jp/access/carrying/) and [Niigata](https://niigata-mediaship.jp/wp-content/uploads/2022/03/%E6%97%A5%E5%A0%B1%E3%83%9B%E3%83%BC%E3%83%AB%E3%81%94%E5%88%A9%E7%94%A8%E3%82%AC%E3%82%A4%E3%83%89220401%E6%94%B9%E5%AE%9A.pdf#page=10). Five misses came from a [museum escalator shutdown table](https://www.museum.go.kr/MUSEUM/contents/M0601000000.do?arcId=19235&catCustomType=united&catId=128&cp=52&schM=view&sv=&unitedUse=) and twelve from ordinary directions. All 18 intended passenger IDs came from passages checked against original publications. The four indexed controls had no passenger IDs or false suggestions. Both versions found 2/4 freight roles and 1/2 exact locations, missed 6/6 restrictions, the worker label and three closure warnings. These failures limit deployment.

The [Ewha outage](https://cmsfox.ewha.ac.kr/sse/notice/notice.do?articleNo=797213&mode=view) correctly yielded substitute 2 in both versions, but neither highlighted the closure of 1 or the condition. The university appeared in prior testing. Denver was a repeat, and Keisei has a prior group connection. The [Chiba municipal notice](https://www.city.chiba.jp/kensetsu/doboku/dobokukanri/20260813ooame_ev.html) and the Singapore station guide do not identify a numbered replacement. None of these can establish the target.

## What changed on familiar material?

| Retest | Earlier | Revised |
|---|---|---|
| 16 previous passages, [layout development](../data/assistance-layout-retest.json) | 8/12 passenger IDs, no extras | 12/12, no extras |
| Same 16, exact freight, access conditions, locations, closed IDs | 0/7, 0/6, 0/3, 0/1 | 7/7, 6/6, 3/3, 1/1 |
| First batch plus 3 excluded sources, [second development round](../data/assistance-roles-retest.json) | 7/12 passenger IDs, 7 extra | 11/12, 1 extra |
| Same 19, freight, worker, conditions, locations, closed IDs | 0/4, 0/2, 2/5, 0/2, 1/8 | 4/4, 2/2, 5/5, 2/2, 6/8 |

The outstanding ID discrepancy is **39 versus L39**. The historical [agency record](../data/group-retest.json) expects L39, the most recent label expects 39, and both are printed. Preserving the prefix keeps the earlier correct identifier. The literal new score retains the error. The two remaining closures come from Yorkgate work dates without an explicit outage verb in the selected rows.

The [first controls](../tools/notice_layout_cases.py) improved from 52 correct, 16 extra, 24 missed to 76 correct, zero extra or missed. The [second controls](../tools/role_cases.py) improved from 20 correct, 28 extra, 24 missed to 40 correct, 4 extra, 4 missed. All four remaining discrepancies use the same parenthetical alias pattern. Rotations of one pattern do not count as independent evidence.

The first version left 909 earlier texts unchanged. Of 925 prior texts checked in the second round, one changed. It gained an affected lift and a location while retaining L39. The familiar Boston checks retained 188 correct recommendations and 132 warnings. These checks reduce the risk of breaking known behavior. They do not rule out overfitting. Before another iteration, reserve a complete operator or template family and obtain independent annotation of passenger instructions, role restrictions and dates. Require every correctly detected passenger ID to survive the paired comparison.

## Reproduce the checks

[First plan](layout-plan.md) · [Reader](https://github.com/SaiManas2106/detour-loop/commit/32b4725) · [Labels](https://github.com/SaiManas2106/detour-loop/commit/bc67f45) · [First outputs](../data/assistance-layout-results.json)

[Second plan](roles-plan.md) · [Reader](https://github.com/SaiManas2106/detour-loop/commit/113704e) · [Labels](https://github.com/SaiManas2106/detour-loop/commit/1b83167) · [First outputs](../data/assistance-roles-results.json)

```text
python -B tools/layout_check.py
python -B tools/layout_check.py --fresh
python -B tools/roles_check.py
python -B tools/roles_check.py --fresh
```

These commands recompute scores from recorded observations, check for lost correct results and rerun authored controls. Full text replays require the private captures. The public source lists link the original publications, which may change. The historical passages, volunteer replies and private desk state stay out of the replay and the repository.
