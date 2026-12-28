"""Read the printed groups in an elevator detour. Do not infer a navigable route."""
from pathlib import Path
import json
import re

import bulletin_reader as previous
from language import canonical
from outage_mentions import Mention

WEIGHTS = Path(__file__).resolve().parent / "data/map-weights.json"
THRESHOLD = previous.THRESHOLD
_ID = r"(?:[A-ZＡ-Ｚ]{1,3}[-]?[0-9０-９]{0,4}|[0-9０-９]{1,5})"
_LABEL = re.compile(_ID)
_GROUP = re.compile(r"(?:エレベータ[ー]?|電梯|升降機|电梯|升降机)\s*[（(]\s*("
                    + _ID + r"(?:\s*(?:[,，、・/／及或]|または|および|又は|もしくは)\s*" + _ID
                    + r"){0,15})\s*[）)]")
_TRAITS = {
    "ride": r"乗[りっる]|上[がりっ]|降[りる]|移動|お進み|お越し|お回り|渡[るっ]|経由|ご利用",
    "request": r"ください|下さい|お願い|利用願|ご案内",
    "work": r"工事|閉鎖|休止|点検|使用不可|停止|故障|運休|利用でき|利用いただけま[せず]",
    "schedule": r"予定|期間|順次|再開|運転開始|供用開始|再開済み",
}


def _clause(value, first):
    # A comma inside a parenthesized destination list does not end a verb
    # phrase. Match bounded, non-nested parentheses before splitting clauses.
    value = re.sub(r"[（(][^()（）\n]{0,100}[）)]", " ", value)
    pieces = re.split("[。；，、！？\n]", value)
    return pieces[0][:100] if first else pieces[-1][-100:]


def contextualize(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    groups = list(_GROUP.finditer(text))
    items = []
    for m in previous.contextualize(text):
        if not any(a < hit.end() and b > hit.start() for hit in groups for _, a, b in m.codes):
            items.append(m)
    for hit in groups:
        codes = tuple((canonical(m[0]) or m[0].upper(), m.start(), m.end())
                      for m in _LABEL.finditer(text, hit.start(1), hit.end(1)))
        left = _clause(text[:hit.start()], False)
        right = _clause(text[hit.end():], True)
        items.append(Mention(codes, left, right, "", "", "native"))
    yield from sorted(items, key=lambda x: x.codes[0][1])


def features(text, m):
    f = previous.extra(text, m)
    if m.style == "native":
        for name, rx in _TRAITS.items():
            if re.search(rx, m.left + " " + m.right):
                f["map:" + name] = 1.
    return f


def predict(text, weights):
    return previous.classify(text, weights, contextualize, features)


def load():
    data = json.loads(WEIGHTS.read_bytes())
    if data["threshold"] != THRESHOLD:
        raise ValueError("Check detour model version")
    return {**previous.load(), **data["weights"]}
