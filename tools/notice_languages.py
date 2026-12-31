"""Verify language-specific readings without mixing these repetitions into operator transfer."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import directory_screen as source, numbered_validation as nv

OUTPUT = source.INDEX.with_name("notice-language-readings.json")
LOCK = "640eb53fc2e20d2190b08ffb1db6c60c8c6753fe4f32f8126862feaada2ce830"


def pinned(path, expected):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != expected:
        raise ValueError("Check original language record " + path.name)
    return json.loads(data)


def labels():
    return pinned(source.LABELS, LOCK)


def saved():
    return pinned(OUTPUT, "dfc720d6199f99544b2f572817e6ee952d84155d3a39f2784f01cdfd7eba2173")


def inputs(folder):
    """Check all event identities, field digests and absent titles before reading."""
    cases = []
    data = source.fields(folder, source.saved())
    for (pos, ident, h, b), event in zip(data, labels(), strict=True):
        if (pos, ident) != (event["position"], event["alert"]):
            raise ValueError("Wrong event")
        for lang, v in zip(sorted(h.keys() | b.keys()), event["views"], strict=True):
            text = "\n".join(s for s in (h.get(lang), b.get(lang)) if s)
            digits = set(re.findall(r"\d+", text))
            if (v["lang"] != lang or v["sha256"] != source.digest(text)
                    or v["heading"] != (source.digest(h[lang]) if lang in h else None)
                    or v["body"] != (source.digest(b[lang]) if lang in b else None)
                    or not digits.issuperset(event["expected"])
                    or sorted(digits.intersection(event["affected"])) != v["printed"]):
                raise ValueError("Changed visible wording or language")
            cases.append((v["sha256"], text))
    return cases


def replay(folder):
    if nv.reader_digest() != nv.READER:
        raise ValueError("Reader or weights changed")
    cases = inputs(folder)
    weights = nv.field.p.reader.load()
    packet = []
    for digest, text in cases:
        row = dict(sha256=digest)
        for version, fn in nv.panel.operators.VERSIONS.items():
            output = nv.field.w.extract(text, fn(text, weights))
            row[version] = [output["passenger"], output["affected"]]
        packet.append(row)
    return packet


def groups(packet):
    groups = {"all": [], "en": [], "other": []}
    pairs = [(event, view) for event in labels() for view in event["views"]]
    for (event, v), item in zip(pairs, packet, strict=True):
        if item.keys() != {"sha256", "before", "current"} or v["sha256"] != item["sha256"]:
            raise ValueError("Missing or mismatched view")
        row = [[event["expected"], v["printed"]], item["before"], item["current"]]
        if any(len(x) != 2 or any(type(ids) is not list or sorted(set(ids)) != ids or
                                 any(not isinstance(n, str) or not n for n in ids)
                                 for ids in x) for x in row):
            raise ValueError("Check role IDs")
        groups["all"].append(row)
        if v["lang"] != "en":
            groups["other"].append(row)
        groups.setdefault(v["lang"], []).append(row)
    return {name: nv.field.study.statistics(rows) for name, rows in groups.items()}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    packet = saved()
    if args.captures and replay(args.captures) != packet:
        raise ValueError("Recheck paired outputs")
    for name, summary in groups(packet).items():
        for role, stats in summary.items():
            print(name, role, nv.line(stats, "before"), "->", nv.line(stats, "current"),
                  "lost", stats["lost"], "gained", stats["gained"])


if __name__ == "__main__":
    main()
