"""Fictional group-level training material. Variants remain in the same family."""
LANGUAGES = ("en", "ja", "ko", "zh")
# Each column is a different surface realization of the same kind of instruction.
ROWS = """
direct ride|Take lift 72|7号機に乗車|승강기 14호기 탑승|乘坐5号电梯
direct ride|Use elevator 13|3号機を利用|엘리베이터 6호기 이용|搭乘9號升降機
direct ride|Please use lift 08|8号機をご利用ください|2호기를 이용해 주세요|请使用4号电梯
direct ride|Board the accessible lift|こちらにお乗り下さい|10호기 승차|搭乘客用電梯
substitution ride|Alternative elevator|代替エレベーター|대체 승강기|替代電梯
substitution ride|Use elevator 22 instead|代わりに5号機を利用|대신 7호기 이용|請改搭8號電梯
substitution ride|Alternate lift during work|期間中の代替機|기간 중 대체 엘리베이터|施工期间替代电梯
substitution ride|Passenger alternative|お客さまの代替経路|이용객 대체 승강기|乘客改乘2號電梯
authorised ride|Passengers must use lift 06|来館者は3号機をご利用願います|방문객은 1호기 이용 요망|乘客请搭乘3号电梯
authorised ride|Visitors take lift 9|お客様は4号機を利用|이용객 5호기 탑승|訪客乘坐2號升降機
authorised ride|During repairs take elevator 4|会場利用の際は1号機を利用|작업 중 4호기 탑승|期间使用6号电梯
authorised ride|Use lift 3 with a card|カードで利用|공사 기간 중 7호기 이용 바랍니다|持卡乘坐5号电梯
escorted ride|Use the lift with staff assistance|職員の付き添いで2号機を利用|직원 도움으로 4호기 이용|由員工陪同乘坐6號電梯
escorted ride|Passengers use lift 4 with staff escort|お客さまは職員同伴で利用|고객은 직원 동행 후 탑승|工作人員協助乘客搭乘電梯
down closed|Elevator 15 is offline|5号機は休止|1호기 고장|2号电梯故障
down closed|Lift 6 unavailable|3号機利用停止|6호기 이용 불가|暫停使用8號電梯
down closed|Out of service|故障中|운행 정지|关闭电梯
work closed|Closed during inspection|点検期間中は利用停止|점검 기간 중 운행 중단|檢修期間停用
work closed|Unavailable for maintenance|修理のため停止中|수리로 운행 중지|维修暂停使用
work closed|Elevator closed to passengers|お客様用は休止|승객용 운행 중단|乘客电梯停运
shipping goods|Goods lift|搬入用エレベーター|화물용 승강기|貨梯
shipping goods|Cargo only|荷物専用|물품 반입|貨運專用
shipping goods|Use lift 8 for deliveries|搬入口から9号機を利用|자재 운반에 6호기 이용|搬運物資使用1號電梯
shipping goods|For loading please use lift 4|荷捌きは9号機をご利用ください|화물 반입 시 5호기 이용 바랍니다|请使用货梯
shipping goods|Deliveries use the lift with a card|搬入用カードで利用|작업 중 화물 승강기 이용|持卡使用貨梯
personnel staff|Employees only|職員専用|직원 전용|僅限員工
personnel staff|Contractors take lift 56|作業員は5号機を使用|작업자 2호기 탑승|工作人員使用8號電梯
personnel staff|Technicians must use lift 1|業者は3号機をご利用下さい|관계자는 3호기 이용 요망|员工请乘坐2号电梯
personnel staff|Workers use elevator 3 during work|工事期間中は業者が使用|작업 중 직원 2호기 이용|员工在施工期间使用6号电梯
personnel staff|Staff may board only at the depot|作業員専用|직원 전용|限于员工使用
inventory other|Lift 11|エレベーター6号機|승강기 04호기|7號電梯
inventory other|Lift 6 capacity|積載量|정원|容量
inventory other|Unit under inspection|点検予定|수리 예정|檢修計劃
inventory other|Passenger lift number|お客様用|승객용|乘客电梯
negative other|Do not use lift 4|利用しないでください|사용하지 마세요|請勿使用4號電梯
negative other|Never take elevator 8|使用禁止|이용 금지|不得搭乘9号电梯
negative other|Please avoid lift 8|乗車禁止|탑승 금지|不要乘坐电梯
uncertain other|Should we use this lift?|利用しますか？|이용합니까?|可以使用吗？
uncertain other|An example of an alternative|仮定の代替案|가정: 대체 승강기|例如改搭2號電梯
uncertain other|Lift might be unavailable|もし休止なら|만약 운행 중지|若电梯停用
restoration other|Reopened after being closed|停止中の機器が復旧|운행 정지 후 재개|停用后恢复
restoration other|Lift back in service|運転再開|정상 운행|恢復使用
restoration other|Repaired, now available|復旧済|복구 완료|已修復
"""


