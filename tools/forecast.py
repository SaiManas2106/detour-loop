"""Forecast a change in archived editorial wording within 60 minutes.

Default mode refits on anonymous grouped counts and verifies the recorded study.
DuckDB is required only for rebuilding the counts from a local Parquet export.
"""
import argparse
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/forecast.json"
SOURCE = "d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24"
COUNTS = "d80b292043c498420521d895fee8830b467d518f1b0099ab10de16c9786ead8b"
HORIZON = 3600
RECENT = 7200
PRIORITY = 0.05
MIN_SUPPORT = 20
RIDGE = 2.0
HEAD = re.compile(r"\belevator\s+#?(\d{2,5})\b", re.I)
LIST = re.compile(r"\belevators?\s+(#?\d{2,5}\b(?:\s*(?:,|and|or|/)\s*(?:(?:and|or)\s+)?#?\d{2,5}\b)*)", re.I)
FEATURES = (
    "scheduled", "open_end", "ends_in_six_hours", "already_started_over_5min",
    "routine_maintenance", "shuttle", "empty_body", "long_body", "names_another_lift",
    "more_than_one_lift", "other_update_in_last_5min", "outbound", "inbound", "reciprocal",
)
BASE_SIZE = 4
SPLITS = {"train": (2019, 2024), "validation": (2024, 2025),
          "2025": (2025, 2026), "2026": (2026, 2027)}


def jan(year):
    return int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp())


STOP = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp())


class Notice(NamedTuple):
    id: int
    created: int
    modified: int
    closed: int | None
    kind: str
    lift: str
    start: int | None
    end: int | None
    header: str
    text: str


def normalize(s):
    return " ".join((s or "").casefold().split())


def wording(row):
    return normalize(row.header), normalize(row.text)


def mentions(row):
    return set(re.findall(r"\d{2,5}", " ".join(LIST.findall(row.text or "")))) - {row.lift}


def eligibility(row):
    if row.kind != "ELEVATOR_CLOSURE":
        return "effect"
    if row.closed is not None and row.closed <= row.modified:
        return "withdrawn"
    if row.start is None or (row.end is not None and row.end <= max(row.start, row.modified)):
        return "period"
    match = HEAD.search(row.header or "")
    if not match or match[1] != row.lift:
        return "identity"
    return None


def features(row, neighbors):
    """Use only the initial row and latest applicable versions visible at creation.

    Neighbors should be a complete local view of the previous two hours. An
    omitted notice can hide a cross-reference. Never infer a lift is usable.
    """
    now = row.created
    if row.modified != now or eligibility(row):
        raise ValueError("An eligible initial publication is required.")
    refs = mentions(row)
    recent = {}
    for other in neighbors:
        if other.id == row.id or not now-RECENT <= other.modified <= now or other.created > now:
            continue
        if other.id not in recent or other.modified > recent[other.id][0].modified:
            recent[other.id] = [other]
        elif other.modified == recent[other.id][0].modified and other not in recent[other.id]:
            recent[other.id].append(other)
    active = [r for same in recent.values() for r in same if len(same) == 1
              and not eligibility(r) and r.lift != row.lift and r.start <= now
              and (r.closed is None or r.closed > now) and (r.end is None or r.end > now)]
    outbound = {r.lift for r in active if r.lift in refs}
    inbound = {r.lift for r in active if row.lift in mentions(r)}
    headline, text = wording(row)
    values = (row.start > now, row.end is None, row.end is not None and row.end <= now + 21600,
              row.start < now - 300, "unavailable due to maintenance" in headline,
              "shuttle" in headline+" "+text, not text, len(text) >= 500, bool(refs), len(refs) > 1,
              any(r.modified >= now-300 for r in active), bool(outbound), bool(inbound),
              bool(outbound & inbound))
    return "".join("1" if v else "0" for v in values)


