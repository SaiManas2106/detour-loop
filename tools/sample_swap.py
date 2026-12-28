"""Select fresh wording for the copy task. Data provided by MassDOT, via MBTA LAMP."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import update_readings

DATA = ROOT / "data"
QUERY = """
SELECT id, last_modified_timestamp, "header_text.translation.text" AS header,
       "description_text.translation.text" AS body,
       list(DISTINCT "informed_entity.facility_id") AS lifts
FROM read_parquet(?)
WHERE created_timestamp >= 1767225600 AND created_timestamp < 1796083200
  AND last_modified_timestamp >= 1767225600 AND last_modified_timestamp < 1796083200
  AND effect_detail = 'ELEVATOR_CLOSURE'
  AND length(trim("description_text.translation.text")) > 0
GROUP BY ALL
ORDER BY last_modified_timestamp, id, header, body
"""


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def exclusions(archive):
    from tools.sample_whole import exclusions, key, sentence_key
    _, _, bodies, ordered = exclusions()
    for r in update_readings.read("real-whole"):
        bodies.add(key(r["description"]))
        ordered.add(sentence_key(r["description"]))
    prior = update_readings.material(archive)
    for r in update_readings.read("revision-labels"):
        body = prior[r["id"], r["at"], r["lift"]]
        bodies.add(key(body))
        ordered.add(sentence_key(body))
    # Also block alert IDs in timing, training and paired examples. Store this
    # list with the labels so future published examples cannot shrink the pool.
    ids = set()
    for path in DATA.glob("*.json"):
        if not path.name.startswith(("swap-", "feed-")):
            ids.update(re.findall(r"(?<!\d)\d{6,7}(?!\d)", path.read_text(encoding="utf-8")))
    return ids, bodies - {""}, ordered - {""}


def shingles(letters):
    # A paragraph swap plus small spelling edits can pass SequenceMatcher.
    return {letters[i:i+7] for i in range(len(letters)-6)}


def sample(archive, blocked=None):
    import duckdb
    from tools.sample_whole import join, key, repeats, sentence_key
    ids, bodies, ordered = exclusions(archive)
    with duckdb.connect(":memory:", config={"autoload_known_extensions": False,
                                            "autoinstall_known_extensions": False}) as db:
        raw = db.execute(QUERY, [str(archive.resolve())]).fetchall()
    removed = sorted({str(r[0]) for r in raw} & ids) if blocked is None else blocked
    seen = set(removed)
    counts = Counter(nonempty=len(set(r[0] for r in raw)), prior=len(removed))
    versions = Counter((str(r[0]),r[1]) for r in raw)
    past = [shingles(body) for body in bodies]
    kept = []
    rejected = set()
    for k, at, title, body, lifts in raw:
        k = str(k)
        if k in seen:
            continue
        if len(lifts)!=1 or not re.fullmatch(r"[0-9]+", lifts[0] or ""):
            continue
        lift = lifts[0]
        if not re.search(rf"\belevator\s*#?\s*{lift}\b", title or "", re.I):
            continue
        seen.add(k)
        if versions[k,at] != 1:
            counts["ambiguous"] += 1
            continue
        letters, sentences = key(body), sentence_key(body)
        if not letters or letters in bodies or letters in rejected:
            counts["repeat"] += 1
            continue
        rejected.add(letters)
        if any(min(len(letters),len(other)) >= 20 and (letters in other or other in letters)
               for other in bodies):
            counts["embedded"] += 1
            continue
        if repeats(letters, bodies) or repeats(sentences, ordered):
            counts["similar"] += 1
            continue
        bodies.add(letters)
        ordered.add(sentences)
        text = join(title, body)
        window = shingles(letters)
        near = any(200*len(window & w) >= 85*(len(window)+len(w)) for w in past if w)
        past.append(window)
        kept.append(dict(id=k, at=at, affected=lift, sha256=digest(text),
                         similar_fragments=near, text=text))
    counts.update(selected=len(kept), no_match=counts["nonempty"]-len(seen))
    return dict(blocked=removed, counts=dict(counts), rows=kept)
