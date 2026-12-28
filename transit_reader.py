"""Local transit role classification, preserving source coordinates."""
import json
from pathlib import Path
import re
import unicodedata

import layout_reader as layout
from language import canonical
from mention_model import THRESHOLD, prob
from outage_mentions import Mention

WEIGHTS = Path(__file__).resolve().parent / "data/transit-weights.json"

# Detect a register from equipment vocabulary, not station or operator names.
_NATIVE = re.compile(r"\b(?:ascenseurs?|aufz(?:ug|ugs|üge|ügen)|fahrst(?:uhl|uhls|ühle)|"
                     r"bahnsteigaufzug|personenaufzug|aufzugsanlage|fahrgäste|ausweichen|"
                     r"liftanlage|lift\s+nr|außer\s+betrieb|baumaßnahmen)\b", re.I)
_NOUN = (r"(?i:\b(?:ascenseurs?|aufz(?:ug|ugs|üge|ügen)|fahrst(?:uhl|uhls|ühle)|"
         r"(?:bahnsteig|personen)aufzug|aufzugsanlage|liftanlage|lifts?))\b")
_MARK = r"(?i:(?:n(?:[°ºo]s?|r|um[ée]ros?)\.?|nummer|identifiant|id))"
_PAD = r"[\s:,(#«\"'’=\-–]{0,16}"
_CODE = r"([A-Z]{1,6}[ \t-]?\d{1,6}(?:-[A-Z]?\d{1,5})?[A-Z]?|\d{1,6}(?:-\d{1,5})?[A-Z]?|[A-Z])(?!\w)"
_CJK = re.compile(r"(?:電梯|升降機|电梯|升降机|エレベーター)")
_CJK_ID = r"([A-Z]{0,3}[-]?[0-9０-９]{1,5}[A-Z]?|[A-Z])"
_CJK_PREFIX = re.compile(r"(?<![A-Za-z0-9０-９-])" + _CJK_ID + r"\s*(?:號|号|番|号機)?\s*" + _CJK.pattern)
_CJK_SUFFIX = re.compile(_CJK.pattern + r"\s*(?:編號|编号|番号|No\.?|#|第)?\s*[（(]?\s*" + _CJK_ID + r"(?![0-9A-Za-z])")
_FIRST = re.compile(_NOUN + _PAD + "(?:" + _MARK + _PAD + ")?" + _CODE)
_MORE = re.compile(r"[ \t]{0,12}(?i:(?:[,/&+]|(?:et|ou|oder|und|sowie)\b))[ \t]{0,12}(?:" + _NOUN + r"\s*)?"
                   + "(?:" + _MARK + ")?" + _PAD + _CODE)
_BOUND = re.compile(r"(?<=[.!?;])(?:\s+|$)|\n+|"
                    r"[,–—:]\s*(?=(?:veuillez|utilise[rz]|emprunte[rz]|prenez|prendre|se reporter|bitte|nutzen|choisissez)\b)", re.I)
_SHORT = re.compile(r"(?<!\w)#([A-Z]{0,4}\d{1,5}[A-Z]?)\b")
_ANCHOR = re.compile(r"\b(?:lift|elevator)\s*(?:no\.?|number|#)?\s*[A-Z]*\d+\b", re.I)


def _entry(raw, a):
    return canonical(raw) or raw.upper(), a, a + len(raw)


def _context(text, a, b, codes, style):
    parts = _BOUND.split(text[:a])
    tail = _BOUND.split(text[b:], maxsplit=1)
    left = parts[-1].strip()
    if not left and text[:a].rstrip(" \t").endswith("\n") and len(parts) > 1:
        left = parts[-2].strip()[-95:]
    return Mention(tuple(codes), left[-250:], tail[0][:250].strip(),
                   parts[-2][-120:] if len(parts) > 1 else "", tail[-1][:120] if len(tail) > 1 else "", style)


def contextualize(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    if _CJK.search(text):
        spans = []
        for pattern in (_CJK_PREFIX, _CJK_SUFFIX):
            for hit in pattern.finditer(text):
                if any(a < hit.end() and b > hit.start() for a, b in spans):
                    continue
                spans.append(hit.span())
                left = re.split("[。；，、！？\n]", text[:hit.start()])[-1]
                right = re.split("[。；，、！？\n]", text[hit.end():], maxsplit=1)[0]
                yield Mention((_entry(hit[1], hit.start(1)),), left[-100:], right[:100], "", "", "native")
        return
    if not _NATIVE.search(text):
        base = list(layout.contextualize(text))
        yield from base
        # A second, abbreviated asset in an otherwise explicit elevator notice.
        used = {a for m in base for _, a, _ in m.codes}
        for match in _SHORT.finditer(text):
            start = match.start(1)
            if start not in used and _ANCHOR.search(text[max(0, start - 240):match.start()]):
                yield _context(text, match.start(), match.end(), [_entry(match[1], start)], "short")
        return
    end = 0
    for hit in _FIRST.finditer(text):
        if hit.start() < end:
            continue
        codes = [_entry(hit[1], hit.start(1))]
        end = hit.end()
        while more := _MORE.match(text, end):
            codes.append(_entry(more[1], more.start(1)))
            end = more.end()
        yield _context(text, hit.start(), end, codes, "native")


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(c))


