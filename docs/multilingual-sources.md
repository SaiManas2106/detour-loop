# Multilingual field sources

[Evaluation plan](multilingual-plan.md) · [Frozen reader](https://github.com/SaiManas2106/detour-loop/commit/3af997c) · [Provisional labels](../data/assistance-multilingual.json)

December 29, 2026. Targeted sample of 19 passages. We looked for outage bulletins and instructions, including multiple lift numbers and restrictions. Direct means we opened the publisher's page or document. Indexed means the passage is from a search excerpt or caption. A page may change. We retained the relevant section, removing navigation and some formatting. The raw captures stay local.

The project assigned these references with AI assistance before scoring. They still need independent review. An access condition limits the audience, time, route or service in the advice. A works date on its own is insufficient. We scored printed passenger IDs, including lettered banks in one separate example. The comparison group excludes known or potentially shared networks and sites from the new publisher score. Infrastructure can overlap even when operators differ.

| Passage | Publisher | Language | Source | Group | Label rationale |
|---|---|---|---|---|---|
| capao | [Motiva Trilhos](https://trilhos.motiva.com.br/linha-5-lilas/noticias/2026/dezembro/-motiva-revitaliza-elevador-da-estacao-capao-redondo--da-linha-5/) | pt | direct | Operator outage | Works on platform two. Another lift is on a different platform. Neither an equipment number nor an audience restriction. The offer of general help is optional. |
| hamburg | [metronom Eisenbahngesellschaft](https://www.der-metronom.de/aktuell/re3-rb31-re4-rb41-hamburg-hauptbahnhof-aufzug-gleis-7-8-ab-18-01-2027-ausser-betrieb/) | de | direct | Operator outage | Station works affect tracks 7/8. Specific mobility advice and contact step. New issuer on a familiar rail infrastructure network, so also show Brazil alone. |
| hertta | [Kaupunkiliikenne Oy](https://kaupunkiliikenne.fi/metroasemat/herttoniemen-metroaseman-kunnostustyot-etenevat/) | fi | direct | Comparison | Previous Helsinki network. Entrance C closes for lift work. A/B are entrances, not lift labels. Accessible approach matters. |
| poststrasse | [KVB](https://www.stadtwerkekoeln.de/fileadmin/_media/presse/PIs_2019/KVB_2019/KVB_2019_05_06_PM_-_Ertuechtigung_der_Aufzuege_Haltestelle_Poststrasse_-_13.05.-21.07.2019-Kopieren.pdf#page=1) | de | direct | Comparison | Earlier KVB. Dated, directional fallbacks. Neumarkt is itself unavailable in the second phase. |
| hande | [Haninge kommun](https://www.haninge.se/aktuellt/2025/juni/avstangd-hiss-vid-handenterminalen/) | sv | indexed | station-guide | Municipal guidance to another lift by location. Street number 15 is not a lift. Search excerpt with tracking removed from the link. |
| seeland | [Aare Seeland mobil](https://www.asmobil.ch/de/assets/uploads/files/oeffentlicher-verkehr/services/reisende-mit-handicap/230904-haltepunktmitautonomemzustieg-asmobil.pdf#page=1) | de | direct | contingency | Advance notice required for certain replacement trains. No equipment number. |
| utrecht | [Utrecht University](https://www.uu.nl/minnaertgebouw) | nl | direct | venue | Two lift locations and dimensions in an inventory. |
| radboud | [Radboudumc](https://www.radboudumc.nl/patientenzorg/behandelingen/intra-uteriene-inseminatie-iui) | nl | direct | venue | One floor down. No numbered lift. |
| aix | [Centre Hospitalier Intercommunal Aix-Pertuis](https://www.ch-aix.fr/wp-content/uploads/2014/11/CHIAP-Acces-Dermatologie-2022..pdf#page=1) | fr | direct | venue | Three route options. Printed banks A, B and C have different instructions. Report letters separately from numbered lifts. |
| barcelona | [DestinationBCN](https://www.destinationbcn.com/wp-content/uploads/2024/11/Apt-marimon-airbnb-sp.pdf#page=1) | es | direct | venue | Button five selects a floor. A further stair climb is necessary. |
| marseille | [Musées de Marseille](https://musees.marseille.fr/personnes-en-situation-de-handicap?museum=frac) | fr | direct | venue | Access announcement about a lift under repair. Adjacent transit line numbers are unrelated. No replacement instruction. |
| sejong | [Sejong Women’s Plaza](https://sj-equity.or.kr/institution_map) | ko | direct | venue | Ground floor instructions. Entrance three is separate from the pair of lifts. |
| parkview | [Bundang Well Orthopedics](https://wellclinic.net/sub/sub01_02.php) | ko | direct | venue | Office lift pair selected instead of the fitness bank. No passenger restriction. |
| gachon | [Gachon University](https://www.gachon.ac.kr/bbs/buying/357/97357/download.do#page=1) | ko | indexed | venue | Only the quoted instruction from the indexed diagram caption, no inferred map labels. Choosing a lift does not restrict who, when or where. Original image unconfirmed. |
| modu | [Modu Art Theater](https://www.moduarttheater.or.kr/community/ko/faq) | ko | indexed | station-guide | Line 5 approach only. A venue publisher, not the metro operator. Preserve the boarding sequence and exit separately. |
| gangnam | [New N Dental](https://www.newndental.com/renewal-b/about/directions/subway) | ko | indexed | venue | Final approach common to both stations. Lift number and floor happen to coincide. |
| tower | [KMALT](https://kmalt.org/notic/2026-annual-conference-directions/) | ko | indexed | Comparison | Possible site overlap with Lotte. B6 origin, transfer and registration instruction. F7 and F8 are lifts. D10 is a zone. |
| printing | [Lala Printing](https://lalaprinting.co.kr/) | ko | indexed | venue | One lift to the second floor. No passenger restriction. |
| anam | [Korea University Anam Hospital](https://anam.kumc.or.kr/html/hospital-life.html) | ko | direct | venue | Landmark outside a lift group. No boarding instruction. |
