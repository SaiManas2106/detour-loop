"""Replay a dated comparison of archived wording. No live state or publishing."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

import engine


# Manual transcription from the archived listing. The last two notices have
# either an open interval or an approximate end, never a firm bound.
# Keys map to content digests in data/context-transfer.json.
WINDOWS = {
    "new21-01": ("2", "2026-05-11", "2026-08-11"),
    "new21-02": ("1", "2026-04-20", "2026-07-03"),
    "new21-03": ("2", None, None),
    "new21-04": ("2", "2026-05-28", None),
}
DAY = "2026-06-29"


def calendar_day(iso, *, through=False):
    """Date comparison only. Encode printed inclusive dates as half-open bounds."""
    if iso is None:
        return None
    d = date.fromisoformat(iso) + timedelta(days=int(through))
    return int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp())


def compare(records, day=DAY):
    """Compare a number-only join with station-scoped engine results on a fixed list."""
    at = calendar_day(day)
    groups = defaultdict(list)
    for r in records:
        if not all(r[k].strip() for k in ("station", "agency", "id", "lift")):
            raise ValueError("Incomplete source identity")
        groups[r["agency"], r["station"]].append(dict(
            id=r["id"], lift=r["lift"], suggested=r["suggested"],
            # Supply all records together. Actual publication times are unknown.
            modified=at, start=calendar_day(r["start"]), end=calendar_day(r["end"], through=True)))
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("Duplicate record")

    def predictions(row, use_headers):
        return ({"to": lift} for lift in row["suggested"])

    flags = {}
    for bundle in groups.values():
        review = engine.inspect(bundle, at, reader=predictions)
        for key in ("possible", "conflicts"):
            for pair in review[key]:
                flags[pair["source"], pair["target"]] = key
    pairs = []
    for source in records:
        for target in records:
            if source["id"] == target["id"] or target["lift"] not in source["suggested"]:
                continue
            if source["agency"] != target["agency"]:
                reason = "agency"
            elif source["station"] != target["station"]:
                reason = "station"
            else:
                reason = flags.get((source["id"], target["id"]), "unconfirmed")
            pairs.append(dict(source=source["id"], target=target["id"], reason=reason))
    return dict(day=day, notices=records, pairs=pairs)


def example(labels, predictions):
    """Use first model outputs only. Gold labels play no part in the comparison."""
    found = {r["id"]: r["context"] for r in predictions}
    cases = {r["id"]: r for r in labels if r["kind"] == "archive"}
    if cases.keys() != WINDOWS.keys():
        raise ValueError("Archive sample changed")
    records = []
    for key, (lift, start, end) in WINDOWS.items():
        r = cases[key]
        records.append(dict(id=key, station=r["station"], agency=r["agency"],
                            lift=lift, start=start, end=end, suggested=found[key]))
    return compare(records)
