# When a number is not a lift recommendation

[Unchanged reader](https://github.com/SaiManas2106/detour-loop/commit/1e066d9) · [Supplementary labels](../data/assistance-detours.json) · [Main comparison](priority-results.md)

December 29, 2026. A separate challenge selected after the [first Norwegian results](../data/assistance-priority-results.json). The reader is unchanged. Register all seven passages before running either version. None gives a direct instruction to use a numbered car, so a correct empty answer on all seven would still provide no precision estimate. These are historical examples. All labels are provisional.

| Source | Entries | Expected editorial distinction |
|---|---|---|
| [Furuset](https://www.vartoslo.no/bydel-alna-furuset-sporveien/mer-heistrobbel-pa-t-banen-har-du-behov-for-heis-ma-du-bli-med-toget-og-ta-toget-tilbake/574327) | furuset | Preserve the detour for those needing a lift. |
| [Lindeberg and Furuset](https://www.vartoslo.no/lindeberg-stasjon-ruter-sporveien/t-banen-kan-ta-banen-og-reise-tilbake-mot-sentrum/591448) | lindeberg, retur | Keep the particular traveller or access need and the return journey. |
| [Brynseng](https://www.vartoslo.no/brynseng-ruter-sporveien/henviste-t-banereisende-til-andre-linjer-ma-ta-banen-videre/773192) | helsfyr, brynseng | Differentiate lines 1 and 4 from 2 and 3. None is a lift ID. |
| [Transports Metropolitans de Barcelona](https://noticies.tmb.cat/sala-de-premsa/afectacions-accessos-ascensors-de-lestacio-de-metro-de-liceu-obres-de-millora) | liceu | Two lifts close sequentially, described by platform direction. The year and duration do not identify cars. |
| [Albany County Airport Authority](https://www.albanyairport.com/download_file/view/353/203#page=82) | albany | Lift 6 was out. The authority describes 8 carrying the passenger load. Reported use is not an explicit recommendation or confirmation of availability. |

Treat the five Norwegian excerpts attributed to Sporveien or Ruter by VårtOslo as one cluster from three articles, including two accounts of the same incident. Use the quoted words alone, remove news attribution and restore final punctuation. Do not count them as five independent operators or as a test against the original notices. All five have an instruction for a passenger group. They test recognition of a condition, not whether the reader understands the entire route.

The Barcelona notice comes from the operator. The airport record is a board procurement justification. The latter is evidence of a numbered alternative in actual use, outside the passenger-instruction score. Test whether either reader recommends a numbered car, warns about 6 and records 8 as available, separately. A failure to recommend 8 does not demonstrate understanding of a substitute. Retain the source wording, including extraction spacing. Neither publication belongs in the Norwegian assistance denominator.

Publisher screening includes early and recent rounds. It eliminated De Lijn and STAR Rennes as repeats. We excluded an indexed Toruń station report that could not be verified at the original domain. A registered passage contributes once to this separate check, even where an incident or a news article is shared.

## First readings

[Prior registration](https://github.com/SaiManas2106/detour-loop/commit/00cc5f6) · [Recorded outputs](../data/assistance-detours-results.json)

- The earlier and revised Norwegian checks both held zero of five instructions. Only the Lindeberg passage triggered an optional prompt. Four instructions based on needing a lift were missed. These are five passages about three stations, one Oslo network and one news publisher.
- Neither version proposed an ID or a numbered closure for the five Oslo passages or the Barcelona work notice. That is correct for the ID question. It does not show that they understood the route or which unnumbered lift was closed.
- The airport record produced no recommendation and no availability claim. Both readers missed the warning for lift 6. Neither labels reported passenger use of 8 as a separate role. The reader needs an editor to establish both facts.

Use `python -B tools/priority_check.py --detours` for the public check and add `--captures artifacts` on the study laptop to repeat inference. The airport record and the Oslo reports stay outside the direct passenger notice denominator.

## Follow-up before gathering more data

Lock these outputs and treat this entire set as development evidence. A subsequent change may improve the handling of a passenger who needs a lift and must change how they travel. Require both a passenger need and a route action. Preserve modal wording and explicit limitations. Do not infer a trip, change ID labels or promise accessibility. Test negation, freight, vague needs, non-travel announcements and inventory controls. Verify all earlier positives and every equipment decision.

After freezing, look for new real examples of accessibility directions, including at least one Norwegian publisher. Report any other languages or sectors separately. Check issuer, host, text and number-masked wording. If the route rule produces no independent gain, keep the Oslo replay separate and state that plainly. Keep the primary lift-outage requirement unchanged.
