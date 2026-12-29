# Which number belongs to the elevator?

**December 29, 2026.** Three passenger lift disruptions at two previously untested operators named replacement lifts by location. Both readers highlighted those three locations and produced zero equipment IDs on them. None of the three named a replacement by equipment number. The new-operator precision and recall denominators for numbered alternatives are both zero. **The 95% target remains unverified.**

## What a human should check

| First-party source | Direction in context | What the revised reader highlighted |
|---|---|---|
| Keikyu [Higashi-kanagawa](https://www.keikyu.co.jp/report/2026/report2026100601.html) | The outside-gate lift is for the 1st to 3rd floor movement. Other movements have different restrictions. | Outside-gate lift |
| Keikyu [Kanazawa-hakkei](https://www.keikyu.co.jp/report/2021/post_277.html) | The old ground gate closes. The adjacent station building lift connects ground and gate. | Station building lift |
| Sendai Subway [Yakushido, page 4](https://www.kotsu.city.sendai.jp/wp-content/uploads/2026/12/elevator-tenken_r0812-2.pdf#page=4) | The South 1 entrance lift closes temporarily. North 1 describes the alternative lift's entrance. | North 1 entrance lift |
| Keihan [Hirakatashi](https://www.keihan.co.jp/traffic/station/stationinfo/pdf/090.pdf#page=1) | Escalator work. Separate evidence class. | Lift inside the east ticket gate |
| Yurikamome [Takeshiba, page 1](https://www.yurikamome.co.jp/company/news/03a37a708aed480a425aeac5f7de6d72_1.pdf#page=1) | Escalator work. Two ground-level lift options in the diagram. | Adjoining facilities highlighted. **Passenger terminal missed.** |

An editor needs the whole source. A highlighted span alone does not establish a step-free trip, confirm suitable hours or prove the lift is working. We inspected the rendered Sendai and Takeshiba PDFs. Their fingerprints are in the [location labels](../data/assistance-entrances.json). The separate 2019 Sendai map could not be verified and is excluded.

## Where the reader improved

A link here is one distinct recommended ID in one passage. Count three IDs in one notice as three links, all from one document. Score affected-ID warnings separately. Captures contain text only at prediction time. The [first plan](passages-plan.md) fixed 14 passages and roles before scoring. The revision added explicit language rules around the existing fitted model. The weights and thresholds stayed fixed.

| Sources in the initial batch | Correct recommendations before | After repair, same passages |
|---|---:|---:|
| [Nagoya Railroad west gate guide](https://www.meitetsu.co.jp/train/centrair/station_1201/), two car options | 0/4 | 4/4 |
| Redi metro and bus directions in [English](https://www.redi.fi/en/info/arrival/) and [Finnish](https://www.redi.fi/info/nain-saavut/) | 4/8 | 8/8 |
| [Meguro municipal works](https://www.city.meguro.tokyo.jp/chiikihoken/kosodatekyouiku/ninshin/sikasodan.html) | 0/1 | 1/1 |
| [Sound Transit Kent via Transitland](https://www.transit.land/routes/r-c23j-sline?entityId=SNDR_TL&feedOnestopId=f-c23-soundtransit&feedVersionSha1=2bb4b4dc15f670fc58f0ecdd55bd6e32a7317a47) and a [residential repost](https://pleasenomorgan.com/2019/04/) | 2/2 | 2/2 |
| **Mixed development set** | **6/15** | **15/15** |

No extra IDs in either reading. Using the first passage per publisher and template gives 6/9 before and 9/9 after. The [Shinjuku withdrawal](https://www.shinjuku-kojiinfo.metro.tokyo.lg.jp/author/author21232/equipment_01.html) and the residential case account for the two newly identified restrictions, bringing warnings from 1/3 to 3/3 with zero extra affected IDs. [Yonago's underground parking lift](https://www.city.yonago.lg.jp/item/57989.htm) brings location coverage from 3/4 to 4/4. Local regression checks also retained 580 previously tracked readings and 55 confirmed links in a separate overlapping check. These retests cannot estimate future agency performance.

## What failed after the repair

The [five new passages](carryover-plan.md) were selected after the change, then locked before scoring. Both versions performed identically. Each proposed three correct IDs, no extras and one omission. Observed precision was 3/3, recall 3/4. The small selected group and repeated language make that a weak estimate. The two status probes failed. Only one of two location cues was covered.

* [LaLaport Tokyo Bay P2](https://mitsui-shopping-park.com/lalaport/tokyo-bay/info/1605772.html) identified B but missed the restriction on C. Both are on the south side. A short ID alone loses that context. Possible Mitsui affiliation excludes this as independent operator evidence.
* [Konoha Mall](https://konohamall.com/static/detail/qa) identified B and missed A for the lower floors. [Yokohama clinic directions](https://clinic.beauty.hotpepper.jp/H000720941/map/) identified B and missed that A does not stop at the required floor. That restriction is floor-specific.
* [Dixi](https://dixi.fi/ajankohtaista/) missed the B staircase lift location. The [Kitashinchi public works sign, page 2](https://www.kkr.mlit.go.jp/plan/happyou/thesises/2021/ol9a8v000004bznv-att/aka-11.pdf#page=2) highlighted the location and kept entrance 11-41 out of the IDs.

There was no repair against these five passages. The additional Sendai and Yurikamome readings above kept the same reader. One AI-assisted reading supplied the labels in each batch. Independent adjudication is still needed. [First results](../data/assistance-passages-first.json) · [Retest](../data/assistance-passages-retest.json) · [Five follow-ups](../data/assistance-confirmation-results.json) · [Station follow-ups and variations](../data/assistance-entrances-results.json)

## Does a different ID break the rule?

The [locked exercise](entrances-plan.md) varied the letters, roles, three-digit numbers including leading zeros and unrelated tracks and floors. On **208 invented examples from eight patterns**, the earlier reader recovered 52/156 recommendations and gave 26 extra IDs at exits. The revision recovered 156/156 with no extras. Named warnings rose from 0/78 to 78/78 without losing a correct recommendation or adding a false status. This measures sensitivity to substitutions within those patterns. It cannot measure new writing styles or operator transfer.

## Reproduce

```text
python -B tools/passage_check.py
python -B tools/passage_check.py --current
python -B tools/passage_check.py --confirmation
python -B tools/entrance_check.py
```

These commands check locked predictions and rerun all invented variations locally. For a full replay with the private text snapshots add `--captures artifacts` to each command. The source URLs, fingerprints, labels and prediction offsets are public. The raw passages stay local. A later website may differ. The next valid operator test requires independently labeled first-party outage notices explicitly recommending other equipment IDs. Keep this reader fixed and report the first results per operator, with false IDs, missing IDs and refused decisions visible. [Try the editing comparison](carryover.md).