def outcome(initial, revisions):
    """First later non-withdrawal wording change. This is label-only information."""
    original = wording(initial)
    for row in sorted(revisions, key=lambda x:x.modified):
        if row.id != initial.id or row.modified <= initial.created:
            continue
        if row.modified > initial.created + HORIZON or (row.closed is not None and row.closed <= row.modified):
            break
        if normalize(row.header) and wording(row) != original:
            return row.modified
    return None


def vector(code, size):
    return [1.0, *map(float,code[:size])]


def probability(weights, code):
    z = sum(a*b for a,b in zip(weights, vector(code,len(weights)-1)))
    return 1/(1+math.exp(-max(-35.,min(35.,z))))


def solve(a, b):
    """Positive-definite ridge-regularized Newton system."""
    mat = [row + [value] for row,value in zip(a,b)]
    for j in range(len(b)):
        diag = mat[j][j]
        if diag <= 1e-12:
            raise ValueError("Degenerate training sample.")
        mat[j] = [v/diag for v in mat[j]]
        for k,r in enumerate(mat):
            if k != j:
                mat[k] = [v-r[j]*d for v,d in zip(r,mat[j])]
    return [r[-1] for r in mat]


def fit(groups, size):
    total = sum(v[0] for v in groups.values())
    events = sum(v[1] for v in groups.values())
    if not 0 < events < total:
        raise ValueError("Both classes are needed.")
    weights = [math.log(events/(total-events))] + [0.]*size
    opts = [(code,vector(code,size),*groups[code]) for code in sorted(groups)]

    def loss(w):
        result = RIDGE*sum(v*v for v in w[1:])/2
        for code,_,n,y in opts:
            p = probability(w,code)
            result += -y*math.log(p) - (n-y)*math.log1p(-p)
        return result

    for _ in range(60):
        hessian = [[0.]*(size+1) for _ in weights]
        slope = [0.] + [RIDGE*v for v in weights[1:]]
        for j in range(1,len(weights)):
            hessian[j][j] = RIDGE
        for code,x,n,y in opts:
            p = probability(weights,code)
            for i,a in enumerate(x):
                slope[i] += (n*p-y)*a
                for j,b in enumerate(x):
                    hessian[i][j] += n*p*(1-p)*a*b
        step = solve(hessian,slope)
        if max(map(abs,step)) < 1e-7:
            break
        rate = 1.
        old = loss(weights)
        while rate > 1e-8:
            new = [w-rate*s for w,s in zip(weights,step)]
            if loss(new) <= old:
                weights = new
                break
            rate /= 2
        else:
            raise ValueError("No descent.")
    else:
        raise ValueError("Training did not converge.")
    return [round(v,9) for v in weights]


def context(code):
    return code[0]+code[11:13]


def support_table(groups):
    support = Counter()
    for code,(n,_) in groups.items():
        support[context(code)] += n
    return dict(sorted(support.items()))


def priority(p, count):
    if count < MIN_SUPPORT:
        return "abstain"
    return "review_first" if p >= PRIORITY else "unranked"


def predict(row, neighbors, model):
    """Raw score for analysis, plus a gated priority for a human review queue."""
    code = features(row,neighbors)
    p = probability(model["weights"]["model"],code)
    count = model["support"].get(context(code),0)
    return dict(scope="Experimental 60-minute wording-change forecast. No travel guidance.",
                score=round(p,6),support=count,priority=priority(p,count),
                timing_only=round(probability(model["weights"]["baseline"],code),6),
                training_rate=round(probability(model["weights"]["constant"],code),6))


def new_case(path, model):
    """Local, editor-supplied snapshot. Never read credentials or call a provider."""
    if path.as_posix().startswith("//") or not path.is_file() or path.stat().st_size>500_000:
        raise ValueError("Provide one local JSON file of at most 500 KB.")

    def unpack(record):
        notice=Notice(**record)
        if (any(type(x) is not int for x in (notice.id,notice.created,notice.modified))
                or any(x is not None and type(x) is not int for x in (notice.closed,notice.start,notice.end))
                or any(not isinstance(x,str) for x in (notice.kind,notice.lift,notice.header,notice.text))
                or notice.created>notice.modified):
            raise ValueError("Invalid snapshot row.")
        return notice

    payload=json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(payload,dict) or payload.get("context_complete") is not True:
        return {"priority":"abstain","reason":"Missing two-hour context."}
    row=unpack(payload["initial"])
    others=[unpack(r) for r in payload["neighbors"]]
    return predict(row,others,model)


