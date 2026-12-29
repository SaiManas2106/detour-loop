"""Authored controls for table boundaries, access rules, direction and location."""


def cases():
    # Text, passenger, freight, affected, condition, exact location, staff.
    patterns = [
        ("荷物用エレベーター案内\n{a}号機 | {b}号機\n乗用エレベーター\n{c}号機", "", "ab", "", False, "", ""),
        ("搬入用エレベーター\n積載量 3トン 2台\n{a}号機（幅2.2m）1階～3階\n{b}号機（奥行3.0m）", "", "ab", "", False, "", ""),
        ("貨物用エレベーター\n{a}号機・{b}号機\n\n{c}号機", "", "ab", "", False, "", ""),
        ("職員専用エレベーター\n{a}号機　| {b}号機\n\nUse lift {c}.", "c", "", "", False, "", "ab"),
        ("乗用エレベーター\n{a}号機 | {b}号機", "", "", "", False, "", ""),
        ("荷物用エレベーター\n{a}～{b}号機\n\nUse lift {c}.", "c", "", "", False, "", ""),
        ("Freight elevators\nLift {a} | Lift {b}\nPassenger lifts\nUse lift {c}.", "c", "ab", "", False, "", ""),
        ("Staff only lifts\nLift {a} | Lift {b}\nVisitors should use lift {c}.", "c", "", "", False, "", "ab"),
        ("Freight lifts\nCapacity 400 kg\nUse lift {a} with staff assistance.", "a", "", "", True, "", ""),
        ("Elevator {a} is for staff use only. Visitors must obtain a pass to use the lift.", "", "", "", True, "", "a"),
        ("To use the elevator, you must present a valid pass. Use elevator {a}.", "a", "", "", True, "", ""),
        ("Use lift {a} with a valid access card.", "a", "", "", True, "", ""),
        ("Use lift {a}. You do not need an access card.", "a", "", "", False, "", ""),
        ("If you park on level {a}, you will find the lifts. Take lift {b} or {c} up.", "bc", "", "", True, "", ""),
        ("If you park at exit {a}, follow the signs. The cafe is open. Take lift {b}.", "b", "", "", False, "", ""),
        ("Use the lift in the lobby and walk to gate {a}.", "", "", "", False, "lobby", ""),
        ("Take the elevator in the main {place} building (near exit {a}).", "", "", "", False, "main {place} building", ""),
        ("Do not use the lift in the {place} building near exit {a}.", "", "", "", False, "", ""),
        ("There is no lift in the lobby at gate {a}.", "", "", "", False, "", ""),
        ("If you need level access, use the lift in the {place} hall near bay {a}.", "", "", "", True, "{place} hall", ""),
        ("Binario {a}: utilizzare l'ascensore lato via {place}.", "", "", "", False, "lato via {place}", ""),
        ("Non utilizzare l'ascensore lato via {place} al binario {a}.", "", "", "", False, "", ""),
        ("Utilizzare ascensore lato piazza {place} e proseguire al binario {a}.", "", "", "", False, "lato piazza {place}", ""),
        ("{a}號電梯設有刷卡機，須持門禁卡感應後方可啟動。", "", "", "", True, "", ""),
        ("{a}號電梯限持卡者使用。", "", "", "", True, "", ""),
        ("{a}號電梯由管理員管控，上午 8 時至 10 時開放。", "", "", "", True, "", ""),
        ("자가용 이용 시 {a}층에 주차 후 {b}호기 승강기 이용 필요", "b", "", "", True, "", ""),
        ("{a}층 입구에서 {b}호기 승강기 이용 필요", "b", "", "", False, "", ""),
        ("建議搭乘{a},{b},{c}號電梯", "abc", "", "", False, "", ""),
        ("請搭乘西側大廳 {a}、{b} 號電梯至二樓。", "ab", "", "", False, "", ""),
        ("不建議搭乘{a},{b},{c}號電梯。", "", "", "", False, "", ""),
        ("请勿搭乘{a}、{b}号电梯。", "", "", "", False, "", ""),
        ("建議搭乘{a}～{b}號電梯。", "", "", "", False, "", ""),
        ("若停電，建議搭乘{a},{b}號電梯。", "", "", "", False, "", ""),
        ("故障したエレベーター　{a}号機 （地上2階）", "", "", "a", False, "", ""),
        ("故障したエレベーターはありません。{a}号機は通常運転です。", "", "", "", False, "", ""),
        ("故障したエレベーター　{a}号機\n{b}号機のエレベーターをご利用ください。", "b", "", "a", False, "", ""),
    ]
    for family, (text, use, freight, down, limited, site, worker) in enumerate(patterns, 1):
        for j, values in enumerate((("06", "23", "18", "Atlas"), ("41", "7", "08", "Civic"),
                                    ("2", "11", "5", "River"), ("32", "61", "76", "Easton"))):
            fields = dict(zip(("a", "b", "c", "place"), values))
            def codes(keys):
                return sorted(fields[x] for x in keys)
            yield dict(id=f"layout-{family}-{j}", family=family, text=text.format(**fields),
                       expected=codes(use), affected=codes(down), staff=codes(worker), goods=codes(freight),
                       locations=[site.format(**fields)] if site else [], condition=limited, available=[])
