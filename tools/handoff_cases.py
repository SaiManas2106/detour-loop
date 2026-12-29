"""Authored controls for audience, boundaries and transfer between lifts."""

# Within each column the same digits change roles. Rotations are related cases.
SCRIPTS = {
    "en": ("Deliveries only:", "Employees only:", "Passengers:", "With staff assistance:",
           "Take lift {a}.", "Then transfer to elevator {b}.", "Take lifts {a} and {b}.",
           "Do not use lift {a}.", "Use lift {a} only with a pass.", "Lift {a} is out of service."),
    "ja": ("搬入用:", "職員専用:", "お客様:", "職員の付き添いで:",
           "エレベーター{a}号機をご利用ください。", "次にエレベーター{b}号機に乗り換えてください。",
           "エレベーター{a}・{b}号機にご乗車ください。", "エレベーター{a}号機を使用しないでください。",
           "カードが必要な場合はエレベーター{a}号機をご利用ください。", "エレベーター{a}号機は休止中。"),
    "ko": ("화물 반입:", "직원 전용:", "승객:", "직원 동행 시:",
           "엘리베이터 {a}호기 탑승", "이후 {b}호기 엘리베이터 탑승",
           "{a} · {b}호기 승강기 탑승", "엘리베이터 {a}호기 탑승 금지",
           "출입증 소지자만 {a}호기 엘리베이터 탑승", "엘리베이터 {a}호기 운행 중단"),
    "zh": ("貨物搬運:", "員工專用:", "乘客:", "由員工陪同:",
           "請搭乘{a}號電梯。", "再轉乘{b}號電梯。", "請搭乘{a}號或{b}號電梯。",
           "請勿搭乘{a}號電梯。", "持卡請搭乘{a}號電梯。", "{a}號電梯暫停使用。"),
}


def cases():
    for lang, words in SCRIPTS.items():
        cargo, staff, riders, escort, first, second, both, no, badge, down = words
        for j, (a, b) in enumerate((("08", "52"), ("31", "09"), ("57", "16"))):
            other = first.replace("{a}", "{b}")
            for name, lines, use, goods, crew, closed, limited in (
                ("cargo", (cargo, first, second), "", "ab", "", "", False),
                ("staff", (staff, first, second), "", "", "ab", "", False),
                ("public", (riders, first, second), "ab", "", "", "", False),
                ("switch", (cargo, first, riders, other), "b", "a", "", "", False),
                ("blank", (staff, first, "", other), "b", "", "a", "", False),
                ("escort", (escort, first), "a", "", "", "", True),
                ("list", (riders, both), "ab", "", "", "", False),
                ("stop", (riders, no), "", "", "", "", False),
                ("permit", (riders, badge), "a", "", "", "", True),
                ("closure", (down, riders, other), "b", "", "", "a", False),
                ("same", (staff, first, riders, first), "a", "", "a", "", False),
                ("inverse", (riders, first, cargo, other), "a", "b", "", "", False),
            ):
                def ids(keys):
                    return sorted(dict(a=a, b=b)[k] for k in keys)

                yield dict(id=f"{lang}-{name}-{j}", family=name,
                           text="\n".join(lines).format(a=a, b=b),
                           expected=ids(use), goods=ids(goods), staff=ids(crew), affected=ids(closed),
                           condition=limited, available=[], locations=[])
