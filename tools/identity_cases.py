"""Fixed variations of invented templates. No historical text or expected scores."""
from string import ascii_uppercase


def cases():
    for index, key in enumerate(ascii_uppercase):
        other = ascii_uppercase[(index + 9) % 26]
        wide = chr(ord(key) + 0xFEE0)
        own = f"{index+1:03d}"
        alt = f"{101+index*7:03d}"
        row = index + 4
        # Rotate both sides. A reader memorizing a single frequent ID cannot pass.
        for family, text, good, down in [
            ("garage", f"Elevator {own} is down for maintenance. Use elevator {alt} on level {row}.",
             [alt], [own]),
            ("reverse", f"Elevator {alt} is down. Please use elevator {own} to reach track {row}.",
             [own], [alt]),
            ("letters", f"{other}エレベーターは廃止となりました。{row}階へは{wide}エレベーターをご利用ください。",
             [key], [other]),
            ("caption", f"エレベーター【図：エレベーター{wide}】で地下{row}階へ下りてください。", [key], []),
            ("two directions", f"Siirry laiturille {row} {key}-hissillä tai {other}-hissillä.",
             sorted([key, other]), []),
            ("exit", f"出口{key}エレベーターをご利用ください。", [], []),
            ("negative", f"Laiturille {row} ei pääse {key}-hissillä.", [], []),
            ("corridor", f"Elevator {own} is down the hall near room {alt}.", [], []),
        ]:
            yield dict(id=f"{family}-{key}", family=family, text=text, expected=good, affected=down)