# Cross equipment roles with several more formats. Do not rely on one
# exclusive family to teach the model what a worker or a freight lift is.
EXTRA = """
headings ride|Which lift to use|乗車用エレベーター|탑승 엘리베이터|搭乘电梯
headings goods|Loading bay lifts|搬出入エレベーター|물품 반입 엘리베이터|貨運升降機
headings staff|For contractors|作業員用|관계자 전용|工作人員專用
headings closed|Unavailable units|運休中の昇降機|운행 중단 대상|停用設備
headings other|Floor guide|館内案内|안내도|楼层分布
signs ride|Via lift 50|2号機に乗り換え|7호기 이용|改搭5號電梯
signs goods|Deliveries via lift 12|貨物の搬出は4号機を使用|화물은 승강기 이용|裝卸請用貨梯
signs staff|Employees via lift 12|従業員用4号機に乗車|직원 탑승|员工使用
signs closed|Access closed|休止|사용 불가|暫停開放
signs other|Do not board|利用禁止|사용 금지|請勿乘坐
shifts ride|During the night take lift 6|夜間は代替機に乗車|야간 대체 승강기 이용|夜間請搭乘電梯
shifts goods|Parcels after 6 use lift 12|夜間は搬入口の5号機を使用|야간 물품 반입 시 탑승|晚间运货使用货梯
shifts staff|At night only staff take this lift|夜間のみ職員が利用|야간에는 직원 전용|夜間僅限員工使用
shifts closed|Lift offline overnight|夜間運休|야간 운행 정지|夜間停用
shifts other|Evening inspection complete|点検終了|야간 점검 완료|夜间检修完成
works ride|Use the alternate lift during maintenance|点検期間中は代替機をご利用ください|공사 기간 중 대체 승강기 이용|检修期间请改用电梯
works goods|During refit deliveries must use the loading dock|改修中は搬入口を使用願います|공사 중 자재 반입에는 3호기 이용|施工期間請使用貨梯
works staff|Builders should use the east lift|工事業者は東側をご利用ください|공사 관계자는 동쪽 이용 바랍니다|維修員工請使用東側電梯
works closed|Lift offline for inspection|点検中は運転停止|점검 중 운행 중지|检修停用
works other|Repair complete, service resumed|改修完了、運転再開|보수 후 운행 재개|维修后恢复使用
priority ride|Visitors can take this lift with staff assistance|来場者は職員同伴で乗車|방문객은 직원과 동행하여 이용|訪客須由員工陪同使用
priority goods|Use this lift only for goods|荷物専用機をお使い下さい|화물 전용 승강기 사용|仅限货运使用
priority staff|Service elevator reserved for workers|作業員専用機|작업자 전용 엘리베이터|工作人員專用電梯
priority closed|Service lift out of order|機器故障|승강기 고장|電梯故障
priority other|Priority for disabled visitors|車イス優先|휠체어 우선|輪椅優先
dispatch ride|Riders are directed to use the north lift|北側の機器をご利用ください|북쪽 승강기를 이용하십시오|请乘坐北侧电梯
dispatch goods|Please use the lift for shipping|搬出は左の機器をご利用ください|물품은 좌측 승강기를 이용하세요|貨物請搭乘左邊的電梯
dispatch staff|Personnel please use the right lift|職員は右の機器にお乗りください|직원은 우측을 이용해 주세요|員工請搭乘右邊的電梯
dispatch closed|Boarding unavailable|運転停止中|탑승 불가, 운행 중단|暫停搭乘
dispatch other|Avoid using this lift|ご利用は避けてください|탑승하지 마십시오|禁止使用此电梯
"""


def samples(expanded=True):
    for line in (ROWS + (EXTRA if expanded else "")).splitlines():
        if not line.strip():
            continue
        tags, *phrases = line.split("|")
        family, role = tags.split()
        for language, phrase in zip(LANGUAGES, phrases, strict=True):
            yield family, language, phrase, role
