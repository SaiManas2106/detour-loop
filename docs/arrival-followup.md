# New access directions and station notices

[Protocol](arrival-plan.md) · [Reader frozen before collection](https://github.com/SaiManas2106/detour-loop/commit/14c33fb) · [Labels](../data/assistance-arrival.json)

On December 29, 2026, we selected 16 passages. Ten are from publishers outside the earlier samples. Only one of these is a transit operator. That operator describes closures, an unnamed alternative and completed works. It does not name a numbered replacement. A city notice is a separate check. An indexed search result can persist after the original is removed. The other new passages test real visitor directions and potential false positives on floor, building, address and route numbers. These are deliberately selected examples. Their frequency says nothing about the frequency of these problems in service.

The reference answers were set with AI assistance before running either reader. There was no independent annotator. A direction from a specific entrance or approach, an eligibility requirement or an access prerequisite merits a conditional hold. Name each lift a passenger is directed to use, once per passage. Count warnings about unavailable equipment separately from later availability in an amended notice. A nearby unnamed lift has no ID. Count a location when the text places the lift itself. Assigning a lift to an approach is a separate task from finding its number.

| Source | Access | Selected evidence and reference decision |
|---|---|---|
| [Osaka Monorail](https://www.osaka-monorail.co.jp/info/detail/573) | direct | Historical Osaka Airport station works through the ground-to-gates guidance. Lifts 2 and 1 had different outage windows and both have return-to-service updates. Inspect both roles. Some passengers are directed to a nearby lift. No printed replacement ID. |
| [Toda City](https://www.city.toda.saitama.jp/uploaded/attachment/83198.pdf#page=1) | indexed | West exit of Toda-koen station. One closure sentence and nearby-lift instruction, excluding the map. A city publication. The PDF no longer opened on recheck. |
| [Hammond-Henry Hospital](https://www.hammondhenry.com/clinics/outreach-clinic) | direct | Outreach Clinic paragraph. Directions to 2 from the east and 1 from the north. Treat the second-floor exit instruction as riding lift 1. This judgment is tested separately in the report. |
| [Walker Art Center](https://www.walkerart.org/visit/accessibility/) | direct | McGuire Theater paragraph. Two entrances lead to 2. Keep the route context. |
| [Advocate Health](https://library.aah.org/aboutus/locations/immc) | direct | Library instructions. Lift 4 and a floor, no eligibility restriction. |
| [Princeton University](https://princetoncomputerarch.github.io/) | direct | Arrival at the Commons. Lift 4 and a room. No restriction. |
| [Englewood Health](https://englewoodortho.com/wp-content/uploads/2022/01/Cliffside_Park_directions.pdf#page=1) | transcribed | Parking paragraph in the driving column on page one. The instruction to take 4 applies to drivers. |
| [McKinlay Law Offices](https://www.mckinlaylawllc.com/contact/parking-and-directions/) | direct | Garage to office paragraph. Use 4, followed by a security check before further elevator access. |
| [Bike Hub Calgary](https://yycbikehub.ca/hours-location/) | direct | Overpass closure. The number in the walkway name gives a location. |
| [KWIC Walk-In Clinic](https://www.kwicwalkin.ca/) | direct | Elevator entrance by a landmark. The unit number belongs to an office. |
| [Otsu City, Construction Department, Road and River Management Division](https://www.city.otsu.lg.jp/machi/c/doro/69196.html) | indexed | Earlier city source, repeated here for comparison. Lift 5 is unavailable and 4 is the alternative. The original URL no longer opened. |
| [Uijeongbu Arts Center](https://www.uac.or.kr/upfiles/DOCUM/document_22.pdf#page=8) | transcribed | Same freight route as the previously captured university material, on a second domain. The floor and exit digits do not change the cargo role of 7. |
| [University of Wisconsin–Madison](https://waterlibrary.wisc.edu/about/accessibility/) | direct | Water Library entrance directions to 2. The university appeared under another host. |
| [Michigan Medicine](https://medschool.umich.edu/sites/default/files/2023-11/RadOnc_PatientHandbook_1.pdf#page=40) | direct | Handbook page 38, starting at signs to lift 1 and ending at radiation oncology. Use 1 then 3. Affiliated publisher seen earlier. |
| [Hyundai Department Store](https://e-hyundai.com/newCulture/CT/CT050100_M.do?branchCd=B00129000) | indexed | Ulsan culture center image description. Walking and driving approaches to 5 before opening. Same chain as prior samples. |
| [Equus Perth](https://equusperth.com.au/wp-content/uploads/General-Information-Sheet.pdf#page=1) | indexed | One contingency sentence. South-facing residents may use 4 and 5 if 3 is unavailable. No asserted outage. |

The last six rows are controls. The Uijeongbu diagram illustrates why screening by hostname alone is insufficient. We also excluded a rediscovered [hospital alert](../data/assistance-translation.json) and a syndicated version of a [New Taipei report](../data/assistance-windows.json). Keep older material out of new-publisher counts even when its formatting changes.

Raw text stays local. Selected passages retain their original languages. We joined wrapped elements, flattened the reading order of two diagrams or columns and kept the printed text apart from search-engine descriptions of images. The repository records URLs, passage fingerprints, labels and model output. Search-index evidence and transcripts carry extra uncertainty.
