"""Train only the additional journey vocabulary, keeping prior parameters fixed."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import map_reader as reader


def examples():
    # The same fictional map labels occur in service reports and in directions.
    for name in ("エレベーター（F）", "エレベーター(GまたはK)", "エレベーター（08、09）", "3号エレベーター"):
        for frame in ("{}で下の階へ降りてください。", "{}でホームへ上がる。", "{}に乗って地上へ。",
                      "{}で移動してください。", "{}をご利用ください。", "{}で改札へお進みください。",
                      "{}経由でホームへ。", "{}で地下に降り、右に曲がる。", "{}でお越しください。"):
            yield frame.format(name), True
        for frame in ("{}の運転を停止します。", "{}は工事のためご利用いただけません。",
                      "{}の点検工事を予定しています。", "{}の運転再開。", "{}は閉鎖。",
                      "{}は順次休止します。", "{}が故障しています。", "{}は使用不可。"):
            yield frame.format(name), False


def rebuild():
    previous = reader.previous
    w = previous.load()
    rows = list(examples())
    obs = []
    for text, y in rows:
        m, = reader.contextualize(text)
        known = previous.logit(m, w) + sum(w.get(k, 0) * v for k, v in previous.extra(text, m).items())
        names = tuple(sorted(k for k in reader.features(text, m) if k.startswith("map:")))
        if not names or set(names) & w.keys():
            raise ValueError("Check new features")
        obs.append((known, names, y))
    weights = Counter()
    rng = random.Random(490)
    for _ in range(60):
        rng.shuffle(obs)
        for offset, terms, y in obs:
            error = y - previous.base.prob(offset + sum(weights[t] for t in terms))
            for term in terms:
                weights[term] += .11 * (error - .002 * weights[term])
    return dict(training_sha256=hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
                examples=len(rows), threshold=reader.THRESHOLD,
                weights={k: round(v, 8) for k, v in sorted(weights.items())})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    saved = rebuild()
    if args.record:
        with reader.WEIGHTS.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(saved, out, indent=2)
            out.write("\n")
    if json.loads(reader.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Map training changed")
    print(f"Reproduced {len(saved['weights'])} map weights from {saved['examples']} examples")
