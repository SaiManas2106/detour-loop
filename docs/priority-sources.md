# Norwegian assistance and separate elevator work notices

[Prior plan](priority-plan.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/1e066d9) · [Labels](../data/assistance-priority.json)

December 29, 2026. Project labels prepared with AI assistance before running either reader. The Norwegian sample has six passenger instructions and six controls. It includes two airlines, reported separately from the ten surface and ferry publishers. A rider must take an action, preserve a qualification or observe a specific limit to count as an instruction. General space descriptions, accessible equipment and duties of staff alone are controls. ID fields require printed equipment identifiers. Booking deadlines, floor numbers, times and counts of cars do not qualify.

| Item | Publisher | Language | Group | Passage |
|---|---|---|---|---|
| buss | [FlixBus](https://www.flixbus.no/service/reisende-med-funksjonsnedsettelse) | no | Surface or ferry | Advance seat request |
| ekspress | [NOR-WAY Bussekspress](https://www.nor-way.no/reiseinfo/rullestol-paa-bussen-og-spesielle-behov/) | no | Surface or ferry | Wheelchair notification |
| trond | [AtB](https://www.atb.no/tilgjengelighet/) | no | Surface or ferry | Wheelchair securement |
| rodne | [Rødne](https://rodne.no/ofte-stilte-sporsmal/er-batene-tilrettelagt-for-rullestol-barnevogn-og-lignende/) | no | Surface or ferry | Boat boarding and reservation |
| norair | [Norwegian Air Shuttle](https://www.norwegian.com/no/reiseinformasjon/spesielle-behov/rullestoler-og-andre-hjelpemidler/) | no | Airline | Assistance handoff |
| sas | [Scandinavian Airlines](https://www.sas.no/reiseinfo/assistanse/rullestol) | no | Airline | Mobility request window |
| vy | [Vy](https://www.vy.no/kundeservice/tilgjengelighet) | no | Surface or ferry | Train equipment |
| fram | [FRAM Møre og Romsdal](https://frammr.no/reise/tilgjengelegheit/) | no | Surface or ferry | Bus and fast ferry access |
| agder | [Agder Kollektivtrafikk](https://www.akt.no/kundeservice/tips-og-rad-for-a-reise-med-akt/a-reise-med-funksjonsnedsettelser/) | no | Surface or ferry | Bus equipment and call button |
| oslex | [OSL-ekspressen](https://www.oslekspressen.no/pa-bussen/regler-og-fasiliteter/) | no | Surface or ferry | Bus ramps |
| kolumbus | [Kolumbus](https://www.kolumbus.no/om-kolumbus/universell-utforming/) | no | Surface or ferry | Fast ferry facilities |
| skyss | [Skyss](https://www.skyss.no/reise/nyttig-reiseinformasjon) | no | Surface or ferry | Bus flex space |
| hewitt | [Hotel Hewitt Koshien](https://hotel-hewitt.com/assets/pdf/hw-oshirase251102.pdf#page=1) | ja | Building | Hotel lift modernization |
| sapporo | [Hokkaido Municipal Employees Mutual Aid Association](https://www.hokkaido-kyosai.jp/ckfinder/userfiles/files/2shiyosho-00.pdf#page=1) | ja | Work plan | Parking and kitchen movements |
| chuo | [Chuo City](https://chuo-yoyaku.openreaf02.jp/index.php?op=info&sCode=000&seq=01&tDate=20260216&tTime=161332) | ja | Building | Tsukishima residents centre |
| yao | [City of Yao](https://www.city.yao.osaka.jp/shisei/yaoshinoshoukai/1009258/1026525.html) | ja | Building | Municipal building work dates |
| nanbu | [Nanbu Tokushukai Hospital](https://www.nantoku.org/userfiles/files/autoupload/2023/09/1694134178.pdf#page=1) | ja | Building | Backup power restriction |
| banff | [Banff Park Lodge](https://www.banffparklodge.com/maintenance-alerts/) | en | Building | Service call |
| chofu | [City of Chofu](https://www.city.chofu.lg.jp/documents/16683/s20260205_00.pdf#page=4) | ja | Public footbridge | Tobitakyu footbridge schedule |
| hara | [City of Sagamihara](https://sagamiharashi-shougai.com/wp/wp-content/uploads/2020/08/1f0ec964135414225a04041b320afbd8.pdf#page=1) | ja | Public footbridge | Harataima station east and west passages |
| tobi | [Tokyo Metropolitan Para Sports Training Center](https://tokyo-ptc.jp/news/%E3%80%902-24%EF%BD%9E3-16%E3%80%91%E9%A3%9B%E7%94%B0%E7%B5%A6%E3%82%B9%E3%82%BF%E3%82%B8%E3%82%A2%E3%83%A0%E5%89%8D%E6%AD%A9%E9%81%93%E6%A9%8B%E3%82%A8%E3%83%AC%E3%83%99%E3%83%BC%E3%82%BF%E3%83%BC/) | ja | Same bridge · excluded | Tobitakyu footbridge directions |

## What the sources establish

- **Hotel Hewitt Koshien.** The notice identifies work on lift 3 and explicitly directs guests to 1 and 2. A work period alone is not a passenger-specific restriction.
- **Hokkaido.** In a refurbishment specification, car 3 is assigned to kitchen deliveries when 6 is under work and to parking users from B2 and B3 during work on 7. Only the latter is passenger evidence. Both occurrences refer to the same car. It has no exclusive goods designation. The [municipal employees’ association](https://www.hokkaido-kyosai.jp/fukushi/) operates the building. This is planning material.
- **Chuo, Yao, Nanbu and Banff.** Two sets of scheduled works, an availability list with a temporary power restriction and a service call. Chuo mentions lift 2 during 1’s closure with floor restrictions. Both units have scheduled work in different periods. Nanbu describes cars 1, 3 and 4 as available with exceptions. Neither passage tells passengers to take a particular car. These four are controls for numbered instructions.
- **Public footbridges.** Chofu's February 2026 municipal bulletin lists work on lifts 1, 2 and 3. It prints no numbered detour in the notice text. Sagamihara's branded municipal PDF on a local disability information site describes east and west lifts, stairs and a taxi option. It is a reprint. Neither is counted as a rail operator recommendation.
- **Related bridge directions.** A search-index copy from the Tokyo Metropolitan Para Sports Training Center gives the detours for the same Chofu bridge. The original URL returned HTTP 404. The city bulletin independently confirms the works and dates, not the detour table. We retain this separate challenge, excluded from new publisher and volunteer counts. When 1 closes the direction is to 2, when 2 closes it is to 1, and when 3 closes there is a surface crossing. A list containing both numbers cannot establish that the assignments are right.

We screened normalized names, aliases, hosts, hashes and number-masked wording. Repeated systems including Nagoya, KVB, Bukit Panjang LRT and Northern Beaches were excluded. We did not find a qualifying new transit operator directly publishing numbered replacement directions. Do not combine other sectors to make that claim.

Local captures contain the selected passages in reading order with navigation and link markup removed, line wraps joined and headings retained. Only fingerprints, labels and source links are included here. The passages are historical and the labels remain provisional until independent review.
