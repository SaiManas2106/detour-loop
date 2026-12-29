"""Standalone recommendation reader and a narrow, independent ID-list comparison."""
from functools import lru_cache
import json
from pathlib import Path
import re
import unicodedata

import instruction_reader as previous
from mention_model import prob
from outage_mentions import Mention

WEIGHTS = Path(__file__).parent / "data" / "unit-weights.json"
THRESHOLD = previous.THRESHOLD
compare_exits = previous.compare_exits

# Numeric unit groups in Japanese and Korean. Preserve the printed digits.
KEY = r"\d{1,5}"
GROUP = re.compile(r"(?<![A-Za-z0-9０-９~～〜‐–—-])("+KEY+
                   r"(?:[ \t]*[、，,・][ \t]*"+KEY+r"){0,12})[ \t]*(号機|호기)")
NUMBER = re.compile(KEY)
SUBJECT = re.compile(r"エレベータ[ー]?|エスカレータ[ー]?|エンジン|発電機|空調機|給湯器|航空機|飛行機|"
                     r"洗濯機|自動販売機|엘리베이터|승강기|에스컬레이터|발전기|항공기|세탁기|보일러|냉방기")
LIFT = re.compile(r"エレベータ[ー]?|엘리베이터|승강기")
REQUEST = re.compile(r"^[ \t）)]*(?:を?[ \t]*(?:お使い|ご利用|使用)(?:を?して)?(?:ください|下さい|願います)|"
                     r"(?:를|을)?\s*(?:이용|사용|탑승)(?:하여|해|해\s*주|하여\s*주|해\s*주시기|해\s*주시길|해\s*주세요|해\s*주십시오)?"
                     r"\s*(?:주시기|주십시오|주세요|바랍니다|요망|하세요|하십시오|주시길))")
VETO = re.compile(r"停止|休止|使えま|不可|禁止|利用でき|ご遠慮|以外|を除|お控え|ないで|"
                  r"중단|정지|중지|금지|마세요|말아|불가|고장|제외|수 없|않|마시|삼가|이용하지")
WORK = re.compile(r"保守|点検|工事|更新|교체|점검|수리|공사")
BREAK = re.compile(r"[。；\n！？.!?;]")


def groups(t):
    for hit in GROUP.finditer(t):
        a,b = hit.span(1)
        # The older reader already handles individual Japanese units. Never
        # promote the end of a range, the tail of a long group or a counter.
        if hit[2]=="号機" and NUMBER.fullmatch(hit[1]):
            continue
        before = t[max(0,a-240):a]
        if re.search(r"\d\s*[、，,・〜~～/–—-]\s*$",before):
            continue
        context = list(SUBJECT.finditer(before))
        if not context or not LIFT.fullmatch(context[-1][0]):
            continue
        if before[context[-1].end():].count("\n") > 6:
            continue
        tail = BREAK.split(t[hit.end():hit.end()+100],maxsplit=1)[0].strip()
        left = BREAK.split(before)[-1]
        tokens = tuple((unicodedata.normalize("NFKC",m[0]),m.start(),m.end())
                       for m in NUMBER.finditer(t,a,b))
        yield Mention(tokens,left,tail,"","","unit")


def terms(m):
    # No digits, station names, URLs or document labels enter this classifier.
    yield "bias"
    if REQUEST.search(m.right):
        yield "request"
    if VETO.search(m.right):
        yield "veto"
    if WORK.search(m.right):
        yield "works"


@lru_cache(maxsize=1)
def unit_weights():
    record=json.loads(WEIGHTS.read_bytes())
    if record["threshold"]!=THRESHOLD:
        raise ValueError("Check unit model")
    return record["weights"]


load = previous.load


def contextualize(text):
    return iter(sorted([*previous.contextualize(text),*groups(text)],key=lambda m:m.codes[0][1]))


def predict(text, weights, *, status_check=None):
    if not isinstance(text,str) or not text.strip() or len(text)>16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    units=list(groups(text))
    vetoed={a for m in units if VETO.search(m.right) for _,a,_ in m.codes}

    def role(source,m,labels):
        # A previous tokenizer may stop at the first comma. Apply the veto
        # only to these spans, never to another occurrence of the same ID.
        if any(a in vetoed for _,a,_ in m.codes):
            return "warning"
        if status_check and status_check(source,m):
            return "status"
        return previous.decide(source,m,labels)

    data = previous.predict(text, weights,role=role)
    for m in units:
        features = list(terms(m))
        score = round(prob(sum(unit_weights()[k] for k in features)),8)
        # Only supplement direct instructions. A status or negation alone
        # cannot establish a recommendation, even with a high numeric score.
        if "request" not in features or "veto" in features or score < THRESHOLD:
            continue
        for key,a,b in m.codes:
            if key not in data["model"] or score > data["scores"][key]:
                data["scores"][key]=score
                data["evidence"][key]=[a,b]
            if key not in data["model"]:
                data["model"].append(key)
    data["model"].sort()
    return data


def compare_ids(source, draft):
    """Compare explicit number sets. Approval and source safety are separate."""
    source=sorted(set(source))
    draft=sorted(set(draft))
    if not source:
        return dict(status="manual",source=[],draft=draft,missing=[],extra=[])
    missing=sorted(set(source)-set(draft))
    extra=sorted(set(draft)-set(source))
    return dict(status="check" if missing or extra else "same",source=source,
                draft=draft,missing=missing,extra=extra)


def parse_ids(text):
    if not isinstance(text,str) or len(text)>160:
        raise ValueError("Provide a short list of printed lift IDs.")
    if not text.strip():
        return []
    parts = [s.strip().upper() for s in unicodedata.normalize("NFKC",text).split(",")]
    if len(parts)>16 or any(not re.fullmatch(r"(?:[A-Z]{1,5}-?\d{1,6}[A-Z]?|\d{1,6}[A-Z]?|\d{1,5}-\d{1,5})",s) for s in parts):
        raise ValueError("Use printed lift IDs separated by commas, such as 1-02, B-07 or 09.")
    return [re.sub(r"(?<=[A-Z])-(?=\d)", "", s) for s in parts]
