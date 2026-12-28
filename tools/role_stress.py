"""Fictional role reversals and identifier swaps. Never score as operator data."""
import unicodedata


def cases():
    # Keep every family distinct. Within each family swap the asset roles
    # and change typography without changing what the reader should extract.
    for a, b in [("6", "3"), ("07", "42"), ("２", "８"), ("A8", "J7"), ("９６","２１")]:
        for old, new in ((a,b), (b,a)):
            good = [unicodedata.normalize("NFKC", new)]
            yield "detour", f"エレベーター{old}号機は点検中です。エレベーター{new}号機をご利用ください。", good
            yield "path", f"エレベーター{new}で地上へお進みください。", good
            yield "timetable", f"点検期間\nエレベーター{old}号機（中央改札）\n5月2日から6月8日", []
            yield "directions after schedule", f"運転停止期間\nエレベーター{old}号機\n代わりにエレベーター{new}をご利用ください。", good
            yield "prohibition", f"エレベーター{old}号機を使用しないでください。", []
            yield "status", f"エレベーター{old}号機：現在使用可能", []
            if old.isdecimal():
                yield "count", f"エレベーター（{old}基）交換のお知らせ", []
                yield "count and detour", f"エレベーター{old}基を休止。エレベーター{new}をご利用ください。", good
    for a, b in (("4","8"),("51","28"),("K7","B5")):
        for old, new in ((a,b),(b,a)):
            yield "English", f"Lift {old} is closed. Use lift {new}.", [new]
            yield "French", f"Ascenseur {old} hors service. Utilisez l'ascenseur {new}.", [new]
            yield "German", f"Aufzug {old} außer Betrieb. Bitte nutzen Sie den Aufzug {new}.", [new]
    for location in ("東口", "西口", "北通路", "南改札"):
        for key in ("①","③","⑤","⑧"):
            yield "circled asset", f"{location}エレベーター{key}をご利用ください。", [str(unicodedata.digit(key))]
            yield "list position", f"{key}{location}エレベーターの運転を休止します。", []
