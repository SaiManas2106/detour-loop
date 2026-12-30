# First readings after the equipment model freeze

[Model and weights at 8da8731](https://github.com/SaiManas2106/detour-loop/commit/8da8731) · [Evaluation rules](relations.md#prospective-rule-for-the-next-field-test) · [Locked references](../data/assistance-wayfinding-closure-transfer.json)

## Scope fixed before prediction

On 30 December 2026 we looked for outages offering substitutes, coordinated instructions and misleading numbers across public ferry, bus, metro, rail and building bulletins. This is a targeted sample. No new transit operator in this batch explicitly names a replacement by equipment ID. The Long Island outage is the only direct outage from a new operator. The operator's phone menu provides a negative control. Even a perfect reading cannot establish precision on that population.

The original-language passages are local. AI-assisted labels and fingerprints were recorded before either reader was run. The same evaluator chose the examples and designed the changes. Dynamic alerts can change. List markers, PDF extraction and line breaks may differ from the live pages. These are historical examples for editors.

All 16 texts have different masked patterns. We checked normalized fingerprints, prior hosts, aliases and passage containment against 1,403 earlier texts and within this group. Six excerpts overlapped earlier material and were excluded before prediction (Watergate, Kumatori, Wohl, Science Wing and two at Wilfrid Laurier). We keep Sound Transit, related infrastructure and the two phases of the same University of Virginia project in the familiar group. Prior work included a university lab. The Singapore club is an indexed notice only. The aviation authority's PDF step is a guide. Standing ferry guidance, venue instructions and a retrospective stay separate from the primary test.

Count distinct passenger links and affected links separately per passage. A lift explicitly offered for use during work counts as a passenger alternative. A static inventory alone does not. Count sequential withdrawals as affected even when the dates differ. For location-only alternatives require the distinguishing phrase and a covering highlight. In the two-stage station example we score the exit identifier. Treat undesired location prompts on controls separately from extra passenger IDs.

| Source | Group | Label rationale |
|---|---|---|
| [Bridgeport and Port Jefferson Ferry](https://www.pjferry.com/info/elevator-alert) | operator outage | Vessel lift under repair. The number in the call instructions selects a phone menu. |
| [Owen Sound Transportation Company](https://www.ontarioferries.com/support/accessibility) | operator guide | Standing guidance for limited onboard access during unloading directs passengers to lifts on the dock. |
| [BC Ferries](https://www.bcferries.com/web_image/hce/h51/9004333006878.pdf#page=6) | operator report | The operator describes a past failure and restoration on one vessel. |
| [Öresundslinjen](https://helpdesk.oresundslinjen.se/hc/sv/articles/40181811722513-Hiss-p%C3%A5-f%C3%A4rjan) | operator guide | Description of ordinary car deck access without an alternative. |
| [KreisVerkehr Schwäbisch Hall](https://kreisverkehr-sha.de/aktuelles/verkehr/) | authority outage | The working lift serves two tracks. The numbers refer to tracks. |
| [Sound Transit](https://www.soundtransit.org/ride-with-us/service-alerts) | operator outage | A garage closure directs passengers to the neighboring lift. |
| [Sound Transit](https://www.soundtransit.org/ride-with-us/service-alerts) | operator outage | A closure is followed by two steps up, the last at a lettered exit. |
| [Sound Transit](https://www.soundtransit.org/ride-with-us/service-alerts) | operator outage | The alternative is next to the walkway to the boulevard. |
| [Circuit Performing Arts Theater](https://www.circuitperformingartstheater.com/accessibility-services/) | facility guide | Five guest lifts serve different floors of the theater. |
| [Mitsubishi Jisho Property Management](https://www.leasing-mjpm.com/files/news_230613131321.pdf#page=8) | facility guide | Visitors are directed to a pair of parking lifts marked by a range. |
| [Rancho Santiago Community College District](https://rsccd.edu/Departments/BusinessServices/Documents/PRC/PRC_2018-19/PRC_Materials_9-5-2018.pdf#page=24) | facility outage | Two lifts will be withdrawn sequentially without explicit passenger directions. |
| [University of Virginia School of Medicine](https://news.med.virginia.edu/community/mckim-hall-elevators-being-upgraded/) | facility outage | During the first upgrade a second lift serves all floors. |
| [University of Virginia School of Medicine](https://news.med.virginia.edu/community/mckim-hall-elevators-being-upgraded/) | facility outage | The later phase reverses the roles with one floor excluded. |
| [Rhein-Main-Verkehrsverbund](https://www.rmv.de/c/fileadmin/documents/Stationsplaene/Frankfurt-Flughafen.pdf#page=1) | authority guide | Two pairs of numbered lifts are listed in an inventory with floor and platform numbers. No instruction or outage. |
| [Civil Aviation Authority of Singapore](https://isomer-user-content.by.gov.sg/175/78071cc5-669e-444e-a596-709e8e28ff9b/ic-2-2023-relocation-of-my-pel-hub-to-changi-airport-terminal-2-basement.pdf#page=4) | authority guide | A numbered step directs visitors to a pair of lifts at an airport. Two floor numbers must be ignored. |
| [Singapore Recreation Club](https://src.org.sg/SRC-Transformations/Details/30/Lift-Upgrading-Works) | facility outage (indexed) | One passenger lift is under upgrade. The other is offered as the working unit during the same period. |

## Separate stress test

[18 new layouts](../data/relations/stress.json) use four sets of three disjoint codes in three cyclic assignments each. The 216 generated texts share wording within each layout. Report both exact sets together, each role separately, losses and variation under relabeling. A withdrawn instruction is obsolete, a question leaves status unresolved, and employee access is outside passenger scope. The layouts were written after the model freeze. They never contribute observations to the operator score.

## Results before adding document structure

[Pre-scoring commit](https://github.com/SaiManas2106/detour-loop/commit/57ab6d2) · [First readings](../data/assistance-wayfinding-closure-transfer-first.json) · [Retest](../data/relations/document-retest.json)

The new ferry outage produced zero false links. It has no passenger ID, so precision and recall on new operators are **undefined**. No operator can be omitted while retaining a test. Of the eight other direct cases the first reader found four of nine passenger links with no extras. Six known or related cases produced one correct and two extra links, with one missed. The indexed club notice contributed one missed link.

Both false suggestions in the [two-phase project](https://news.med.virginia.edu/community/mckim-hall-elevators-being-upgraded/) referred to the equipment being upgraded. The first model could see the numbers but lost the subject between the heading and a later reference. We also saw a list whose introductory instruction applied to more items than the reader recognized. On seeing these errors we moved the whole set to development and preserved the first score. No threshold was selected on these passages.

The [document reader](../lift_document.py) connects adjacent heading and status, list and rows, and equipment and status cells. It limits withdrawal, question and employee-only evidence to its scope. It retains original offsets, treats numbered tracks as locations and keeps proposed repairs separate from claims about current service. Human review remains mandatory.

| All 16 mixed passages | Passenger correct / extra / missed | Precision | Recall | Affected correct / extra / missed | Exact locations |
|---|---|---:|---:|---|---:|
| Previous release | 5 / 2 / 7 | 71.43% | 41.67% | 3 / 0 / 5 | 1/5 |
| Frozen role model, first reading | 5 / 2 / 7 | 71.43% | 41.67% | 5 / 0 / 3 | 1/5 |
| Document reader, familiar retest | 11 / 0 / 1 | 100% | 91.67% | 7 / 0 / 1 | 4/5 |

The remaining missed IDs are in the indexed upgrade. There were zero extra location prompts on the controls. At the airport, the same bridge appears twice. The locked coordinate points to the walking step, while the revised reader highlights the occurrence in the lift instruction. We keep the original score. Across the earlier 1,403 texts the latest reader preserved every ID set from the role model.

Across the 216 additional stress cases the original, role and document readers got both roles exactly right on 120, 156 and 216 respectively. The role model's passenger precision was 192/216 (88.89%) and recall was 192/204 (94.12%). Replacing all three codes gave the same role assignment within each of the 18 templates, even when wrong. The document reader got 204/204 with zero extras after the errors were seen. These constructed edits measure regressions only.

Run `python -B tools/relation_field.py` and `python -B tools/document_study.py` to recount the locked results and rerun the contrasts. Add `--captures artifacts` with the original archive for inference and source integrity checks.

[Next field check with the document reader frozen](frozen-operators.md) · [Private review procedure](operator-panel.md)
