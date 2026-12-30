# Did lift 3 reopen, or did the row move?

At **San José de Flores** in Buenos Aires, row 19 of the first report showed lift 3 stopped. In the next report, row 19 showed a working lift. Would you reuse a draft that sends passengers to lift 3?

![Two Emova reports show lift 3 stopped and lift 1 working in the same row position.](lift-row.png)

<details>
<summary><strong>Follow the printed number</strong></summary>

![Matching by lift number finds lift 3 in row 20 of the second report. Both reports list it as stopped.](lift-number.png)

**Keep the draft on hold.** The working unit in row 19 was lift 1. Lift 3 had moved to row 20 and both reports marked it stopped.

</details>

## Where the editor starts

**[Follow the next shift →](shift-review.md)** In a third report, 12 apparent differences turned into zero after matching lift IDs. Sixteen references still need a stop warning. The next editor can inspect them in 12 station notes.

The [Emova accessibility board](https://emova.com.ar/index.php/accesibilidad/) describes lifts at each subway station. We compared two downloads of its [public feed](https://apiaccesibilidad.emova.com.ar/Accesibilidad.svc/getlineas) on December 30, 2026. A proposed instruction for each printed lift number gives us 115 example drafts at 42 stations. The reports are real. We constructed the drafts.

| What the two reports say | References | Editorial action |
|---|---:|---|
| Different status | 1 | At Congreso on line A, lift 1 went from stopped in report A to reported working in B. Confirm which report applies. |
| Stopped in both | 16 | Keep the directions on hold. They still point to a reported stop. |
| Reported working in both | 98 | Check the journey and access conditions before reuse. A status cannot establish where the lift goes. |

If an editor has already reviewed all 115 references, only **one** status comparison needs a fresh decision on a change. The queue retains the 16 continuing stops and all unchanged references. The tool has no evidence of when any lift operated or how much staff time this saves.

**Why matching matters.** Across 25 stations, 69 of the 115 lifts changed row positions. Comparing status by position alone suggested 13 changes. Twelve of those paired different lifts at six stations. Six appeared to go from stopped to working, and six the reverse. Matching on operator, line, station and printed ID found one difference. This is a diagnostic added after a test exposed the ordering issue. Row comparison is a deliberately simple control. We have no evidence an operator uses it.

## What this fixes

The [earlier editor audit](identity-audit.md) tested 40 constructed instructions at the 13 stations with stops in the first report. The text desk held all 40 but gave **zero specific stop warnings** for the 17 stopped lifts. With the printed reference supplied and a structured report available, the new lookup identified **all 17** and flagged **none of the other 23** as stopped. It still requires a person to confirm the printed reference. The nine Italian cases in the earlier audit concern prose and remain outside this check.

Across all 115 lifts the same lookup matched 17 recorded stops in the first report and 16 in the second, with no extra stop warning against either set of flags. These counts verify a lookup against the source fields it reads. They measure neither the [frozen model’s precision](numbered-validation.md) nor the accuracy of operator reports.

A tempting shortcut can identify another lift even when the station is correct. At Correo Central, internal **A1** maps to passenger **4** and **A4** to passenger **1**. Both were listed as working. In 115 simulations we changed one lift at a time from an all-working copy. The printed-ID check isolated all 115 changes and left 13,110 other comparisons unchanged. Using only the digits after A would find 95, identify a different lift in 13 and yield no number in seven.

**Second network.** Each [Prague view](network-watch.md) contains 86 lift rows after excluding platforms, with 85 distinct station and lift keys. Direct and indexed views gave one and two matching stop flags respectively, with no extras. The comparison preserves the leading zero on 012, flags conflicting reports at 398 and retains both copies of 417 at Radlická as ambiguous. The remaining 82 references were listed in both. The views have no reliable time order.

## Can an unrelated station change the answer?

The [automated stress test](../tools/check_board.cjs) shuffles the two reports and draft queue independently 100 times. It adds 300 lookalike records across the runs, changing only the operator, line or station in the key. All 11,500 comparisons agreed with a direct search of the original reports, including when we reversed the reports. For 400 further runs, removing a row, duplicating it, changing its asset code or marking it unknown made just the intended reference unresolved. These constructed checks reuse the same 115 lifts. They add no operator or passenger evidence.

## Try it locally

Run `python -B tools/board_review.py` and open `artifacts/Lift-report-review.html`. Or start `python app.py` and open **Test notices → Check drafts against two lift reports** on the private desk. No account or API request is needed. The public tour is unchanged.

1. Expand **Why do 13 apparent changes become 1**. Switch from **By row** to **By lift ID**. Try row 4 for the real disagreement.
2. Select **Both stopped**. Use **All drafts** and search for Congreso. The match for Congreso Tucumán belongs to another line. Choose **Why does A1 mean lift 4?** to see a code mismatch.
3. Switch to Prague and open **Unresolved**. The repeated entry prevents a single unambiguous reading.
4. Choose **Use my reports** and load the fictional rows. Try changing 07 to 7, or remove one report row. Results clear as soon as an input changes. **Save review note** downloads the selected evidence locally. Keep exports private.

For your own data, enter one explicit lift reference per draft row. For multiple lifts in one instruction, supply each separately. The label is for identifying the draft and is never parsed as evidence. Separate fields with vertical bars. There is no header. Draft fields are operator, line, station, printed ID and draft label. Report fields are operator, line, station, printed ID, internal code and status. Status must be `listed`, `stopped` or `unknown`. Use `-` if no internal code is available. IDs are case sensitive. Surrounding whitespace is trimmed. Empty, malformed and oversized inputs fail with a visible message. Missing rows, changed codes, duplicate numbers, shared codes and unknown statuses require review. The queue includes supplied drafts only. This feature cannot confirm that an editor supplied every relevant ID or pasted a complete, current board.

## Reproduce the measurements

[Comparison fixed before the second download](https://github.com/SaiManas2106/detour-loop/commit/05da755) · [Projected report rows in source order](../data/relations/board-followup.json) · [Browser matcher](../web/board-match.js) · [Independent count](../tools/board_review.py)

Both captures contain six lines and 85 station records. The projection preserves passenger lift rows only, including the line and station keys. Stairs, platforms and moving walks are excluded. Both reports were in service hours. The key sets and internal codes were stable. The second download was at 22:02 UTC. Original JSON stays local. The projected rows are sufficient to reproduce the measurements without a live call.

```sh
python -B tools/board_review.py
node tools/check_board.cjs
python -B -m unittest discover -s tests -p test_board_review.py
```

With all three original downloads, `python -B tools/board_review.py --captures artifacts` also verifies the source digests and projections. With Playwright and Chromium, `node tools/check_board_ui.cjs` checks the offline page and private desk, including keyboard controls, edits and exports. The two networks were already known to the project. These checks supply no additional human responses or new-operator passenger instructions.
