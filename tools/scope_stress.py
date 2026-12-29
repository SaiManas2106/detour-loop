"""Contrast small wording changes after the field test. All cases here are fictional."""
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import assistance_review as reader


def cases():
    for label, key in (("08", "08"), ("B14", "B14"), ("７６", "76")):
        for verb in ("Take lift", "Use elevator"):
            step = f"{verb} {label} to level 3"
            for rule in ("key card required", "badge access required", "swipe access needed"):
                yield "credential", f"{step} ({rule}).", key, True
            for note in ("no key card required", "badge optional"):
                yield "waiver", f"{step} ({note}).", key, False
            yield "different sentence", f"{step}. Parking (badge required).", key, False
            yield "separate restriction", f"{step}. A key card is required to ride this lift.", key, True
            for sign in ("“access to R6-K3”", "access to R6-K3"):
                name = "quoted sign" if sign.startswith("“") else "plain sign"
                yield name, f"Follow the sign {sign} where you can {step.lower()}.", key, False


def run():
    weights = reader.load()
    observed = defaultdict(list)
    for name, text, key, required in cases():
        for version, fn in (("frozen", reader.predict_instructions), ("guarded", reader.predict)):
            result = fn(text, weights)
            flags = bool(result["condition_spans"] and reader.compare(result, [key])["hold"])
            ids = result["model"]
            observed[name, version].append((ids == [key], flags == required, key in ids))
    print("case | reader | n | exact IDs | correct conditional decision | expected ID kept")
    for (name, version), rows in observed.items():
        print(name, version, len(rows), *(sum(column) for column in zip(*rows)), sep=" | ")


if __name__ == "__main__":
    run()
