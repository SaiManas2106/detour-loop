# Follow-up on work schedules and passenger requests

[Plan before development](works-results.md#next-comparison-specified-before-further-development) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/3ddc166) · [Provisional labels](../data/assistance-dated.json)

December 30, 2026 in Sweden. These 16 publishers were selected after the layout reader was frozen. The reference was prepared with AI assistance before scoring. The screen includes all earlier packets through [works](works-sources.md), registered aliases, hosts, hashes, normalized text and number-masked wording. A project label can still be wrong. The excerpts stay on the study laptop.

| Item | Publisher | Language | Group | Passage |
|---|---|---|---|---|
| machines | [Japan Society for the Promotion of Machine Industry](https://www.jspmi.or.jp/kaigishitsu/img/information20250826.pdf#page=1) | ja | facility | Conference hall renewal |
| castle | [Osaka Castle Main Tower](https://osakacastle.net/cms/public/admin/uploads/presses/pdf/d7fe983befefa0f875f52e24618508b2.pdf?lang=ja#page=2) | ja | facility | Indoor pair and upper floors |
| linkage | [Convention Linkage](https://megurokuchushokigyocenter.jp/news/%E5%8C%BA%E6%B0%91%E3%82%BB%E3%83%B3%E3%82%BF%E3%83%BC%E8%87%AA%E8%A1%9B%E6%B6%88%E9%98%B2%E8%A8%93%E7%B7%B4%E3%81%AB%E5%8F%82%E5%8A%A0%E3%81%97%E3%81%BE%E3%81%97%E3%81%9F%EF%BC%886%E6%9C%8827-2-2-2-2) | ja | managed | Meguro centre dates and interruption |
| adachi | [Adachi City](https://www.city.adachi.tokyo.jp/setubi/1130.html) | ja | control | Kita-Senju deck escalators |
| ministry | [Ministry of the Environment Japan](https://www.env.go.jp/info/ev-info141225/index.html) | ja | control | High zone ranges and visitor timing |
| hermes | [Hermes II](https://www.hermes2.no/no/kjopsvilkar/) | no | transport | Historical ship boarding terms |
| jenssen | [Jenssen Mobility](https://jenssenmobility.no/leie-buss/) | no | transport | Coach reservation |
| dakota | [Dakota Norway](https://dakotanorway.no/faq/) | no | transport | Aircraft access and exceptions |
| aalesund | [Ålesund Taxi](https://www.alesund-taxi.no/maxitaxi) | no | transport | Group transport and equipment notice |
| torghatten | [Torghatten](https://www.torghatten.no/our-routes/1018) | no | transport | Ferry amenities |
| stavanger | [Stavanger Konserthus](https://www.stavanger-konserthus.no/rullestolbrukere-og-bevegelseshemmede/) | no | venue | Power chair seating |
| rockefeller | [Rockefeller Music Hall](https://www.rockefeller.no/tilgjengelighet) | no | venue | Advance arrival recommendation |
| folketeater | [Folketeateret](https://www.folketeateret.no/ditt-besok/tilgjengelighet-og-heiser) | no | venue | Entrance lift capacity |
| cornelius | [Cornelius Sjømatrestaurant](https://corneliusrestaurant.no/faq/) | no | venue | Island venue and folding chairs |
| fredrikstad | [Østfoldmuseene](https://ostfoldmuseene.no/fredrikstad/tilgjengelighet) | no | venue | Museum accessibility |
| osloworld | [Oslo World](https://osloworld.no/nyhet/2022/tilgjengelighet-under-festivalen) | no | venue | Dansens Hus amenities |

## Eligibility and decisions

- The conference hall explicitly suspends two cars and lists three operating cars. Operation alone does not establish a direction. The castle material covers the two indoor units during their work periods, staff prioritization and restricted access upstairs. “The other lift” does not print a replacement ID. The exterior works and the separate normal-service section are outside the excerpt.
- The Meguro centre site identifies Convention Linkage as designated manager. This manager and facility are new to this comparison. Meguro City has appeared before. Report this case separately and test the effect of excluding it. The exception concerning overlap between both closures remains in the passage.
- Adachi lists escalators with a nearby unnumbered elevator as an option. The ministry prints ranges, floor stops and a request to allow more time for certain floors. Do not generate IDs from ranges. Neither control is a positive numbered passenger direction.
- The transport passages include two booking requests, two mobility restrictions and a ferry equipment list. The four actionable venue passages cover seating, arrival, weight or boarding requirements. The museum and festival entries describe facilities. Administrative restrictions and check-in requests deserve review even without an equipment recommendation.
- No new positive original rail detour qualified. Do not count these 16 items toward the precision denominator for transit substitute IDs. No full lift ID is a passenger direction in this group. Keep the two languages separate.
- A [prohibition safeguard](https://github.com/SaiManas2106/detour-loop/commit/63ef4bb) addressed an existing regression test during collection. Use the reader frozen **before** the search for the first comparison. Compare the safeguarded release separately, down to every recorded reading. No further changes based on these 16 passages will enter this comparison.