def measure(weights, groups, support):
    ranked = defaultdict(lambda:[0,0])
    bins = {key:[0,0,0.] for key in ("under_1pct","1_to_5pct","5_to_20pct","20pct_plus")}
    total = events = abstained = flagged = found = 0
    sse = mass = 0.
    for code in sorted(groups):
        n,y = groups[code]
        p = probability(weights,code)
        status = priority(p,support.get(context(code),0))
        total += n
        events += y
        abstained += n*(status == "abstain")
        flagged += n*(status == "review_first")
        found += y*(status == "review_first")
        sse += y*(1-p)**2 + (n-y)*p**2
        mass += n*p
        ranked[p][0] += n-y
        ranked[p][1] += y
        key = ("under_1pct" if p < .01 else "1_to_5pct" if p < .05
               else "5_to_20pct" if p < .2 else "20pct_plus")
        bins[key][0] += n
        bins[key][1] += y
        bins[key][2] += n*p
    wins = seen_negatives = 0
    for p,(neg,pos) in sorted(ranked.items()):
        wins += pos*(seen_negatives+neg/2)
        seen_negatives += neg
    return dict(brier=round(sse/total,8), mean=round(mass/total,6),
                auc=round(wins/(events*seen_negatives),6) if events and seen_negatives else None,
                flagged=flagged,found=found,abstained=abstained,
                calibration={k:dict(n=n,events=y,mean=round(s/n,6)) for k,(n,y,s) in bins.items() if n})

QUERY = """
WITH records AS (
    SELECT id, created_timestamp AS created, last_modified_timestamp AS modified,
           closed_timestamp AS closed, effect_detail AS kind,
           "informed_entity.facility_id" AS lift, "active_period.start_timestamp" AS began,
           "active_period.end_timestamp" AS ends, "header_text.translation.text" AS header,
           "description_text.translation.text" AS body
    FROM read_parquet($file)
    WHERE created_timestamp >= $start AND last_modified_timestamp < $stop
)
SELECT DISTINCT * FROM records WHERE id IN
    (SELECT id FROM records WHERE kind='ELEVATOR_CLOSURE' AND created=modified)
ORDER BY modified, id, header, body
"""


def load_rows(path):
    if not path.is_file() or path.as_posix().startswith("//") or any(c in str(path) for c in "*?[]"):
        raise ValueError("Supply the local archive file.")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest() != SOURCE:
            raise ValueError("Archive differs from the frozen source.")
    import duckdb
    settings = dict(threads=3, memory_limit="800MB", autoinstall_known_extensions=False,
                    autoload_known_extensions=False)
    with duckdb.connect(":memory:", config=settings) as db:
        return [Notice(*r) for r in db.execute(QUERY,{"file":str(path.resolve()),
                                                  "start":jan(2019),"stop":STOP}).fetchall()]


def segment(now):
    for name,(start,stop) in SPLITS.items():
        if jan(start) <= now < min(STOP,jan(stop)):
            return name, min(STOP,jan(stop))
    raise ValueError("Timestamp out of range.")


