"""Check the frozen passenger-ID target on direct new operators only."""
import argparse
import ast
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import reader_coverage as coverage

panel = coverage.panel
field, scope = panel.field, panel.scope
READER = "c4626c496dad632fd1377e3cef6fca884a29d4c85ce87705a722104fb65d228a"


def reader_digest(root=ROOT):
    """Trace the local reader imports and their JSON assets, independent of Git or the OS."""
    sources = set()
    todo = ["assistance_review"]
    while todo:
        path = root / (todo.pop() + ".py")
        if path in sources or not path.is_file():
            continue
        sources.add(path)
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.Import):
                todo.extend(n.name for n in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                todo.append(node.module)
    assets = {root / "data" / name for path in sources
              for name in re.findall(r"[\w-]+\.json", path.read_text(encoding="utf-8"))}
    digest = sha256()
    for path in sorted(sources | assets, key=lambda p: p.relative_to(root).as_posix()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(sha256(path.read_bytes().replace(b"\r\n", b"\n")).digest())
    return digest.hexdigest()


@dataclass
class Entry:
    digest: str
    operator: str
    template: str
    group: str
    roles: list


def cohort(batch, row, label):
    # A row classified as new during development is a retest for this freeze.
    if batch in ("operators", "cabins", "street", "scope", "valencia") and field.group(row) == "new operators":
        return "primary"
    if label == "retest / new operators":
        return "retest / previously new"
    return label


def entries():
    results, catalog, refs = panel.outputs(), panel.catalog(), coverage.references()
    if not results.keys() == catalog.keys() == refs.keys():
        raise ValueError("Check full paired panel")
    items = {}
    for packet in panel.PACKETS:
        for row in json.loads(packet.LABELS.read_bytes()):
            key = row.get("sha256") or row["digest"]
            label, outputs = results[key]
            if key in items or outputs.keys() != panel.operators.VERSIONS.keys():
                raise ValueError("Duplicate passage or missing release")
            owner = "MBTA" if packet is panel.lamp else row.get("operator") or row["agency"]
            pair = [[refs[key], row.get("affected")]]
            for version in ("before", "current"):
                reading = outputs[version]
                pair.append([reading["passenger"], reading.get("affected")])
            for roles in pair:
                for k, ids in enumerate(roles):
                    if ids is None and k == 1 and packet is panel.lamp:
                        continue
                    if (not isinstance(ids, list) or not all(isinstance(s, str) and s for s in ids)
                            or len(ids) != len(set(ids))):
                        raise ValueError("Missing or repeated role IDs")
            items[key] = Entry(key, field.gate.key(owner), row["pattern"],
                               cohort(catalog[key]["batch"], row, label), pair)
    return list(items.values())


def totals(rows):
    if len({r.digest for r in rows}) != len(rows):
        raise ValueError("Duplicated source")
    return field.study.statistics([r.roles for r in rows])


def checks(items):
    primary = [r for r in items if r.group == "primary"]
    first = {}
    for row in primary:
        first.setdefault((row.operator, row.template), row)
    groups = {"all eligible": primary, "first per operator/template": list(first.values())}
    operators = sorted({r.operator for r in primary})
    for operator in operators:
        groups[operator] = [r for r in primary if r.operator == operator]
        groups["omit " + operator] = [r for r in primary if r.operator != operator]
    return groups


def line(stats, version):
    tp, fp, fn = [stats[version + "_" + suffix] for suffix in ("correct", "extra", "missed")]
    return f"{tp}/{fp}/{fn} P={field.ratio(tp, tp+fp)} R={field.ratio(tp, tp+fn)}"


def show(group, rows, *, primary=False):
    for role, counts in totals(rows).items():
        if role == "affected" and not counts["n"]:
            continue
        print(group, "n=" + str(counts["n"]), role, line(counts, "before"), "->", line(counts, "current"),
              "lost", counts["lost"], "gained", counts["gained"],
              *([field.decision(counts)] if primary and role == "passenger" else []))


def verify(captures=None):
    if reader_digest() != READER:
        raise ValueError("Reader or weights changed since c55d8b2")
    cases = scope.locked()
    valencia = panel.valencia.locked()
    saved = json.loads(coverage.RESULT.read_bytes())
    coverage.summary(saved)
    if captures is not None:
        if coverage.replay(captures) != saved:
            raise ValueError("Different candidates or readings")
        if scope.replay(cases, captures) != json.loads(scope.RESULTS.read_bytes()):
            raise ValueError("Different article or station evidence")
        if panel.valencia.replay(valencia, captures) != json.loads(panel.valencia.RESULTS.read_bytes()):
            raise ValueError("Different Metrovalencia evidence")
    return entries()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, help="rerun on private sources and validate board snapshot")
    parser.add_argument("--require-target", action="store_true", help="exit nonzero unless the eligible sample passes")
    args = parser.parse_args()
    items = verify(args.captures)
    from tools import aichi_review, platform_review, rouen_review, shuttle_review
    print("Frozen c55d8b2", "local replay" if args.captures else "archived outputs", len(items), "panel passages")
    if args.captures and shuttle_review.replay(args.captures) != json.loads(shuttle_review.READINGS.read_bytes()):
        raise ValueError("Different Charlotte readings")
    items = shuttle_review.extend(items)
    print("With Charlotte", len(items), "passages, two shuttle events in one family")
    if args.captures and rouen_review.replay(args.captures) != json.loads(rouen_review.READINGS.read_bytes()):
        raise ValueError("Different Rouen readings")
    items = rouen_review.extend(items)
    print("With Rouen", len(items), "passages, four alerts in two families")
    if args.captures and aichi_review.replay(args.captures) != aichi_review.saved():
        raise ValueError("Different Aichi readings")
    items = aichi_review.extend(items)
    print("With Aichi", len(items), "passages, one inspection schedule, two PDF diagnostics excluded")
    if args.captures and platform_review.replay(args.captures) != platform_review.saved():
        raise ValueError("Different platform or control readings")
    items = platform_review.extend(items)
    print("With Naoetsu", len(items), "passages, one access restriction, two other articles excluded")
    groups = checks(items)
    primary = groups["all eligible"]
    print("Eligible operators", len({r.operator for r in primary}), "with passenger positives",
          len({r.operator for r in primary if r.roles[0][0]}))
    print("Correct/extra/missed, precision and recall. Baseline -> frozen.")
    for key, rows in groups.items():
        show(key, rows, primary=True)
    print("Separate diagnostics, excluded from the target")
    for group in sorted({r.group for r in items} - {"primary"}):
        show(group, [r for r in items if r.group == group])
    status = field.decision(totals(primary)["passenger"])
    print("95% passenger precision with no recall or link loss on new operators:", status)
    if args.require_target and status != "meets sample target":
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
