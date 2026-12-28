# Testing elevator references in another agency's language

**Question.** Can a reader of Boston elevator notices identify specific lifts named in New York alternative directions? This study tests reference extraction. It cannot establish that two elevators were down together, that a connection worked or that a traveler followed the directions.

## Source and conditions

Data obtained from the New York Metropolitan Transportation Authority (MTA) and stored locally. This is a historical copy, possibly stale, with no assurance of accuracy, completeness or timeliness. Independent analysis without agency authorization as an official product, endorsement or travel guidance. The [data-feed agreement](https://www.mta.info/developers/terms-and-conditions) and [licensing information](https://www.mta.info/doing-business-with-us/licensing-program) govern source material. No MTA artwork, map or route symbol artwork is included.

The [developer guide](https://www.mta.info/developers/display-elevators-NYCT) distinguishes **equipment inventory** from a separate current-outages feed. Here we used the [developer portal](https://api.mta.info/) equipment feed, specifically `nyct%2Fnyct_ene_equipments.json`, with server response time 28 December 2026 at 13:42:15 UTC. This is the retrieval time, not an outage date or feed production timestamp. The sample uses only complete, unmodified `station`, `equipmentno` and `alternativeroute` values. They appear in the JSON as `station`, `lift` and `text`. Separately authored fields are `id`, `expected` and `reason`.

Keep the historical source fields intact, with this attribution and context. Serve copies from your own storage. Do not send browser clients to the MTA feed, insert the source fields as HTML, modify original directions or mix the inventory with real-time outage decisions. One raw field contains an HTML link as text. No raw fields need to appear in the public interface to explain the measured results.

## Sampling before any scores

An independent AI-assisted reviewer read each selected alternative and wrote the expected target IDs and rationale without inspecting the project's readers, test fixtures or predictions. The reviewer saw both splits to write labels. The developer received examples of the equipment syntax, including the convention for suffix-bearing IDs, before testing. This is transfer to unseen source records with known format conventions. The labels were not adjudicated by an agency or human panel.

| Group | Records | Source station complexes | Records naming another lift | No explicit identifier | Unique directed links |
|---|---:|---:|---:|---:|---:|
| [Development](../data/external-dev.json) | 18 | 12 | 10 | 8 | 18 |
| [Test](../data/external-test.json) | 51 | 36 | 27 | 24 | 33 |

The source contains 707 equipment records. Of 430 elevators, 428 have alternative text.

1. A broad [screen](../tools/external_sample.py) selected all 37 text fields with plausible equipment numbers, including a spaced or hyphenated prefix, an X suffix, or a number following an elevator term. This is an enriched benchmark. It does not estimate how frequently the archive has relevant instructions or how many references the screen missed.
2. Candidate records from complexes 601, 9, 318 and 606 went to development to expose several identifier formats. Every other candidate complex went to the test set. This split is deliberate.
3. For comparison, order remaining equipment IDs by the SHA-256 of `DL-MTA-20261228|` followed by the equipment ID. Take the first 32 records with different source station names and complexes from the candidates and previous controls. The first eight went to development. The other 24 went to test.
4. Neither the source station name nor source complex, equipment ID, full alternative string or any labeled target ID crosses the split. Similar language and references to other places can recur.

## Labeling rule

Count one directed link per source elevator and specifically identified target used in an alternative, including intermediate steps and routes via another station. Count a repeated target once. Retain all distinct named options, even when the editor cannot know which direction the reader needs. Parenthetical equipment numbers identifying access points on a described detour count. Generic elevators, bus routes, line numbers, street numbers, time ranges, document numbers and unnamed lifts do not.

For example, the development sample includes a route with several lifts and a separately worded exit. Another example names an elevator by its position but gives no equipment ID. That is a negative for ID extraction even though the directions involve a lift. Labels normalize equipment IDs to the canonical inventory form. Source strings retain their original punctuation, line breaks and spelling.

There were no unambiguous warnings against a named target among the selected positive rows. This collection tests identification in unfamiliar wording and resistance to unrelated numbers. It cannot establish reliable negation handling or an advantage over a simple pattern specialized for New York IDs. Report a simple format-aware baseline, exact records, matched, extra and missed target IDs, and each disagreement separately.

## Reproduction

The original export changes in place. The selected rows are included so scoring can use the same inputs offline. With a matching local export, run the following command at the project root.

```sh
python -B tools/external_sample.py /local/nyct_ene_equipments.json
```

The script verifies the original bytes, repeats selection and checks each projection. It uses no network, credentials or external packages. A later export with a different digest requires a new review. The optional `--out` argument creates files in a separate directory and refuses to replace existing ones.

| File | SHA-256 |
|---|---|
| Original JSON | `51f550146236b0b98682f3de024001701dabfc3cfe67f615fb3761616c90259e` |
| Development, UTF-8 and LF | `55be014abd9cf608cd8d2b8caf8e85be4746cd68e49ef83c0d167e7e5f87a7d3` |
| Test, UTF-8 and LF | `3e5cc5a9946ca567d6abd506710344f7fe86c85b5883b9709f197483997e234d` |