def extract(rows):
    groups = {key:defaultdict(lambda:[0,0]) for key in SPLITS}
    excluded = {key:Counter() for key in SPLITS}
    history = defaultdict(list)
    for r in rows:
        history[r.id].append(r)
    recent = deque()
    examples = {}
    for now,batch in itertools.groupby(rows, key=lambda x:x.modified):
        updates = list(batch)
        while recent and recent[0].modified < now - RECENT:
            recent.popleft()
        recent.extend(updates)
        initial = defaultdict(list)
        for r in updates:
            if r.created == now:
                initial[r.id].append(r)
        for candidates in initial.values():
            if not any(r.kind == "ELEVATOR_CLOSURE" for r in candidates):
                continue
            row = candidates[0]
            key,stop = segment(now)
            reason = ("ambiguous" if len(candidates) != 1 else "boundary" if now+HORIZON >= stop
                      else eligibility(row))
            if reason:
                excluded[key][reason] += 1
                continue
            code = features(row,recent)
            changed_at = outcome(row,history[row.id])
            groups[key][code][0] += 1
            groups[key][code][1] += int(changed_at is not None)
            if key == "2025":
                rank = 0 if code[13]=="1" else 1 if code[11]=="1" else 2
                examples.setdefault(rank,dict(id=str(row.id),created=now,changed_at=changed_at,code=code))
    return dict(groups={k:dict(sorted(v.items())) for k,v in groups.items()},
                excluded={k:dict(sorted(v.items())) for k,v in excluded.items()},
                example=examples[min(examples)])


def build(raw):
    groups = raw["groups"]
    for rows in groups.values():
        for code,(n,y) in rows.items():
            if len(code)!=len(FEATURES) or set(code)-{'0','1'} or not 0<=y<=n or n<1:
                raise ValueError("Invalid grouped counts.")
    weights = {k:fit(groups["train"],size)
               for k,size in (("constant",0),("baseline",BASE_SIZE),("model",len(FEATURES)))}
    support = support_table(groups["train"])
    splits = {}
    for k in SPLITS:
        cohort = groups[k]
        splits[k] = dict(n=sum(x[0] for x in cohort.values()),events=sum(x[1] for x in cohort.values()),
                         **{name:measure(w,cohort,support) for name,w in weights.items()})
    case = raw["example"]
    score = probability(weights["model"],case["code"])
    count = support.get(context(case["code"]),0)
    example = dict(case,score=round(score,6),support=count,priority=priority(score,count))
    return dict(source_sha256=SOURCE, target="Visible heading or body changes within 60 minutes",
                threshold=PRIORITY,min_support=MIN_SUPPORT,features=list(FEATURES),
                weights=weights,support=support,splits=splits,example=example,raw=raw)


def verify():
    saved = json.loads(OUT.read_text(encoding="utf-8"))
    canonical = json.dumps(saved["raw"],sort_keys=True,separators=(",",":")).encode()
    if hashlib.sha256(canonical).hexdigest() != COUNTS:
        raise ValueError("Frozen cohort changed.")
    report = build(saved["raw"])
    if report != saved:
        raise ValueError("Forecast record mismatch.")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--archive", type=Path, help="Re-extract from the original local Parquet file")
    group.add_argument("--predict", type=Path, help="Score an editor-supplied local snapshot")
    parser.add_argument("--record", action="store_true", help="Write only if no record exists")
    args = parser.parse_args()
    if args.record and (OUT.exists() or not args.archive):
        parser.error("A fresh output and the original archive are required.")
    if args.archive:
        report = build(extract(load_rows(args.archive)))
        if args.record:
            with OUT.open("x", encoding="utf-8",newline="\n") as f:
                json.dump(report,f,indent=2)
                f.write("\n")
        elif report != verify():
            raise SystemExit("Original extraction differs.")
    else:
        report = verify()
    if args.predict:
        try:
            print(json.dumps(new_case(args.predict,report),indent=2))
        except (ValueError,TypeError,KeyError,OSError,RecursionError):
            parser.error("Cannot score this snapshot. Check the input against docs/forecast.md.")
        return
    for key,s in report["splits"].items():
        print(key, s["events"],"changes in",s["n"],"alerts")
        for method in ("constant","baseline","model"):
            print(method,{k:v for k,v in s[method].items() if k!="calibration"})
    print("Example",report["example"])
    print("Refit and verified scores for 4 time slices. Experimental editorial priority only.")


if __name__=="__main__":
    main()
