"""Change one decision at a time without changing the pool of equipment IDs."""
from itertools import permutations

HEADINGS = {
    "en": ("Closed lift", "Alternative lift", "Freight lift", "Date"),
    "ja": ("運休エレベーター", "代替エレベーター", "搬入用エレベーター", "日付"),
    "ko": ("운행 중단 승강기", "대체 승강기", "화물 승강기", "기간"),
    "zh": ("停用電梯", "替代電梯", "貨運電梯", "日期"),
}


def cases():
    for lang, labels in HEADINGS.items():
        for j, units in enumerate((("05", "18", "6"), ("B09", "Z8", "J91"))):
            for order in permutations(range(4)):
                # Pair the same literal row with different headings. Correct
                # labels follow semantic columns, never fixed positions.
                columns = [i for i in order if i != 3]
                heading = " | ".join(labels[index] for index in order)
                actual = dict(zip(columns, units, strict=True))
                cells = " | ".join("09:15" if key == 3 else actual[key] for key in order)
                name = "".join(str(i) for i in order)
                yield dict(id=f"columns-{lang}-{j}-{name}", family=lang, text=heading + "\n" + cells,
                           expected=[actual[1]], affected=[actual[0]], goods=[actual[2]], staff=[],
                           condition=True, locations=[], available=[])
