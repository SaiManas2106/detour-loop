"""Rebuild the four-way local classifier using authored predicate contrasts only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lift_relations as rel


def examples():
    # The slot is a span of equipment IDs or a place. The model sees neither
    # its identity nor its shape, length or order. A whole bank gets one role.
    frames = {
        "instruction": [
            "Please take @ to the concourse", "Use @", "Visitors can use @ instead",
            "Please use the @ by the exit", "Passengers should ride @ to level 5",
            "Utilisez les @", "Nehmen Sie den @", "Ta @", "請改搭@", "请使用@",
            "@をご利用ください", "@をご利用いただけます", "@で上の階までお越しください",
            "@를 이용하시기 바랍니다", "@로 이동하세요", "Please use @ for passenger access",
        ],
        "offer": [
            "@ is available for passengers", "The @ are both in service for public use",
            "@ is open to customers", "@ will be available for use by the public",
            "@ remains operational for visitors", "@ available as an alternative",
            "@ available to all passengers", "@ is available with service to platforms",
        ],
        "closure": [
            "@ is closed", "@ will be unavailable", "@ out of service", "@ is not working",
            "@ will be shut down", "@ is not in service", "Closed: @", "Out of service @",
            "@ sera hors service", "@ bleibt außer Betrieb", "@ fuori servizio",
            "@が使用できません", "@が故障しています", "@は停止中", "@를 운행 중지",
            "運転停止: @", "보수 승강기: @", "Staff @ is closed", "@ not available",
        ],
        "other": [
            "@", "The @ exists", "@ is back in service", "@ is available", "@ in service",
            "@ is open", "The @ is being inspected", "@ for passengers", "Find @ on the map",
            "Do not take @", "Never use @", "Do not use the @ for passengers",
            "Please use @ for freight", "Crew should use @", "Contractors must use @",
            "@ is open for staff", "@ is not for public use", "@ is available to staff only",
            "If @ is closed", "@ is not closed", "@ is no longer out of service",
            "The @ entrance is closed", "The @ gate is out of service", "When @ is unavailable",
            "Is @ closed?", "@ was out of service", "@ was available for public use",
            "Do you use @?", "If possible, take @", "Use @ only if necessary",
            "@ is available only for passengers with a permit", "Use @ when open",
            "Staff, please take the @", "業務用@をご利用ください", "@を使用しないでください",
            "請勿使用@", "職員は@をご利用ください", "Use @ instead of the stairs if open",
        ],
    }
    for role, samples in frames.items():
        for sample in samples:
            left, right = sample.split("@")
            yield role, sorted(rel.signals(left, right))
            if role in ("instruction", "offer"):
                yield "other", sorted(rel.signals(left, right, True))


def fit():
    rows = list(examples())
    features = sorted({f for _, x in rows for f in x})
    weights = [{key: 0. for key in features} for role in rel.ROLES]
    # Full-batch L2 regularized multinomial logistic regression. No external
    # numerical package, randomness, test input or downloaded model required.
    hist = Counter((rel.ROLES.index(y), tuple(x)) for y, x in rows)
    for step in range(1200):
        deriv = [{k: -0.015*v for k, v in w.items()} for w in weights]
        for (target, x), count in hist.items():
            for i, prob in enumerate(rel.scores(x, weights)):
                err = count * ((target == i) - prob)
                for key in x:
                    deriv[i][key] += err
        for w, d in zip(weights, deriv):
            for k in features:
                w[k] += 0.045*d[k]
    return dict(roles=list(rel.ROLES), rows=len(rows), patterns=len(hist),
                training_sha256=hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest(),
                weights=[{k: round(v, 7) for k, v in w.items()} for w in weights])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    saved = fit()
    if args.record:
        rel.WEIGHTS.write_text(json.dumps(saved, indent=2)+"\n", encoding="utf-8", newline="\n")
    if json.loads(rel.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Unexpected local role model")
    print(saved["rows"], "authored training contrasts,", saved["patterns"], "distinct labeled feature vectors")
