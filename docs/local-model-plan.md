# A local second reading of unfamiliar passenger directions

The starting point is [the December 28 reader](https://github.com/SaiManas2106/detour-loop/commit/fd61cc6659419f1a24f3b2f2a2b745057e6a7dd6). The question is whether an editor could find more genuine directions to numbered or lettered lifts without losing a correct ID. This is separate from selecting synthetic draft lines in [the search test](unfamiliar-drafts.md).

## Before seeing predictions

Use official, original English passenger directions from operators absent from previous experiments. Include alternative routes, wayfinding and outage controls. Identify the source type and operator separately. Exclude directories, translations, generated text, duplicates and material already tested. Do not select or drop a passage on the basis of any model output. Score named elevator IDs that passengers are explicitly instructed to use. Exclude equipment mentioned only as broken, unavailable, a landmark or an inventory item. Exit, platform and level numbers are never answers. Keep leading zeros. Preserve distinct IDs and score sets per passage.

Freeze the code and prompts before reading the new texts. A source collector prepares references. A separate AI reading sees the original passages without the first labels or predictions. Resolve any label differences before inference, mark ambiguous passages and retain them. Record input hashes, source URLs and predictions without republishing the text. No people, labels, URLs, source details or prior results are supplied to the model as metadata. An independent AI reading is not human validation.

## Comparisons

1. Original reader with the unmodified English grammar and no assumed equipment family.
2. On-device Llama 3.2 3B with a fixed prompt, temperature zero, a fixed seed and JSON answers. Report the raw extraction. Count invented IDs as extras. Malformed or incomplete responses yield no IDs and count as failures.
3. A conservative combined check. Keep all existing reader IDs. Consider only additional model IDs grounded in explicit lift mentions with a positive passenger direction and no detected restriction. This guarantees retention of the previous reader's links by design. It does not guarantee their correctness. Show which links actually changed.

Report precision, recall, exact sets, lost and gained correct IDs, false alarms on negative controls, failures and descriptive Wilson intervals. Unmeasured denominators remain blank. A positive point result requires **at least 95% precision**, recall no lower than the original reader on identical passages and zero losses of correct original links. Do not infer general reliability from a small sample or repeated wording. Keep any later tuning separate from this first reading. No product changes based on a handful of examples without regression checks.

## Scope

All inference uses an existing local model on a loopback-only Ollama server, with cloud functions disabled. No download, cloud inference, new subscription, user text, real-time travel advice or automatic release of a held bulletin. The test can only address previously untested examples in this project. A model's pretraining history cannot be checked for prior exposure to public agency pages.
