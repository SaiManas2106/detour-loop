"""Purpose, location and multilingual checks. No station or real agency is used."""
def cases():
    # Pattern, passenger IDs, goods IDs, staff IDs, condition, lift location
    patterns = (
        ("Use lift {a} for the transport of infectious waste.", "", "a", "", False, ""),
        ("To move equipment, use elevator {a}.", "", "a", "", False, ""),
        ("Use elevator No. {a} in the main building (near the lab) for transportation of waste liquid.", "", "a", "", False, ""),
        ("Use lift {a} for goods only. Visitors should use lift {b}.", "b", "a", "", False, ""),
        ("For deliveries only, use the lift at exit {a}.", "", "", "", False, ""),
        ("Staff must use lift {a}, passengers should use lift {b}.", "b", "", "a", False, ""),
        ("Only staff may use lift {a}, but passengers can use lift {b}.", "b", "", "a", False, ""),
        ("Authorized personnel only: use lift {a}.", "", "", "a", False, ""),
        ("Use elevator {a} for employees only.", "", "", "a", False, ""),
        ("Lift {a} is reserved for staff.", "", "", "a", False, ""),
        ("Use elevator {a} for deliveries and use elevator {b} for passengers.", "b", "a", "", False, ""),
        ("For parcels use elevator {a} or elevator {b}.", "", "ab", "", False, ""),
        ("Use lift {c} to transport waste.", "", "c", "", False, ""),
        ("Use the lift at platform {a} for deliveries only.", "", "", "", False, ""),
        ("Staff only: use the lift by the east entrance.", "", "", "", False, ""),
        ("Passengers may use the freight elevator {a} with staff assistance.", "a", "", "", True, ""),
        ("Use lift {a} with a staff escort.", "a", "", "", True, ""),
        ("Use lift {a} only with staff.", "a", "", "", True, ""),
        ("Use lift {a}, registration at reception is required.", "a", "", "", True, ""),
        ("Please use lift {d} & {e} to reach 11/F, registration in the lobby is required.", "de", "", "", True, ""),
        ("Use lift {a}. The delivery office is on level {b}.", "a", "", "", False, ""),
        ("Staff will help you use lift {a}.", "a", "", "", None, ""),
        ("Staff recommend that passengers use elevator {a}.", "a", "", "", False, ""),
        ("Passengers may use lift {a} to reach the staff office.", "a", "", "", False, ""),
        ("Please use the lift on the opposite platform {p}.", "", "", "", False, "opposite platform {p}"),
        ("For step-free access, use the lift on the {road} Road side.", "", "", "", True, "{road} Road side"),
        ("Take the lift at the {road} Avenue entrance.", "", "", "", False, "{road} Avenue entrance"),
        ("Disabled passengers should use the lift behind the ticket gates on platforms {a}-{b}.", "", "", "", True, "behind the ticket gates on platforms {a}-{b}"),
        ("Use the lift behind the barriers at platform {p}, then walk to platform {b}.", "", "", "", False, "behind the barriers at platform {p}"),
        ("Do not use the lift on the opposite platform {p}.", "", "", "", False, ""),
        ("Use the lift on the opposite platform. Walk to platform {p}.", "", "", "", False, "opposite platform"),
        ("エレベーター（{a}号機）をご利用ください。", "a", "", "", False, ""),
        ("地下2階から{a}号機（奥側）のエレベーターをご使用ください。", "a", "", "", False, ""),
        ("{a}号機のエレベーターをご利用ください。", "a", "", "", False, ""),
        ("作業員専用のエレベーター（{a}号機）をご利用ください。", "", "", "a", False, ""),
        ("{a}号機のエレベーターを使用しないでください。", "", "", "", False, ""),
        ("{a}号機から{b}号機のエレベーターをご利用ください。", "", "", "", False, ""),
        ("엘리베이터 이용 시 {a}호기 또는 {b}호기를 이용해 주세요.", "ab", "", "", None, ""),
        ("승강기 {a}호기 또는 {b}호기를 이용하시기 바랍니다.", "ab", "", "", False, ""),
        ("직원 전용 엘리베이터 {a}호기를 이용하세요.", "", "", "a", False, ""),
        ("엘리베이터 {a}호기를 이용하지 마세요.", "", "", "", False, ""),
        ("승강기 {a}~{b}호기를 이용해 주세요.", "", "", "", False, ""),
        ("{a}호선 {b}번 출구로 이동하세요.", "", "", "", False, ""),
        ("請使用{a}號電梯。", "a", "", "", False, ""),
        ("請使用員工專用的{a}號電梯。", "", "", "a", False, ""),
        ("请勿使用{a}号电梯。", "", "", "", False, ""),
    )
    for family, (pattern, use, goods, staff, condition, place) in enumerate(patterns, 1):
        for i in range(4):
            args = dict(a=str(3+i), b=str(17+i), c=f"2-0{i+3}", d=f"E{i+3}", e=f"E{17+i}",
                        p=f"{7+i}A", road=("Cherry", "Upper Bay", "Mill", "Short")[i])
            def ids(symbols):
                return sorted(args[k] for k in symbols)
            lead = f"Entrance {chr(65+i)}. " if "{a}" not in pattern and "{b}" not in pattern and "{p}" not in pattern else ""
            yield dict(id=f"u{family:02}-{i}", family=family, text=lead + pattern.format(**args),
                       expected=ids(use), goods=ids(goods), staff=ids(staff), condition=condition,
                       affected=[], available=[], locations=[place.format(**args)] if place else [])
