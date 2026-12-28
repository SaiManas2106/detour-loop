# Pasted elevator announcements, 2023–2025

This study asks which other numbered elevators a notice recommends when an editor pastes the entire announcement. **Give the reader only the `text` field.** Each `lift` is null. The archive facility IDs and raw fields support verification only. The reader must distinguish outage or status mentions in the heading from recommended alternatives in the prose.

The sample contains **57 distinct notices**, with 25 from 2023, 20 from 2024 and 12 from 2025. Eleven recommend at least one other numbered lift. Eight name one, one names two and two name three, for 16 recommendations counted within notices. Of the 46 controls, 12 include additional numbers such as tracks, bus routes, dates, distances or addresses. Eleven controls consist only of a heading, including six status updates without directions.

Data provided by the Massachusetts Department of Transportation (MassDOT) through the [MBTA LAMP archive](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet). This is historical text, unsuitable for assessing current availability.

## Selection before scoring

Both creation and revision dates had to fall in 2023–2025. The script selects the latest matching `ELEVATOR_CLOSURE` revision per alert with a numbered elevator in the heading. It imposes no facility ID requirement. The stored `text` joins the original nonempty heading and description with two line feeds. A heading without a description stays unchanged.

| Selection step | Remaining |
|---|---:|
| Matching alert IDs | 6,289 |
| Exclude previously used alert IDs | 6,091 |
| Remove exact normalized matches to prior descriptions or complete notices | 393 |
| Retain one per normalized heading and description combination | 137 |
| Exclude close matches against prior and retained notices | 65 |
| Remove embedded descriptions and reordered directions | 57 |

The exclusion set covers the original five samples plus the Boston, recent and network studies. Only IDs, headings and descriptions were used. The script compares Unicode NFKC, case-folded letters only, ignoring numbers, punctuation and spaces. Empty descriptions do not match one another. It keeps earlier alert IDs first. Both complete texts and nonempty descriptions are compared with Python `SequenceMatcher` at a 0.90 cutoff, with the candidate first and `autojunk=False`.

The last pass excludes exact containment of a description in another when the shorter has at least 20 normalized letters. It also checks the 0.90 cutoff after sorting normalized sentence fragments so swapping boarding and exit instructions does not create a new case. All surviving notices were retained.

## Interpretation and verification

Two independent AI readings agreed on the recommended ID sets for all 57 notices. The second reviewer saw only a sequence number and the text. No humans have confirmed these labels. Expected IDs include all numbered lifts explicitly recommended for any route or optional detour, once in first-mention order. Status references, closed lifts, street addresses and unnumbered alternatives do not qualify. Only the eight listed sample sets were checked for prior exposure. Familiar stations, partial directions and repeated incident types can remain.

Every retained alert happened to have a structured facility ID. The test withholds that field. There are no examples with several explicitly numbered closed lifts in the heading. The small number of positive notices and the concentration of controls limit precision estimates. Report the group separately from description-only tests.

Run `python -B tools/sample_whole.py LAMP_RT_ALERTS.parquet --check` with the [Boston study archive snapshot](boston-study.md) and the same eight prior samples. The script reproduces selection, verifies the original source fields and checks annotation structure. The LF-normalized SHA-256 of `data/real-whole.json` is `11af36e1f49448302a59e81f53247e84dc6aea8334f1c9610e57ff3c63132dee`.