# Word classes are input features. Identical classes occur in contrasting
# training contexts. They neither pick a winner nor force a negative.
TERMS = {
    "ride": r"utilis\w*|emprunt\w*|prenez|prendre|privilegi\w*|rejoign\w*|opte\w*|servir|"
            r"benutz\w*|nutz\w*|nehmen|verwenden|ausweich\w*|auszuweichen|erreich\w*|use|take",
    "travel": r"via|passe\w*|dirig\w*|rendez|report\w*|rendre|acced\w*|acces|rejoindre|"
              r"orient\w*|travers\w*|suiv\w*|uber|umweg|gehen|folgen|wechseln|proceed",
    "choice": r"alternativ\w*|remplacement|repli|solution\w*|report|substitution|autre\w*|"
              r"conseill\w*|recommand\w*|detour\w*|itineraire\w*|contourn\w*|possibilite\w*|"
              r"devia\w*|ersatz\w*|stattdessen|benachbart\w*|statt|ander\w*|empfehl\w*|instead",
    "request": r"veuillez|merci|invit\w*|priere|pouvez|pouvoir|possible|conseillons|bitte|konnen|"
               r"kann|sollten|gebeten|fahrer|fahrgaste|kunden|please|can",
    "negative": r"ne|pas|plus|aucun\w*|evit\w*|interdit\w*|sauf|impossible|sans|hors|"
                r"nicht|kein\w*|verboten|ausser|not|avoid|except",
    "down": r"indispon\w*|inaccessib\w*|panne\w*|ferme\w*|defect\w*|arret\w*|interromp\w*|"
            r"interruption|immobilis\w*|inutilis\w*|inoperant\w*|gesperrt|defekt|ausfall\w*|"
            r"stort\w*|ausgefallen|ausser|geschlossen|closed|unavailable",
    "repair": r"maintenance|repar\w*|travaux|renov\w*|entretien|chantier|controle|modernis\w*|"
              r"austausch\w*|erneu\w*|ausgetauscht|wartung\w*|arbeiten|tausch\w*|repairs?",
    "status": r"disponible\w*|fonctionn\w*|remis\w*|retour|service|rouvert\w*|operationnel\w*|"
              r"betriebsbereit|verfugung|wieder|betrieb|restored|operational",
    "exclude": r"a la place de|au lieu de|plutot que|anstelle|ersatz fur|instead of",
    "place": r"proximite|face|pres|devant|derriere|cote|niveau|sortie|entree|quai|situ\w*|"
             r"lage|neben|zugang|bahnsteig|near|beside|exit|platform",
    "other": r"bus|tram\w*|ligne\w*|escalier\w*|escalator\w*|treppe\w*|rolltreppe\w*|"
             r"stairs|route|train|gate|stop|door|entrance",
}
RX = {key: re.compile(r"\b(?:" + expr + r")\b") for key, expr in TERMS.items()}


CJK = {
    "ride": r"使用|搭乘|改乘|乘坐|利用|請改|可搭|乘搭|乗り|お使い|可經|改搭|乘用|搭載",
    "choice": r"替代|代替|其他|另一|改用|迂回|別の",
    "request": r"請|请|建議|ください|お願い",
    "negative": r"勿|不能|禁止|請勿|できない|ないで|不可|無法",
    "down": r"停用|暫停|關閉|故障|休止|停止|暂停|停駛|停運|停止運作",
    "repair": r"維修|修理|工程|工事|整修|更新|檢修",
    "status": r"恢復|正常|再開|運行中",
}


def features(m):
    if m.style not in ("native", "short"):
        return layout.features(m)
    result = {"role:bias": 1.}
    for side, value in (("l", m.left), ("r", m.right)):
        value = fold(value)
        words = re.findall(r"[a-z]+", value)
        near = " ".join(words[-5:] if side == "l" else words[:5])
        for name, rx in RX.items():
            expression = CJK.get(name)
            if rx.search(value) or (expression and re.search(expression, value)):
                result[f"role:{side}:{name}"] = 1.
                if rx.search(near) or (expression and re.search(expression, value[-14:] if side == "l" else value[:14])):
                    result[f"role:{side}:close:{name}"] = 1.
        for term in set(near.split()):
            result[f"role:{side}:word:{term}"] = .4
    return result


def predict(text, weights):
    scores, evidence = {}, {}
    for m in contextualize(text):
        f = features(m)
        score = round(prob(sum(weights.get(k, 0) * f[k] for k in sorted(f))), 8)
        for key, a, b in m.codes:
            if key not in scores or score > scores[key]:
                scores[key] = score
                evidence[key] = [a, b]
    return dict(model=sorted(k for k, p in scores.items() if p >= THRESHOLD),
                scores=scores, evidence=evidence)


def load():
    saved = json.loads(WEIGHTS.read_bytes())
    if saved["threshold"] != THRESHOLD:
        raise ValueError("Check transit reader threshold")
    return {**layout.load(), **saved["weights"]}
