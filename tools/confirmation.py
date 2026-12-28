"""Reproduce the 2023 confirmation set directly from a local MassDOT LAMP archive."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

if __package__:
    from . import new_sample as source
else:
    import new_sample as source

TARGET = Path(__file__).resolve().parents[1] / "data" / "confirmation.json"
STOP = 1704067200
QUERY = """
SELECT DISTINCT id, last_modified_timestamp, "informed_entity.facility_id",
    "header_text.translation.text", "description_text.translation.text",
    "active_period.start_timestamp", "active_period.end_timestamp",
    closed_timestamp, duration_certainty, effect_detail
FROM read_parquet($file)
WHERE created_timestamp >= 1672531200 AND created_timestamp < 1704067200
  AND last_modified_timestamp < 1704067200
  AND id IN (
    SELECT DISTINCT id FROM read_parquet($file)
    WHERE created_timestamp >= 1672531200 AND created_timestamp < 1704067200
      AND effect_detail = 'ELEVATOR_CLOSURE'
  )
ORDER BY ALL
"""

LABELS = {
    (481144, 481150): ('', 'Maverick 965 has just closed. Similar wording in earlier revisions cannot establish overlap.'),
    (481283, 482099): ('', 'Both earlier directions have been superseded by requests for a Davis shuttle.'),
    (484158, 484289): ('881>840', 'The 881 instructions use 840 for boarding and exit. The 840 instructions request a shuttle.'),
    (484450, 484451): ('864>865 865>864', 'Both Wellington directions name the other lift. The train crossing does not remove that dependency.'),
    (486229, 486230): ('', 'The 904 estimate ends at this instant. Neither direction has two applicable notices.'),
    (489152, 489437): ('915>924 924>915', 'The 915 exit offers 924 or 923. The older 924 boarding instructions direct readers to 915.'),
    (490353, 490355): ('', 'The 900 notice is closed. The 898 description also uses 900 as a distance.'),
    (490666, 493127): ('', 'The current Wellington instructions in both notices use a shuttle via Sullivan Square.'),
    (493962, 493963): ('', 'Neither Lansdowne notice supplies an alternative lift.'),
    (499413, 499520): ('855>853', 'The Commuter Rail instructions name 853 for both boarding and exit despite another station option.'),
    (500906, 500908): ('951>952', 'The 951 exit depends on 952. The other notice stages a shuttle at Kendall.'),
    (501353, 501356): ('', 'A shuttle revision replaced the reference to 728. The other notice describes requesting assistance.'),
    (501993, 501994): ('929>930 930>929', 'Ambiguous shorthand. Each abbreviated request names the nearby counterpart despite the missing verb.'),
    (502658, 502660): ('918>919', 'The 918 Silver Line boarding sequence needs 919. The 919 instructions name 927 and 901.'),
    (507198, 507283): ('', 'The 921 notice closed before the 920 notice became applicable.'),
    (508749, 508750): ('', 'One notice asks for assistance and the other relies on a third lift, 968.'),
    (508805, 508950): ('814>815 815>814', 'Both Alewife instructions direct readers to the opposing nearby lift.'),
    (511708, 511759): ('923>914', 'The 923 exit via 914 conflicts. The current 914 notice describes a shuttle.'),
    (515621, 516461): ('', 'The 927 scheduled closure has yet to begin. The 918 advisory is open-ended.'),
    (519269, 519273): ('', 'Both Oak Grove notices refer to Wellington shuttle assistance.'),
    (521865, 521866): ('', 'The 823 transfer uses 808, whose window starts after the 823 window ends.'),
    (522254, 522255): ('770>772 772>770', 'At the shared start, both headings and descriptions identify the other elevator as an alternative.'),
    (525170, 525171): ('806>807 807>806', 'Both Quincy Adams notices direct readers to the opposing garage elevator.'),
    (516535, 526493): ('756>757 757>756', 'The current 756 heading still directs readers to 757 despite an empty description. The 757 description directs readers to 756.'),
    (523557, 523558): ('', 'Shawmut windows occur on consecutive days. The 954 window has yet to start.'),
    (531043, 531044): ('987>983', 'The 987 description names 983, even though its heading also offers buses. The 983 description has been cleared.'),
    (536138, 536143): ('701>703 703>701', 'Both Wonderland lists contain the opposing lift and also name 702.'),
    (537382, 537383): ('', 'The 713 notice closes at the observation instant. The 714 mention alone is insufficient.'),
    (537759, 537764): ('974>975 975>974', 'Both State station approaches depend on the opposing elevator. The separate 967 or 802 options do not remove that step.'),
    (540373, 540378): ('962>963', 'The 962 directions via the eastbound platform require 963. The reverse notice requests a shuttle.'),
    (540576, 540591): ('', 'The 963 estimate has reached its exclusive end despite the 962 reference.'),
    (541284, 541289): ('', 'Savin Hill instructions describe a shuttle and a walking route to the main entrance.'),
}


def selection(by, pools):
    # Reserve examples with explicit end times before drawing uncertain positives.
    pools = {k: list(v) for k, v in pools.items()}
    for name in ('one','mutual'):
        def bounded(entry):
            at, i, j=entry
            return all(max(r for r in by[k] if r.modified <= at).end is not None
                       for k in (i, j))
        pools['timed_'+name] = [p for p in pools[name] if bounded(p)]
        pools[name] = [p for p in pools[name] if not bounded(p)]
    quotas = [('elapsed', 2), ('timed_one', 2), ('timed_mutual', 2), ('rewrite', 3),
              ('future', 3), ('withdrawn', 4), ('shared', 4), ('one', 6), ('mutual', 6)]
    chosen, used = [], set()
    days, months, stations = Counter(), Counter(), Counter()
    for name, size in quotas:
        prior = set()
        for _ in range(size):
            def priority(item):
                at, i, j = item
                loc = source.station(by[i][0])
                month = datetime.fromtimestamp(at, timezone.utc).month
                tie = hashlib.sha256(f"confirm-2023:{i}:{j}:{at}".encode()).hexdigest()
                return days[at // 86400], loc in prior, months[month], stations[loc], tie

            options = [p for p in pools[name] if not used.intersection(p[1:])]
            at, i, j = min(options, key=priority)
            chosen.append((at, i, j))
            days[at // 86400] += 1
            months[datetime.fromtimestamp(at, timezone.utc).month] += 1
            loc = source.station(by[i][0])
            prior.add(loc)
            stations[loc] += 1
            used.update([i, j])
    return sorted(chosen)


def build(path):
    import duckdb
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != source.SOURCE:
            raise ValueError("Source changed. Use the existing frozen cases.")
    options = dict(threads=3, memory_limit="700MB", autoinstall_known_extensions=False,
                   autoload_known_extensions=False)
    raw = defaultdict(list)
    with duckdb.connect(':memory:', config=options) as db:
        for record in db.execute(QUERY, {'file': str(path.resolve())}).fetchall():
            raw[record[0]].append(source.Notice(*record))
    by = {i: rows for i, rows in raw.items() if source.eligible(rows)}
    # The shared helper accepts events up to the end of 2025. Restrict its
    # candidate boundaries to 2023 as well as filtering the source rows above.
    pools = {k: [p for p in v if p[0] < STOP] for k, v in source.candidates(by).items()}
    selected = selection(by, pools)
    if {(i, j) for _, i, j in selected} != set(LABELS):
        raise ValueError('Selected alert IDs diverged from the labeled sample.')
    output = []
    for index, (at, i, j) in enumerate(selected, 1):
        arrows, reason = LABELS[i, j]
        expected = [edge.split('>') for edge in arrows.split()]
        rows = [r.export(at) for k in (i, j) for r in by[k] if r.modified <= at]
        output.append(dict(id=f"Y23-{index:02d}", at=at, rows=rows,
                           expected=expected, reason=reason))
    return json.dumps(output, ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--out', type=Path, help='Create a separate file without overwriting existing files')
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
    print('32 pairs. UTF-8 SHA-256', hashlib.sha256(output.encode()).hexdigest())


if __name__ == '__main__':
    main()
