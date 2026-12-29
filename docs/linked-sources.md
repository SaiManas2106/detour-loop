# Second multilingual field check

[Prospective plan](multilingual-results.md#next-prospective-check) · [Final reader freeze](https://github.com/SaiManas2106/detour-loop/commit/340f86a) · [Reference file](../data/assistance-linked.json)

December 29, 2026. Targeted sample. Searches started after the first implementation. Two regressions from existing synthetic tests were fixed before opening the new results. These provisional labels were assigned with AI assistance before running either reader. Direct passages come from a publisher page or document. Indexed passages come from search excerpts. We removed page furniture, flattened some wrapped lines and kept the relevant instructions. No generated map descriptions were used.

An access condition limits the audience, route, time or service. A repair date alone is insufficient. Letter or number references to entrances, floors, routes or bank aliases are not separate units. An item marked comparison is outside the new-publisher result. No material here represents live directions.

| Item | Publisher | Language | Access | Group | Label rationale |
|---|---|---|---|---|---|
| kransand | [ESWE Verkehr](https://www.eswe-verkehr.de/unternehmen/presse/kransand-aufzug-am-rheinufer-wieder-in-betrieb.html?cHash=a757f355917aa6d12ad96a08df966327&tx_web2pdf_pi1%5Baction%5D=generatePdfLink&tx_web2pdf_pi1%5Bargument%5D=printPage&tx_web2pdf_pi1%5Bcontroller%5D=Pdf#page=1) | de | direct | restoration | Restoration near a bus stop. Do not treat the historical closure as a new failure. |
| glasgow | [Strathclyde Partnership for Transport](https://www.spt.co.uk/media/rvafbij2/spt_assisting-our-passengers.pdf#page=4) | en | direct | contingency | Assistance and alternative travel when the platform is inaccessible. |
| bremen | [EVB Elbe-Weser](https://www.evb-elbe-weser.de/service/barrierefreiheit/) | de | direct | Comparison | Rail pre-registration advice and a bus exception. Exclude possible overlap with metronom. |
| siegen | [VWS Siegen](https://www.vws-siegen.de/service/haeufig-gestellte-fragen-faq/) | de | direct | station-guide | Booking conditions for wheelchair users. |
| aircoach | [Aircoach](https://www.aircoach.ie/terms-and-conditions) | en | direct | station-guide | Advance notice for stowing a mobility device. |
| phillip | [Port Phillip Ferries](https://www.portphillipferries.com.au/accessibility/) | en | direct | station-guide | Help on board. No equipment number. |
| funnel | [Red Funnel Ferries](https://www.redfunnel.co.uk/passenger-assistance) | en | direct | station-guide | Parking near a lift and a separate boarding option for passengers unable to use stairs. |
| ireland | [Transport for Ireland](https://www.transportforireland.ie/accessibility/train-accessibility/) | en | direct | Comparison | Alert types on a previously covered network. |
| kokusai | [Tokyo International Forum](https://www.t-i-forum.co.jp/organizer/news/detail.html?id=20240229_0920) | ja | direct | restoration | Completed work. Levels and a block name are not equipment IDs. |
| yagoto | [Nagoya City Disability Welfare Federation](https://meishinren.or.jp/modules/news/index.php?action=PageView&page_id=1094) | ja | direct | Comparison | Secondary notice on a familiar network. Distinct accessible approach. |
| gimpo | [HCJOYN Studio](https://hcjoyn.com/map/) | ko | indexed | venue | Explicit range, no expansion or endpoints. Conditional connector advice. |
| sillim | [Gangnam Samsung Orthopedics](https://orthoclinic.kr/sillim-station/) | ko | indexed | venue | Post-parking instructions for a numbered pair. |
| gongdeok | [Shining Mind Counseling Center](https://www.shiningmind.co.kr/) | ko | indexed | venue | Basement approach and three units. Ignore subway lines and floors. |
| ain | [Ain Hospital](https://www.ainwh.co.kr/conts/104009001001000.do) | ko | direct | venue | Stated bank of five next to a mention of three lifts. Preserve the printed set for review and flag the conflicting count to adjudicators. Also includes a conditional transfer. |
| pico | [Picosoft](https://www.picosoft.kr/data/%5B%ED%94%BC%EC%BD%94%EC%86%8C%ED%94%84%ED%8A%B8%5D%20%ED%9A%8C%EC%82%AC%EC%86%8C%EA%B0%9C%EC%84%9C.pdf#page=35) | ko | direct | venue | Bank label EV2 and two explicit units, scored by the units. |
| ppeum | [Ppeum Clinic](https://www.ppeum32.com/new/intro/intro04.php) | ko | direct | Comparison | Two approaches in a previously studied complex. |
| gtower | [Incheon Free Economic Zone](https://www.ifez.go.kr/main/pst/view.do?pst_id=noti01&pst_sn=197644&search=) | ko | indexed | venue | Actual closure. The issuer designates an emergency and freight car as the substitute during restricted service. Score the literal designation, review passenger authorization separately. This is a municipal venue. |
| sannomiya | [Kobe New Transit](https://www.knt-liner.co.jp/xn05/wp-content/uploads/2026/09/be7929fcdb55f1158e56c6c7f59f76b6-1.pdf#page=1) | ja | direct | Operator outage | Port Liner notice. Use printed text through the deck heading, excluding map descriptions. Dates only. Separate from the prior municipal subway issuer. |
