"""Rotations within each authored pattern are regression checks only."""


def cases():
    # Text, passenger, freight, affected, condition, exact location, staff.
    patterns = [
        ("搬入用エレベーター（F-{a}号機）を使用してください。", "", "f", "", False, "", ""),
        ("荷物用エレベーター{a}・{b}号機をご利用ください。", "", "ab", "", False, "", ""),
        ("台車で荷物を運ぶ場合、{a}号機をご利用ください。", "", "a", "", False, "", ""),
        ("貨物用エレベーター{a}～{b}号機をご利用ください。", "", "", "", False, "", ""),
        ("荷物用エレベーター{a}号機をご利用ください。\nUse lift {b}.", "b", "a", "", False, "", ""),
        ("エレベーター{a}・{b}号機の改修工事を行います。", "", "", "", False, "", ""),
        ("エレベーター\n{a}、{b}号機が使用できません。", "", "", "ab", False, "", ""),
        ("エレベーター\n{a}号機が使用できます。", "", "", "", False, "", ""),
        ("{a}階の面会の方はもう一台のエレベーターをご利用ください。", "", "", "", True, "", ""),
        ("Workers must use the service lifts, lift {a} and lift {b}.", "", "", "", False, "", "ab"),
        ("Contractors may only use service elevator {a}. Passengers should use lift {c}.", "c", "", "", False, "", "a"),
        ("Visitors should use the lift in the foyer ({place} wing).", "", "", "", False, "foyer ({place} wing)", ""),
        ("Take the lift in the main lobby (near gate {a}).", "", "", "", False, "main lobby", ""),
        ("If you require access, use lift {a} (L{a}) in the {place} Block.", "a", "", "", True, "{place} Block", ""),
        ("Use lift {b} in the {place} Wing.", "b", "", "", False, "{place} Wing", ""),
        ("Do not use lift {a} in the {place} Wing.", "", "", "", False, "", ""),
        ("Goods lifts at {place} must be booked in advance for deliveries.", "", "", "", True, "", ""),
        ("Lift {a} (L{a}) will be replaced. The lift will be out of service.", "", "", "a", False, "", ""),
        ("This lift will be replaced. Lift {b} remains in service.", "", "", "", False, "", ""),
        ("暂停使用{a}号电梯，旅客请乘坐{b}、{c}号电梯。", "bc", "", "a", False, "", ""),
        ("关闭{a}-{b}号电梯，请改乘{c}号电梯。", "c", "", "", False, "", ""),
        ("如果关闭{a}号电梯，请乘坐{b}、{c}号电梯。", "", "", "", False, "", ""),
        ("请勿乘坐{a}号直梯。", "", "", "", False, "", ""),
        ("请搭乘{a}号扶梯或{b}号直梯。", "b", "", "", False, "", ""),
        ("请搭乘{a}号扶梯。", "", "", "", False, "", ""),
        ("운행정지 대상: 승강기 {a}호기\n정지 기간 중 승강기 {b}호기를 이용해 주세요.", "b", "", "a", True, "", ""),
        ("승강기 {a}호기를 이용하지 마십시오.", "", "", "", False, "", ""),
        ("승강기 {a}호기를 이용해 주세요.", "a", "", "", False, "", ""),
        ("공사 기간 중 엘리베이터 {a} 호기 및 계단을 이용하시기 바랍니다.", "a", "", "", True, "", ""),
        ("정지대상: 계단 {a}호기", "", "", "", False, "", ""),
    ]
    for family, (text, use, freight, down, limited, site, worker) in enumerate(patterns, 1):
        for j, values in enumerate((("21", "03", "9", "North"), ("07", "8", "23", "Oak"),
                                    ("4", "11", "15", "Blue"), ("89", "63", "47", "South"))):
            fields = dict(zip(("a", "b", "c", "place"), values))
            fields["f"] = "F" + fields["a"]

            def codes(keys):
                return sorted(fields[x] for x in keys)

            yield dict(id=f"role-{family}-{j}", family=family, text=text.format(**fields),
                       expected=codes(use), affected=codes(down), staff=codes(worker), goods=codes(freight),
                       locations=[site.format(**fields)] if site else [], condition=limited, available=[])
