# Which numbers belong to a platform?

## Scope fixed before scoring

Use the original 15 November 2026 event at [Naoetsu, Echigo Tokimeki Railway](https://www.echigo-tokimeki.co.jp/information/detail?id=2685). During the stated window a study room closes and lift users need staff guidance. The pairs 1–2 and 3–4 name platforms. Neither the closing room nor the connecting lifts supply an affected or replacement lift ID. There is no unnumbered replacement either. Count one temporary access restriction under the [operator protocol](operator-holdout.md), one issuer and one family. This tests a possible false alarm. It cannot establish recall.

Use the two complete adjacent bullets about the room and lift access. Keep the line breaks and full-width indent, removing HTML break tags. Record the two ranges describing staff guidance and contacting staff in the [locked labels](../data/relations/platform-labels.json). Report separately whether a condition span includes either phrase in full. An overlap with unrelated words, including the time, is insufficient. A covered phrase alone does not establish correct interpretation.

## Two excluded controls

* [Takaoka-Yabunami](https://ainokaze.co.jp/23161) reports repair completion on 17 April. Its two superseded sentences ask passengers to wait and promise another update. Remove deleted text for the primary reading of this control. Also flatten the page with both sentences retained, as a diagnostic only.
* [Etchū-Daimon](https://ainokaze.co.jp/21213) concerns lift installation. The closed entrance and the six unavailable spaces are for parking. Section numbers, quantities and dates are not lift IDs.

Use the title and full article text from each Ainokaze Toyama Railway page, excluding navigation, metadata, images and linked files. Decode entities, turn breaks into newlines and trim blank lines and outer spaces on each line. Neither page names an alternate or closed lift. Keep both out of the transfer count, even if predictions are correct.

## Checks

Preserve the [frozen reader](https://github.com/SaiManas2106/detour-loop/commit/c55d8b2) and paired baseline. Verify source bytes, aliases, host, text, normalized text, containment and masked templates. The 2,978 earlier local texts include all three Aichi PDF extractions. Verify that controls cannot enter the primary score. Report any ID errors and broad prompts. Keep the first outputs. Labels are AI-assisted and have no independent sign-off. Source captures stay local. No reader, threshold or prompt adjustment.

A separate desk experiment will interrupt each first lookup in the existing five-station recording. Test a connector error and an empty result separately. Then restore the recorded answer on the same on-disk desk after a restart. Check source decisions, holds, rechecks, candidates, cache behavior and attempts to reuse a decision from before recovery. Also run the entire watchlist with each fault sustained from an empty cache. This is a local simulation, separate from the lift-ID sample and from measured human performance.
