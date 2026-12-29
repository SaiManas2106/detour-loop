"""Count referrals and misses from registered passages and preserved readings."""
from collections import Counter


def workload(rows, report):
    scores, keywords = report["scores"], report["keywords"]
    if list(scores) != ["before", "current"] or set(keywords) != {r["id"] for r in rows}:
        raise ValueError("Check order and keyword coverage")
    counts = {name: Counter(seen=0, referred=0, caught=0, missed=0, extra=0)
              for name in ("before", "current", "keywords", "all")}
    cues = report.get("cues")
    if cues is not None:
        if set(cues) != set(keywords):
            raise ValueError("Missing or unexpected cue")
        counts["combined"] = counts["current"].copy()
    gains = []
    for row, a, b in zip(rows, scores["before"], scores["current"], strict=True):
        if (not row["id"] == a["id"] == b["id"] or type(row["condition"]) is not bool
                or type(keywords[row["id"]]) is not bool):
            raise ValueError("Invalid reference")
        if any(a[k] != b[k] for k in a if k not in ("conditions", "held")):
            raise ValueError("Equipment predictions changed")
        need = row["condition"]
        flags = {name: bool(p["conditions"]) and p["held"] for name, p in (("before", a), ("current", b))}
        flags.update(keywords=keywords[row["id"]], all=True)
        if cues is not None:
            span = cues[row["id"]]
            expected = flags["keywords"] and not b["conditions"]
            if ((span is not None) != bool(expected) or span is not None and not (
                    isinstance(span, list) and len(span) == 2 and all(type(n) is int for n in span)
                    and 0 <= span[0] < span[1])):
                raise ValueError("Invalid secondary check")
            flags["combined"] = flags["current"] or span is not None
        for key, flag in flags.items():
            c = counts[key]
            c["seen"] += 1
            c["referred"] += int(flag)
            c["caught"] += int(flag and need)
            c["missed"] += int(not flag and need)
            c["extra"] += int(flag and not need)
        gains.append(int(need) * (int(flags["current"]) - int(flags["before"])))
    if len(gains) < 2:
        raise ValueError("At least two independent publishers required")
    total = sum(gains)
    summary = dict(methods={method: dict(c) for method, c in counts.items()},
                gains=gains.count(1), losses=gains.count(-1),
                leave_one=[total-max(gains), total-min(gains)])
    if cues is not None:
        delta = {k: counts["combined"][k] - counts["current"][k] for k in ("referred", "caught", "extra")}
        n = delta["caught"]
        delta["leave_one"] = [max(0, n-1), min(n, len(rows)-1)]
        summary["additional"] = delta
    return summary


def measure(rows, readings):
    """Compare two queues against the supplied judgments, one decision per passage."""
    keys = [r["id"] for r in rows]
    if any(set(readings[k]) != {"before", "current"} for k in ("scores", "prompts")):
        raise ValueError("Check both readers")
    if len(set(keys)) != len(keys):
        raise ValueError("Repeated key")
    flags, totals = {}, {}
    for version in ("before", "current"):
        prompts = readings["prompts"][version]
        if set(prompts) != set(keys):
            raise ValueError("Unpaired prompts")
        counts = Counter(positive=0, controls=0, holds=0, false_holds=0, useful_prompts=0,
                         false_prompts=0, caught=0, missed=0, extra=0)
        flags[version] = []
        for row, p in zip(rows, readings["scores"][version], strict=True):
            if row["id"] != p["id"] or type(row["condition"]) is not bool:
                raise ValueError("Mismatched item")
            cue = prompts[row["id"]]
            if cue is not None and (p["conditions"] or not isinstance(cue, list) or len(cue) != 2 or
                                    not all(type(v) is int for v in cue) or not 0 <= cue[0] < cue[1]):
                raise ValueError("Duplicate or invalid prompt")
            need = row["condition"]
            held = bool(p["conditions"]) and p["held"]
            seen = held or cue is not None
            flags[version].append(int(seen and need))
            counts["positive" if need else "controls"] += 1
            if held:
                counts["holds" if need else "false_holds"] += 1
            if cue:
                counts["useful_prompts" if need else "false_prompts"] += 1
            counts["caught"] += seen and need
            counts["missed"] += not seen and need
            counts["extra"] += seen and not need
        totals[version] = dict(counts)
    delta = [y-x for x, y in zip(flags["before"], flags["current"], strict=True)]
    return dict(totals, lost=delta.count(-1), gained=delta.count(1),
                leave_one=[sum(delta)-max(delta), sum(delta)-min(delta)] if len(rows) > 1 else None)


def select(rows, readings, predicate):
    """Keep predictions and optional prompts aligned when slicing by source group."""
    indices = [i for i, row in enumerate(rows) if predicate(row)]
    included = [rows[i] for i in indices]
    subset = dict(scores={k: [v[i] for i in indices] for k, v in readings["scores"].items()},
                  prompts={k: {r["id"]: v[r["id"]] for r in included} for k, v in readings["prompts"].items()})
    return included, subset
