# Which numbers belong in the detour?

The [ten-feed selection](https://github.com/SaiManas2106/detour-loop/commit/bf86896) was fixed before collection. [Counts and digests](../data/relations/shift-feeds.json) cover every selected download on December 30, 2026. Of 2,692 entities, 647 were service alerts. Counting exact title and description variants within each feed, then adding across feeds, gives 435 distinct texts. A translation can add a variant, and another feed can repeat it. None of those totals is a count of independent outages.

The [screen](../tools/shift_feeds.py) checks for lift words and accessibility effects. Its recall is unknown. Texas supplied a JSON array, two feeds mixed service alerts with other data, and NY Waterway had no alerts. All ten downloads were readable. Nine candidates came from two Rouen feeds.

- [Resource 82677](https://transport.data.gouv.fr/resources/82677?locale=fr) describes how it processes TC-Infos alerts. Its four candidates have the same incident numbers as those in [resource 83902](https://transport.data.gouv.fr/resources/83902?locale=fr). Count each once. An art announcement mentioning a lift is outside scope.
- As a cross-check, [83438](https://transport.data.gouv.fr/resources/83438?locale=en) gave an empty message with an earlier timestamp. This extra lookup contributes no records.
- The [publisher](https://www.myastuce.fr/fr/legal-information) is Métropole Rouen Normandie. Opened each linked My Astuce disruption page and compared the visible title and all paragraphs, including the time list, with the original wording in 83902. Those four rendered passenger notices are the inputs. No assumptions about whether the incidents were still active at retrieval.

## Labels before inference

Use the full French heading, a newline, then the visible body with whitespace collapsed. Remove HTML formatting and decode entities. The alert numbers in the URLs do not enter the model. The [four AI-assisted labels](../data/relations/rouen-labels.json) fix the passage digests. No independent adjudication is claimed.

| Notice | Passenger ID | Separate closure test |
|---|---|---|
| [Joffre-Mutualité](https://www.myastuce.fr/fr/transport-public-info?context=DisruptionDetail&disruptionId=11279) | None | 1CMR5 |
| [Beauvoisine](https://www.myastuce.fr/fr/transport-public-info?context=DisruptionDetail&disruptionId=11303) | None | EK653 |
| [Théâtre des Arts](https://www.myastuce.fr/fr/transport-public-info?context=DisruptionDetail&disruptionId=11162) | None | 1CMR4 |
| [Palais de Justice and Beauvoisine](https://www.myastuce.fr/fr/transport-public-info?context=DisruptionDetail&disruptionId=23793) | None | None |

For the first three, the code in parentheses accompanies an unavailable lift. Score recovering the printed closure code separately. Its physical asset identity is unverified. None is proposed to passengers. Group those three headlines as one template, retaining the first in feed order. The [assistance schedule](https://www.myastuce.fr/fr/actualites/information_sur_les_%20ascenseurs) describes a separate provision and includes dates and hours. Group the four under one operator, irrespective of how many feeds carry the notices. The overlapping station and recurring wording limit independence.

Screen aliases, operator domains and text against the previous study and both Charlotte alerts before scoring. Preserve first outputs from both releases, including any unexpected predictions. Keep the original 205-passage panel unchanged. Report the augmented sample, its first member per operator/template and all operator omissions using the [existing decision rule](operator-holdout.md). No test on this group alone can establish recall on positive replacements.

Run `python -B tools/shift_feeds.py` for the feed totals. With the saved local downloads and GTFS Realtime bindings, add `--captures artifacts` to check the catalog, digests and candidate selection. Public files contain no original message bodies or contact fields.
