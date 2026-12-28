"""Reproduce the 2025 editorial challenge. Only original archive fields enter selection."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
from typing import NamedTuple

SOURCE = "d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24"
TARGET = Path(__file__).resolve().parents[1] / "data" / "new_sample.json"
STOP = 1767225600
QUERY = """
SELECT DISTINCT id, last_modified_timestamp, "informed_entity.facility_id",
    "header_text.translation.text", "description_text.translation.text",
    "active_period.start_timestamp", "active_period.end_timestamp",
    closed_timestamp, duration_certainty, effect_detail
FROM read_parquet($file)
WHERE created_timestamp >= 1735689600 AND created_timestamp < 1767225600
  AND last_modified_timestamp < 1767225600
  AND id IN (
    SELECT DISTINCT id FROM read_parquet($file)
    WHERE created_timestamp >= 1735689600 AND created_timestamp < 1767225600
      AND effect_detail = 'ELEVATOR_CLOSURE'
  )
ORDER BY ALL
"""

# The keys fix the independently reviewed alert pair. Arrows are explicit labels.
LABELS = {
    (621156, 621157): ('', 'Airport revisions now describe train transfers at Maverick and Wood Island.'),
    (621966, 621967): ('732>731', 'The passageway instructions name 731. The reverse notice directs readers to 912.'),
    (620548, 622016): ('908>905', 'The Green Line exit sequence needs 905 after 906.'),
    (623645, 623646): ('951>952 952>951', 'Each exit sequence returns to Charles/MGH for the opposing elevator.'),
    (626028, 626030): ('', 'The 840 notice is withdrawn at this instant. Its earlier text no longer applies.'),
    (628947, 628948): ('', 'Both Aquarium instructions mention 915, with 914 or 913 for exit.'),
    (628895, 628917): ('', 'The 866 notice offers 756 or 757. The 756 notice has just closed.'),
    (630798, 630801): ('', 'Both Porter descriptions replace earlier reciprocal directions with shuttle text.'),
    (631266, 631271): ('', 'The 714 end is exactly the observation instant. The opposite instruction alone is insufficient.'),
    (635047, 635058): ('709>701', 'The garage list includes 701 as one of three options.'),
    (636350, 636354): ('904>905 905>904', 'The 905 advice uses 904 for the lobby. The reverse advice needs 905 at the underpass.'),
    (636289, 636450): ('', 'The notices describe requesting assistance, a shuttle and a bus route.'),
    (638995, 639028): ('982>985 985>982', 'Both boarding and exit instructions direct readers to the opposing Somerville Avenue lift.'),
    (640888, 640889): ('', 'These two notices describe the same 717 and 716 sequence. Neither points to the other.'),
    (640330, 641596): ('', 'The 901 closure period has yet to begin despite the reciprocal text.'),
    (641743, 641744): ('736>805 805>736', 'Both bounded notices recommend the opposing elevator at the start of the second window.'),
    (642901, 642911): ('909>731', 'The optional passageway exit via 731 qualifies even alongside 912.'),
    (643098, 644449): ('802>967 967>802', 'Each names the other. The 967 notice is over a day old and still open-ended.'),
    (645731, 645748): ('812>979', 'The transfer requires 979 and 808. The 979 advice uses 808 and 804.'),
    (648612, 648616): ('714>715 715>714', 'One traversal in each notice requires the other elevator. Other traversals use 712 or 713.'),
    (650403, 651041): ('823>808', 'The older open 823 notice names 808 for a platform transfer.'),
    (650797, 650798): ('', 'The 900 window opens now. The 899 notice describes a later closure.'),
    (652379, 652380): ('', 'Neither Boston Landing description supplies an instruction.'),
    (655304, 655307): ('974>967', 'The alternative list names 967 or 802. The 967 instructions name 802.'),
    (655502, 655503): ('', 'The explicit end for 886 has just been reached. The 887 notice remains in its window.'),
    (655731, 655732): ('886>887 887>886', 'Each Beachmont notice uses the other elevator after a train reversal.'),
    (657975, 657979): ('764>762', 'The 764 directions list 762 or 763. The opposing directions only name 763.'),
    (661243, 661245): ('920>921 921>920', 'Both platform directions rely on the opposing elevator at Prudential.'),
    (662836, 662837): ('', 'One description names 920. The other gives Route 39 instructions.'),
    (663493, 663498): ('', 'The 861 notice closes at the observation instant. Earlier directions are superseded.'),
    (663187, 664055): ('', 'The 842 notice names 724. The 843 description concerns a walking path and assistance.'),
    (662788, 663802): ('', 'A Haymarket shuttle revision replaces the 903 notice directing readers to 907.'),
    (661030, 669432): ('808>979 979>808', 'The closure preamble describes the source lift. Subsequent directions still require 979, and the other advice names 808.'),
    (668053, 669601): ('', 'The optional 731 route appears in the 909 notice before the 731 closure starts.'),
    (670975, 670977): ('860>861 861>860', 'The 860 exit uses 861. The 861 alternative exit and boarding instructions name 860.'),
    (670523, 672047): ('823>808', 'The platform transfer instructions require 808. The opposing notice names 979 and 978.'),
    (678448, 678449): ('929>930 930>929', 'Ambiguous shorthand. Each asks for a nearby lift by number with the verb omitted. Both merit review.'),
    (681069, 681096): ('', 'The 701 notice has closed. The 703 instructions still mention 701 and 702.'),
    (681774, 681775): ('', 'The Lansdowne descriptions contain no numbered directions.'),
    (684567, 684572): ('901>927', 'Only the Silver Line exit sequence in the 901 notice relies on 927.'),
    (682703, 684720): ('987>983', 'The latest 983 notice warns that 987 is out of service and offers a shuttle. Only the 987 notice still recommends 983.'),
    (685664, 686412): ('', 'The 880 closure starts in January 2026. A prior publication alone does not establish overlap.'),
}


class Notice(NamedTuple):
    id: int
    modified: int
    lift: str
    header: str
    text: str
    start: int | None
    end: int | None
    closed: int | None
    certainty: str
    effect: str

    def export(self, at):
        row = self._asdict()
        row.pop("effect")
        if self.closed is not None and self.closed > at:
            row["closed"] = None
        row["id"] = str(self.id)
        return row


def station(row):
    m = re.match(r'^(.+?)\s+Elevator\s+(\d+)\b', row.header or '', re.I)
    return m[1].casefold() if m and m[2] == row.lift else None


def eligible(revisions):
    return (len({x.modified for x in revisions}) == len(revisions)
            and len({x.lift for x in revisions}) == 1
            and all(station(x) and x.effect == 'ELEVATOR_CLOSURE'
                    and not re.search(r'chinatown|downtown crossing|\bdtx\b',
                                      f'{x.header} {x.text}', re.I)
                    for x in revisions))


def in_window(row, at):
    return (row.start is not None and row.start <= at < (row.end or STOP)
            and at < (row.closed or STOP))


def number(x, y):
    return bool(re.search(r'\b' + re.escape(y.lift) + r'\b', x.text or ''))


def caution(x):
    return bool(re.search(
        r"\b(do not|don.t|never|avoid|cannot|instead of|out of service|unavailable|closed|except)\b",
        x.text or '', re.I))


def stratum(xs, ys, at):
    x = max(r for r in xs if r.modified <= at)
    y = max(r for r in ys if r.modified <= at)
    ax, ay = in_window(x, at), in_window(y, at)
    hx, hy = number(x, y), number(y, x)
    if ax and ay:
        if (hx and caution(x)) or (hy and caution(y)):
            return 'warning'
        if hx and hy:
            return 'mutual'
        if hx or hy:
            return 'one'
        if (any(r.modified < x.modified and number(r, y) for r in xs)
                or any(r.modified < y.modified and number(r, x) for r in ys)):
            return 'rewrite'
        return 'shared'
    if (ax and hx and not ay) or (ay and hy and not ax):
        z = x if not ax else y
        if z.closed and 0 <= at - z.closed < 3600:
            return 'withdrawn'
        if z.end and 0 <= at - z.end < 3600:
            return 'elapsed'
        if z.start and at < z.start:
            return 'future'
    return None


def candidates(by):
    pools = defaultdict(list)
    for i, j in combinations(sorted(by), 2):
        xs, ys = by[i], by[j]
        if xs[0].lift == ys[0].lift or station(xs[0]) != station(ys[0]):
            continue
        first = max(xs[0].modified, ys[0].modified)
        if first - min(xs[-1].modified, ys[-1].modified) > 3600:
            continue
        events = {t for r in xs + ys for t in (r.modified, r.start, r.end, r.closed)
                  if t and first <= t < STOP}
        seen = set()
        for at in sorted(events):
            category = stratum(xs, ys, at)
            if category and category not in seen:
                pools[category].append((at, i, j))
                seen.add(category)
    return pools


def select(by, pools):
    quotas = [('warning', 2), ('elapsed', 2), ('rewrite', 3), ('future', 4),
              ('withdrawn', 4), ('shared', 7), ('one', 10), ('mutual', 10)]
    used, chosen = set(), []
    days, months, stations = Counter(), Counter(), Counter()
    for category, size in quotas:
        prior = set()
        for slot in range(size):
            def priority(pair):
                at, i, j = pair
                x, y = (max(r for r in by[k] if r.modified <= at) for k in (i, j))
                loc = station(x)
                both = x.end is not None and y.end is not None
                bounded_slot = category in ('mutual', 'one') and slot == 0
                tie = hashlib.sha256(f"detour-2025:{i}:{j}:{at}".encode()).hexdigest()
                return (bounded_slot and not both, days[at // 86400], loc in prior,
                        stations[loc], months[datetime.fromtimestamp(at, timezone.utc).month], tie)

            available = [p for p in pools[category] if not used.intersection(p[1:])]
            at, i, j = min(available, key=priority)
            chosen.append((at, i, j))
            days[at // 86400] += 1
            months[datetime.fromtimestamp(at, timezone.utc).month] += 1
            loc = station(by[i][0])
            prior.add(loc)
            stations[loc] += 1
            used.update([i, j])
    return sorted(chosen)


def build(path):
    import duckdb
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SOURCE:
            raise ValueError("This export differs from the frozen source. Use the archived cases.")
    options = dict(threads=3, memory_limit="700MB", autoinstall_known_extensions=False,
                   autoload_known_extensions=False)
    by = defaultdict(list)
    with duckdb.connect(':memory:', config=options) as db:
        for record in db.execute(QUERY, {'file': str(path.resolve())}).fetchall():
            by[record[0]].append(Notice(*record))
    by = {i: rows for i, rows in by.items() if eligible(rows)}
    pools = candidates(by)
    chosen = select(by, pools)
    if {(i, j) for _, i, j in chosen} != set(LABELS):
        raise ValueError('Selected alert IDs diverged from the labeled sample.')
    output = []
    for index, (at, i, j) in enumerate(chosen, 1):
        arrows, reason = LABELS[i, j]
        expected = [edge.split('>') for edge in arrows.split()]
        rows = [r.export(at) for k in (i, j) for r in by[k] if r.modified <= at]
        output.append(dict(id=f"Y25-{index:02d}", at=at, rows=rows,
                           expected=expected, reason=reason))
    return json.dumps(output, ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--out', type=Path, help='Create a new file without overwriting existing files')
    args = parser.parse_args()
    file = args.archive
    if not file.is_file() or file.as_posix().startswith('//') or any(c in str(file) for c in '*?[]'):
        parser.error('Supply one local archive file.')
    output = build(file)
    if args.out:
        with args.out.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(output)
    elif output != TARGET.read_text(encoding="utf-8"):
        raise SystemExit('Sample differs. Preserve the original and inspect the source.')
    print('42 pairs. UTF-8 SHA-256', hashlib.sha256(output.encode()).hexdigest())


if __name__ == '__main__':
    main()
