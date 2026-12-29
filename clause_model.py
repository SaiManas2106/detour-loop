"""Shared semantic features for clauses and aligned columns with a lift group."""
from functools import lru_cache
import json
from math import exp
from pathlib import Path
import re

WEIGHTS = Path(__file__).with_name("data") / "clause-transfer.json"
CLASSES = ("other", "ride", "closed", "goods", "staff")
MIN_SCORE = 0.75
# Match meanings, never literal equipment, station names, URLs or document IDs.
CUES = {
    "action": r"\b(?:use|take|ride|board|via)\b|乗車|お乗り|乗り換え|利用|使用|お使い|搭乗|ご乗車|"
              r"탑승|이용|사용|승차|갈아타|搭乘|改乘|改搭|乘坐|乘搭|請搭|请搭|改用|繞行|换乘|轉乘",
    "request": r"\b(?:please|should|must|kindly|advised|directed)\b|ください|願います|お願い|下さい|"
               r"주세요|십시오|요망|바랍니다|하시기|[請请]|建[議议]|[須须]",
    "substitute": r"\b(?:alternative|alternate|instead|substitute|replacement lift)\b|代替|迂回|振替|代わり|"
                  r"대체|대신|우회|替代|改乘|改搭|改用|備用|备用",
    "access": r"\b(?:passengers?|customers?|visitors?|riders?|public|commuters?)\b|お客|乗客|旅客|来場|来館|"
              r"승객|방문객|이용객|고객|乘客|旅客|訪客|访客|市民",
    "fault": r"\b(?:closed|unavailable|out of (?:service|order)|offline|shut down)\b|"
             r"運転停止|運休|利用停止|停止中|休止|使えません|できません|故障|運行停止|"
             r"(?:운행|사용|이용)\s*(?:정지|중지|중단|불가)|고장|폐쇄|停用|暂停|暫停|[关關][閉闭]|停[駛驶]|停[運运]|無法使用|无法使用",
    "freight": r"\b(?:deliver(?:ies|y)|cargo|freight|goods|troll(?:ey|ies)|loading|parcels?|shipping|"
               r"supplies|materials?|logistics|luggage carts?)\b|荷物|搬[出入]|荷捌|人荷|貨物|荷役|台車|"
               r"화물|물품|자재|하역|반입|搬[運运]|[貨货][運运物梯]|裝卸|装卸|物[資资]",
    "crew": r"\b(?:staff|employees?|workers?|contractors?|builders?|technicians?|personnel)\b|"
            r"職員|業者|作業員|従業員|社員|スタッフ|직원|작업자|근무자|관계자|전용직원|[員员]工|工作人[員员]|[職职][員员]",
    "escort": r"\b(?:escort|assistance|accompanied|ask|contact|assist|help)\b|係員|付き添|同伴|"
              r"도움|동행|안내원|陪同|協助|协助",
    "prohibition": r"\b(?:not|never|avoid|forbidden|prohibited|instead of|rather than)\b|"
                   r"しない|しな[いく]で|禁止|避け|이용하지|사용하지|탑승하지|금지|마세요|勿|不要|不得|切莫|不[建推]議|不建议",
    "return": r"\b(?:resumed|reopened|repaired|restored|back in service|no longer|cancelled|now operating)\b|"
              r"再開|復旧|復旧済|正常運転|재개|정상\s*(?:운행|가동)|복구|恢复|恢復|已修[复復]|重新[開开]放",
    "uncertain": r"\b(?:perhaps|possibly|hypothetical|example|whether|might|would)\b|場合には|もし|仮定|"
                 r"경우에는|만약|가정|如果|假如|假設|例如|可能|若|[?？]",
    "inventory": r"\b(?:capacity|specifications?|inspection|maintenance|installation|diagram|replacing)\b|"
                 r"定員|積載|点検|改修|修理|정원|점검|수리|보수|공사|检修|檢修|容量|維修|维修",
    "gate": r"\b(?:only|if|during|when|while|unless|with (?:a |an )?(?:pass|card)|wheelchair|disabled)\b|"
            r"専用|期間中|利用の際|ご利用の方|場合|車椅子|車イス|カード|기간\s*중|작업\s*중|휠체어|"
            r"持[卡證证]|[輪轮]椅|限[於于]|期[間间]|仅限|僅限",
}
PATTERNS = {name: re.compile(source, re.IGNORECASE) for name, source in CUES.items()}


def features(text):
    active = {name for name, rx in PATTERNS.items() if rx.search(text)}
    return ("bias", *sorted(active))


def probabilities(keys, weights):
    scores = [sum(weights.get(k, {}).get(role, 0.) for k in keys) for role in CLASSES]
    peak = max(scores)
    values = [exp(v - peak) for v in scores]
    total = sum(values)
    return {role: v / total for role, v in zip(CLASSES, values)}


@lru_cache(maxsize=1)
def model():
    data = json.loads(WEIGHTS.read_bytes())
    if data["threshold"] != MIN_SCORE or set(data["weights"]) != {"bias", *CUES}:
        raise ValueError("Unexpected clause model schema")
    return data["weights"]


def classify(keys, weights=None):
    scores = probabilities(keys, model() if weights is None else weights)
    role = max(scores, key=scores.get)
    if scores[role] < MIN_SCORE or "uncertain" in keys:
        return "other"
    if role == "ride":
        if {"prohibition", "fault", "return"} & set(keys):
            return "other"
        if not ({"action", "substitute"} & set(keys)):
            return "other"
    if role == "closed" and ("fault" not in keys or "return" in keys):
        return "other"
    if (role == "goods" and "freight" not in keys) or (role == "staff" and "crew" not in keys):
        return "other"
    return role
