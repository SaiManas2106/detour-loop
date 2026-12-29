# The lift numbers match. Who should use them?

In **Quick tour → Catch a lift swap**, choose **Try a harder swap with matching lift IDs**. An editor sees both lifts 23 and 41 in the draft. The paragraph for passengers leaving the station now sends them toward the platform. Compare the highlighted instructions. Switch to **Whole paragraphs moved** to see a valid reordering. The reader keeps the exit instructions with the exit heading.

![Two versions of the exit instruction show different first lifts, followed by a comparison of missed errors and false alarms.](assignment.png)

## What changes for the editor

A list of IDs can miss a change of destination. Checking numbers in reading order can flag a valid rewrite. Detour Loop links the explicitly introduced parts of each passage, then compares the lift references within them. It shows the first discrepancy and the original evidence. A plain choice between two lifts can appear in either order. The editor must review unclear wording and authorize any publication.

### First test on 35 Boston notices

Data provided by **MassDOT** via [MBTA LAMP](https://performancedata.mbta.com/). [Selection and labels](instruction-plan.md) · [Earlier readings](../data/instruction-first.json) · [Retest](../data/instruction-retest.json)

| Check on the same simulated drafts | Changes caught out of 73 | Valid drafts flagged out of 62 |
|---|---:|---:|
| Previous full-draft check | 0 | 0 |
| Number order with the correct reference IDs supplied | 43 | 23 |
| Revised comparison on retest | 73 | 0 |

**30 more discrepancies surfaced and 23 fewer false alarms** compared with checking number order on these edits. This measures the quality of prompts an editor would see. It does not establish time saved. The earlier desk always required review, even when it reported matching numbers.

The 73 changes included 31 number swaps, 22 swapped introductions and 20 combinations of a number swap and a paragraph move. The 62 controls included 35 vocabulary edits, 22 intact paragraph moves and five cases with interchangeable choices. A pair joined by an ampersand was ambiguous. The revised desk referred that extra draft for manual comparison. Earlier [copy and wording checks](prose.md) retained all 792 decisions.

### Does the result carry to different instructions?

We [froze the Boston version](assistance-plan.md) and tested a new set of edits on 19 **previously seen** [Sound Transit notices](cross-agency.md). The same short phrases and stations recur. Step numbers, exit codes and unaffected details stayed fixed. The 26 controls consist of 19 identical copies and seven reordered choices. For examples of the original material, see archived notices [21244](https://stlive.net/alert/21244) and [22529](https://stlive.net/alert/22529).

| Equipment comparison | Changes flagged out of 12 | False alarms out of 26 | Referred without an equipment verdict |
|---|---:|---:|---:|
| Number order with the correct tokens supplied | 12 | 7 | 0 |
| Boston comparison internally | 9 | 0 | 15 |
| What the desk exposed on first use | 6 | 0 | 18 |
| Revised desk on the same edits | 12 | 0 | 0 |

The first result exposed two problems. A manual movement check hid three equipment discrepancies. Four edited drafts also lost IDs in a parenthesized choice with a numeric code first. The revised reader compares those choices using the same model with the letter-prefixed option first, then restores the original text positions. The desk displays movement warnings alongside equipment discrepancies. Correctly matching IDs still cannot resolve a movement warning. [First comparison](../data/assistance-first.json) · [Initial desk decisions](../data/assistance-visible.json) · [Recheck](../data/assistance-retest.json)

## What if there is no replacement number?

Choose **Test notices → Inspect one notice with the local AI → A stairlift with staff assistance**. Try **Load limit changed**, then expand the original conditions. The Japanese example and numbers in the demo are invented. The reader compares the source wording and flags changes for verification. It does not calculate equipment suitability.

* **Initial notices.** Sagami Railway’s [Shonandai](https://cdn.sotetsu.co.jp/media/2020/train/station/shonandai-notice-03.pdf#page=1) and [Nishiya](https://cdn.sotetsu.co.jp/media/2025/news/info-train-2025-09-26-02.pdf#page=1) elevator works specify staff help. [Sagamino](https://cdn.sotetsu.co.jp/media/2025/train/stations/sagamino-notice-02.pdf#page=1) is a separate escalator control. Kobe’s [Itayado](https://kotsu.city.kobe.lg.jp/news/information/subway/%E6%9D%BF%E5%AE%BF%E9%A7%85%E3%81%AE%E3%82%A8%E3%83%AC%E3%83%99%E3%83%BC%E3%82%BF%E3%83%BC%E6%9B%B4%E6%96%B0%E3%81%AB%E4%BC%B4%E3%81%86%E5%88%A9%E7%94%A8%E5%81%9C%E6%AD%A2%E3%81%AB%E3%81%A4%E3%81%84/) notice came from indexed text because the direct page returned an error. Initially none of the three assistance passages surfaced in the condition excerpts. The revision highlighted all three and left the control clear. [Sources and scope](../data/assistance-sources.json)
* **Further operators.** Two Odakyu bulletins at [Shonandai](https://oerhost-origin.jp/support/eeles400000005fa-att/elevator-kouji240802.pdf#page=1) and [Odakyu Nagayama](https://oerhost-origin.jp/support/h3de7600000061mw-att/nagayama-elevator250707.pdf#page=1) use similar wording. Seibu’s [Koku-koen](https://www.seiburailway.jp/file.jsp?id=23675#page=1) and [Tamagawa-josui](https://www.seiburailway.jp/file.jsp?id=23680#page=1) detail equipment constraints and time. [Nerima](https://www.seiburailway.jp/file.jsp?railway%2Fstation%2Ffile%2F20241217_nerima_ev.pdf=#page=1) describes a detour without that device. The [first run](../data/assistance-transfer-first.json) surfaced **9 of 14** selected details. It missed a guard instruction, two equipment load limits and two time estimates. The [retest](../data/assistance-transfer-retest.json) surfaced all 14. We scored the presence of original excerpts, including both dimensions where stated. The 14 details come from five notices with repeated templates.
* **Limits.** Seven directly accessed elevator notices, one escalator control and one indexed elevator notice yielded no extra recommended IDs. None specified a numbered replacement. These results cannot establish 95% precision or retained recall at new operators. The judgments were AI-assisted and have no independent human confirmation.

## Reproduce

Run `python -B tools/verify.py` or use the following checks separately. The public Boston replay regenerates the drafted passages. The other audits verify saved results and pairing without redistributing the original texts.

```sh
python -B tools/instruction_audit.py
python -B tools/instruction_audit.py --current
python -B tools/assistance_audit.py
python -B tools/assistance_audit.py --current
python -B tools/condition_transfer.py
python -B tools/condition_transfer.py --current
```

On the development computer, add `--captures artifacts` to the last four commands to check source digests and run inference again. The earlier 580-reading regression and the 55 expected recommendations across 62 known notices stayed unchanged. Samples can overlap. No results were pooled across operators or tasks.
