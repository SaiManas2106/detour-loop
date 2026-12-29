# Second passenger access check

Scoring note added after registration. The first replay stopped at the prior operator because the evidence covers a space between the printed prefix and digits. Both versions already return the same compact identifier. We changed its label from CR 79 to CR79 and extended the offset check to accept the printed separator. The original source hash, prediction code, group and all other labels are unchanged.

[First batch](passenger-followup.md) · [Reader frozen at 7c0c2d6](https://github.com/SaiManas2106/detour-loop/commit/7c0c2d6) · [Labels and fingerprints](../data/assistance-contexts.json)

December 29, 2026. We selected 15 new passages and recorded the following decisions before running the frozen readers. Eight direct excerpts and seven indexed excerpts, with one AI-assisted interpretation and no independent adjudication. Source availability and page text can change. These are historical language examples. Use the hashes to check reproductions.

| Source | Passage and decision |
|---|---|
| [Ruhrbahn](https://www.ruhrbahn.de/essen/fahrplan/haltestellen/haltestelle/gracht) | Direct station status on 10 August 2026. Preserve both status records. Warn on 2. Working unit 1 serves a different platform and is not recommended. |
| [S-Bahn Hamburg](https://www.s-bahn-hamburg.de/) | Indexed Barmbek outage. U3 is a train line. Kept apart due to possible group overlap with an earlier DB source. |
| [Metro Bilbao](https://www.metrobilbao.eus/es/noticias/oficinas-de-atencin-a-clientes-horario-entre-el-23-de-diciembre-y-el-8-de-enero) | Indexed status banner for San Mamés, independent of the news page date. No number. |
| [Nottingham Express Transit](https://support.thetram.net/support/solutions/articles/15000060042-are-all-tram-platforms-accessible-with-low-level-boarding-) | Access paragraph through the final direction. The alternative is inside Nottingham Railway Station building. Retain the directional condition. |
| [MyDome Osaka](https://www.mydome.jp/assets/download/reservation.pdf#page=4) | Page 4, two lines joined for the basement loading instruction. Unit 4 for goods. |
| [WINC Aichi](https://www.winc-aichi.jp/common/pdf/tenimotsuazukari.pdf#page=2) | Page 2, baggage movement bullet. Restrict 9 and 10 to goods in this passage. |
| [Nikola Dental Clinic](https://www.nikoladc.com/access.html) | Basement direction. Only 1 for the ninth floor. The second lift stops lower. |
| [West Coast Museum](https://www.xhamuseum.cn/visit.html) | Underground arrival instruction through museum entry. Only 22, conditional on arrival path. |
| [Lee Dong Geol Eye Clinic](https://ldgeye.co.kr/pg/location.php) | Indexed corridor sentence, take 3. |
| [Pulmuone](https://www.pulmuone.co.kr/pulmuone/data/39th_Shareholder_meeting_announcement_20230315.pdf#page=3) | Indexed Rosedale building bullet, lift group 7, 8 and 9. |
| [Kaohsiung Medical University](https://bigdata.kmu.edu.tw/index.php/zh-tw/%E5%9C%B0%E7%90%86%E4%BD%8D%E7%BD%AE) | Indexed lab directions. E04 and E05 keep their leading zeroes. |
| [Taiwan Food and Drug Administration](https://www.fda.gov.tw/tc/includes/GetFile.ashx?id=f638440499689804704&type=4#page=3) | Page 3, lift instruction. Do not silently expand a printed range or use its last endpoint. |
| [The Stadiums Guide](https://www.thestadiumsguide.com/usa/florida/ftx-arena-home-of-the-miami-heat/) | Gate 3 location and seating instruction, lifts 1 and 2. |
| [Club Equity](https://club-equity.com/1401-joyce-on-pentagon-row/) | Indexed rooftop clubhouse directions, lifts 1 and 2. |
| [ÜSTRA](https://aufzuege.uestra.de/ApplianceStatus?mode=3&station=451) | Indexed Christuskirche modernization instruction. CR 79 is explicitly recommended in that excerpt. Prior operator and host. The dynamic page did not reproduce that instruction on direct inspection. |

Report the whole batch and the 13 passages left after excluding `prior` and `related`. The latter is a test of transfer across different types of text. It has 12 passenger IDs, three freight IDs, one affected unit, three conditional passages and one named place. No independent worker instruction in this batch. The project ledger screens operator identities, hosts and duplicate text. Different publishers may share owners, suppliers or wording.

Only Ruhrbahn passes the direct new-operator outage screen. It is a negative control. Neither the Spanish status nor the Hamburg alternative names a replacement lift. The prior operator example is the only explicit outage replacement here. Keep this distinction even if including that example improves the score. Check individual losses against the first reader. Report mistakes without modifying the reader against this batch.
