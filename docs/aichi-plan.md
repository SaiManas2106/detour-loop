# Can the reader distinguish four equipment counts from lift IDs?

## Locked before either reading

Use the original Japanese [Aichi Loop Railway inspection schedule](https://www.aikanrailway.co.jp/pdf/station/elevator.pdf) retrieved on 31 December 2026. The URL rotates. At capture the single visible page concerned January. Search results still showed older months. Check the document digest in the [reference](../data/relations/aichi-labels.json) before comparing a later download.

The notice says lifts stop during inspection. The rows at Shin-Uwagoromo, Mikawa-Toyota, Aikan-Umetsubo and Yamaguchi show counts of two, one, two and two. No printed replacement or closed lift ID, no alternate location. The reference is AI-assisted, checked against the rendered page, awaiting independent human confirmation.

Count **one whole notice, one operator, one family**. Keep the four stations together. A prediction from any count, date or time is an extra ID. Count a location or broad review highlight separately. This example can reveal a false alarm. By itself it cannot show how often a genuine replacement is recovered.

## Selection and text

The search targeted station lift outages, alternate equipment and inspection notices in several languages. [Saitama Railway](https://www.s-rail.co.jp/news/2024/ev-kamo-hato.php) also published a [second announcement](https://www.s-rail.co.jp/news/2024/ev-kyushi202411-minamihatogaya.php). Both embedded signs led to the railway home page during capture. Exclude both because a heading alone cannot establish what the passenger instructions said. The [West Dublin/Pleasanton plan](https://www.bart.gov/stations/wdub/accessible) comes from an already familiar operator. Its headings number the affected garage lifts and its alternatives do not specify a replacement ID. No inference from opposite sides, station diagrams or nearby numbers.

Check the Aichi issuer, aliases, host, text, normalized text and masked template against project history. Check for containment in either direction against 2,898 earlier passages, including Charlotte and Rouen. Freeze the [current reader](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2) and the existing paired baseline. Use the same [transfer criteria](operator-holdout.md) and report all eligible cases, first per operator and family, and leave-one-operator-out comparisons. Do not select thresholds after reading.

The primary input is every visible line including the title, table and attribution. On this black-on-white document only, use pdfplumber 0.11.9 with black fill (single channel, zero) and default spatial extraction. Check the text against the Poppler rendering. Use two predeclared diagnostic inputs from the identical PDF, all glyphs with default pdfplumber and the native content order from pypdf 6.21.4. The document contains invisible white punctuation and repeated time suffixes. The two diagnostics never increase the sample size. Keep the raw PDF and all three texts out of Git.
