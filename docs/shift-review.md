# No changes. What does the next editor inherit?

An editor opens the second pair of Buenos Aires reports. The list of status changes is empty. Can the next shift put away the outage file?

**Keep 16 directions on hold.** Both reports still mark their lifts stopped. At Diagonal Norte on line C, one station note brings together three different lifts. The next editor can open each one, see both reports and check the draft separately.

![Shift handoff for Buenos Aires. Lifts 1, 2 and 3 at Diagonal Norte all appear stopped in reports B and C.](shift-handoff.png)

[Read the complete exported brief](shift-brief.txt) · The first station note covers all three lifts. The file also lists every other reference and both registers. No installation or sign-in is required to read it.

## Run the handoff in 30 seconds

1. Run `python -B tools/board_review.py` and open `artifacts/Lift-report-review.html`. The same tool runs in the private desk under **Test notices**.
2. Select **Buenos Aires · B and C** or open the file with `#shift` at the end of its address. Choose **Lift 2** at Diagonal Norte. The two source rows explain why that direction remains on hold.
3. Filter to **Both listed**. Choose **Save shift brief**. The private text file still has every flag, all further route checks and both source registers. A filtered screen cannot truncate the next editor’s list.
4. Switch to **Prague** and expand **Shift handoff**. At Radlická the same number appears twice. The brief keeps both rows and asks for verification. The two Prague views have no reliable time order.

## What changes in the work?

The [comparison plan](https://github.com/SaiManas2106/detour-loop/commit/bf86896) was fixed before downloading report C. The [operator reports](https://emova.com.ar/index.php/accesibilidad/) are real. We created one draft per distinct printed lift reference in each pair. The table compares three ways of preparing a brief. A flag means the reports differ, both indicate a stop, or the evidence is unresolved.

| Reports | Changes only | Flags omitted by changes alone | One note per flag | One note per station and line | Flags kept | Other route checks |
|---|---:|---:|---:|---:|---:|---:|
| Buenos Aires A and B | 1 | 16 | 17 | 13 | 17/17 | 98 |
| Buenos Aires B and C | 0 | 16 | 16 | 12 | 16/16 | 99 |
| Prague, two views | 1 | 2 | 3 | 3 | 3/3 | 82 |

**Four fewer notes to prepare in B and C.** Diagonal Norte groups three flags into one note. Uruguay on line B and Retiro on line E each group two into one. This reduces note count by 25% against one note per flag. The editor still has 16 individual equipment checks. In Prague each flag belongs to a different station so the note count stays the same. These are counts under a defined workflow. We have no measured staff time, calls avoided or rider outcomes.

An editor who already keeps a station checklist may write just as few notes. The other benefit is traceability. The next editor can see the exact report rows behind the hold, even if the previous editor was looking only at changes when exporting the file.

### Why the second comparison matters

- In the [earlier comparison](board-review.md), 69 lifts moved rows. Thirteen apparent status differences by row became one after matching printed IDs.
- The next download came at **22:31:20 UTC** on December 30, 2026, following B at 22:02. The source still covered six lines and 85 station records during service hours. The same 115 passenger lift keys, station labels at 42 stations and asset codes were present. This time 66 lifts moved rows. All 12 apparent changes by position involved different lifts. Every matched pair had identical status.
- The reports say nothing about intermediate events. The two comparisons share B and the same network. They measure repeatability of a structured lookup. They supply no evidence for the [language reader’s 95% target](numbered-validation.md).

### What the brief preserves

We group on the exact operator, line and station keys. Station names, draft labels, shared lift numbers and row positions never decide membership. A repeated draft remains a separate reference. Differences and unknowns stay in the station notes. A lift listed twice as working still needs a route check. The reports cannot prove where a lift goes or whether it is available now.

For private input, **Save shift brief** exports every supplied draft label and both full reports, including rows outside the queue. Keep that file private. The selected **Save review note** exports just the individual comparison. Editing a draft or report clears the on-screen handoff. Previously downloaded files are snapshots. The tool sends no messages and authorizes no publication.

## Check the result

[Reports A and B](../data/relations/board-followup.json) · [Report C](../data/relations/board-third.json) · [Independent count](../tools/board_review.py) · [Browser code](../web/board-match.js)

```sh
python -B tools/board_review.py
python -B -m unittest discover -s tests -p test_board_review.py
node tools/check_board.cjs
```

The Python count rebuilds the categories from the projected reports. The JavaScript test compares all three pairs with those counts and verifies each reference occurs exactly once in the exported brief. In 345 additional simulations we removed, repeated or marked one report C row unknown, in turn for every lift. Every affected reference remained visible for review. These simulated faults stay outside the table.

With original captures, `python -B tools/board_review.py --captures artifacts` verifies the three digests and projections. With Playwright and Chrome, `node tools/check_board_ui.cjs` checks the offline file at five widths and the private desk on loopback, including navigation, edits and filtered exports. It compares the downloaded text with the [public example](shift-brief.txt) even when a search has hidden every result. To regenerate the example locally after building the page, use `node tools/check_board.cjs --example` and inspect `artifacts/shift-brief.txt`.
