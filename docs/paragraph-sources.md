# Field test of entrance conditions and multi-line directions

[Plan](review-depth-plan.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/b6d21c6) · [Registered labels](../data/assistance-paragraphs.json)

December 29, 2026. We selected 18 passages after freezing the reader and labeled them before running it. Twelve are first observations from different publishers. Six comparison cases reuse an operator, a venue or a possible common feed. Preserve all outcomes. These are targeted, AI-assisted labels without independent human review.

A passenger lift ID counts once in a passage. Keep floors, room numbers, parking lots, station names, entrances and directions separate. Count a condition when the advice depends on a particular approach, a need for assistance, or access to a service. Choosing among destinations alone does not impose an eligibility condition. In a renovation notice, count the lift the writer steers readers away from as a warning to verify. Nothing here establishes a live outage. Compare an exact place phrase when the writer locates the lift. The airport map mentions only a floor. A position in a map legend can be a key rather than a lift number.

| Source | Reading | What the editor should check |
|---|---|---|
| [University of Manitoba](https://umanitoba.ca/st-pauls-college/sites/st-pauls-college/files/2026-04/know-before-you-go-the-herons-journey.pdf#page=1) | transcribed | Festival access PDF, driving paragraph on page 1. Lifts 6 and 4 for drivers. Work on 5. This is the one primary passage at this venue. |
| [Minor Lab, University of Virginia](https://minorlab.org/static/pdf/pinn_hall_directions.pdf#page=3) | transcribed | Page 3, step 4. Entrance 1 to lift 1, entrance 2 to lift 2. A correct pair of IDs cannot establish correct assignments. |
| [St. Paul’s Hospital Vancouver](https://www.stpaulsmaternity.ca/wp-content/uploads/2022/02/Jul-2017-Having-Your-Baby-at-S-Pauls-Hospital.pdf#page=4) | transcribed | PDF page 4, printed page 6. Three legend entries with explicit lift directions to the chapel, roof garden and cafeteria. Count 3, 4 and 5. |
| [MMCGME Services](https://www.mmcgmeservices.org/uploads/4/2/2/3/42234941/directions_for_interior_event_spaces_at_the_union_depot.pdf#page=1) | transcribed | Veterans Gallery directions on page 1. Lift 6 from lots B and C, 4 from A. Floor 2 is the destination. Retain the parking context. |
| [University of Illinois Springfield](https://www.uis.edu/peoria/contact) | direct | Elevator-needed heading plus two lines of directions. Lift 5 and a floor. The heading limits this instruction. |
| [Memorial University of Newfoundland](https://www.hss.mun.ca/nexus/uploads/media_item/42/media_file/cb79f4708772feac1253859f0b16fcf9.pdf#page=10) | indexed | Science Building PDF, two labeled elevator routes on page 10. Either lift 1 or 2. Their door directions are part of the route. |
| [Grand Plaza Serviced Apartments](https://grand-plaza.co.uk/this-week-only-10-discounts-on-fridays/) | direct | Laundrette directions use lift 2. A service price and opening hours do not restrict access to that lift. |
| [BikiWax](https://www.bikiwax.com/mississauga/) | direct | Step 8. Lift 5 is repeated. Level 2 is a destination. |
| [Rhode Island Airport Corporation](https://flyri.com/riac/badging/) | indexed | Office map caption. Garage letters and third floor. No unit number. |
| [Livetrafikk](https://livetrafikk.no/vestfold-telemark/avvik) | direct | Skøyen notice heading and body. 3 and 4 refer to tracks. Third-party feed. |
| [VAG Verkehrs-Aktiengesellschaft Nürnberg](https://www.vag.de/fileadmin/user_upload/06_dokumente/Services/Serviceversprechen_2023.pdf#page=2) | indexed | Service promise. The taxi depends on a lift fault and the passenger needing the lift. No actual closure asserted. |
| [Washington State Society for Healthcare Engineering](https://wsshe.org/wp-content/uploads/2019/12/WSSHE-Training-Directions-and-Map-to-PSPH.pdf#page=1) | indexed | Conference room directions. Main entrance, lifts 3 and 4. Room and floor numbers are unrelated. |
| [TransPennine Express](https://www.tpexpress.co.uk/travelling-with-us/station-information/canterbury-east) | direct | Canterbury East station message. Platform 1 is affected. Publisher may share a rail feed. Excluded. |
| [EFA](https://efa.de/efaws2/default/XSLT_ADDINFO_REQUEST?filterDateValid=29-12-2026&filterDateValidComponentsActive=1&filterLineList=1&filterShowList=1&filterShowPlaceList=1&itdLPxx_version=text&language=en) | direct | Dedensen/Gümmer station heading and message. Tracks 2 and 3. Shared regional information. Excluded. |
| [Dry Cold Productions](https://www.drycoldproductions.ca/tickets) | direct | Same Winnipeg theater as the festival PDF. Walking and transit section only. Take 4 while 5 is under renovation. The separate driving paragraph mentions 5 too. Verify before combining the advice. |
| [Prairie Theatre Exchange](https://www.pte.mb.ca/files/file/637572aa3be73/Prairie-Theatre-Exchange-Venue-Guide-compressed.pdf#page=3) | transcribed | Same Winnipeg theater, PDF page 3. From parking use 6 with its street entrance landmark. |
| [Union Depot](https://www.uniondepot.org/wp-content/uploads/2020/01/Union-Depot-Event-Guidebook-2020-2.pdf#page=10) | transcribed | Same station as the gallery. Page 10 gives event delivery instructions. Lifts 5 and 6 are in the loading context. The dimensions are unrelated. |
| [Sound Transit](https://stlive.net/alert/22529) | indexed | Alert 22529 on ST Live. Unit 2 unavailable. Use 1, G1 and G2 according to starting point. Same operator and repeated wording as earlier work. |

The new publishers comprise four inspected PDF passages, four pages accessed directly and four indexed excerpts. We used the original language, joined split PDF or HTML text in reading order, normalized some typography and removed navigation. Indexed excerpts may be stale. URLs can change. Captures are private. The public record includes passage hashes, labels and scored evidence positions.

No first-party transit outage from an unseen operator named a numbered alternative here. The Manitoba guide is a venue instruction. A German taxi contingency and a Norwegian rail alert cannot establish replacement-ID accuracy. A separate [Rideau alert](../data/assistance-regions.json) was already in the corpus and was excluded.
