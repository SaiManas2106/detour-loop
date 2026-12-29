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


def samples():
    for line in ROWS.strip().splitlines():
        tags, *phrases = line.split("|")
        family, role = tags.split()
        for language, phrase in zip(LANGUAGES, phrases, strict=True):
            yield family, language, phrase, role
