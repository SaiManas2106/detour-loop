"""Reproduce the additional transit-role weights entirely on the CPU."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import transit_reader as reader


def examples():
    # Cross asset families, directions and distractors. No station names or
    # bulletin passages. The same equipment appears on either side of the task.
    fr = (
        ("Veuillez utiliser {}.", "Empruntez {} pour sortir.", "Prendre {} vers le quai.",
         "Vous pouvez prendre {} à proximité de la sortie.", "Nous vous invitons à utiliser {}.",
         "Merci de privilégier {} pendant les travaux.", "Accès par {}.",
         "Pour accéder à la gare, passez par {}.", "Itinéraire alternatif via {}.",
         "Solution de remplacement : {}.", "Alternative : {}.", "Autre possibilité : {}.",
         "Vous pouvez emprunter {}.", "Se reporter sur {}.", "Reportez-vous vers {}.",
         "Dirigez-vous vers {} à côté du tram.", "Accès possible en utilisant {}.",
         "Rendez-vous à {}.", "En attendant, utilisez {} situé en face de la sortie.",
         "Rejoindre {} pour accéder au niveau inférieur.", "{} peut être utilisé à la place.",
         "En remplacement vous pouvez utiliser {}.", "Nous conseillons {}.",
         "La solution proposée est de prendre {}.", "Via {} pour le quai suivant.",
         "Veuillez emprunter {} à la place.", "Privilégier {} pour accéder au train.",
         "Pendant la maintenance veuillez suivre la déviation par {}.",
         "Veuillez vous rendre à {}.", "Pour un accès sans marche, {} est recommandé."),
        ("{} est indisponible.", "Ne pas utiliser {}.", "Prendre la rampe au lieu de {}.",
         "Utiliser un autre accès à la place de {}.", "Prenez les marches plutôt que {}.", "Ne prenez pas {}.",
         "Attention, panne de {}.", "Arrêt pour travaux de {}.", "{} est en panne.",
         "{} est hors service.", "{} est en cours de maintenance.", "Entretien de {}.",
         "Veuillez éviter {}.", "Travaux de remplacement de {}.", "{} en réparation.",
         "{} a été remis en service.", "La borne est à côté de {}.", "Fermeture de {}.",
         "Les escaliers sont situés près de {}.", "Pas d'accès via {}.",
         "{} vers le quai est fermé.", "Impossible de prendre {}.", "{} fonctionne.",
         "{} disponible.", "{} est accessible aux techniciens uniquement.",
         "Pas de solution alternative pour {}.", "Vous ne pouvez pas utiliser {}.",
         "Accès impossible par {}.", "{} est à nouveau opérationnel.",
         "Nous vous informons de la panne de {}.", "{} ne dessert plus la sortie.",
         "Empruntez l'escalier à proximité de {}.", "Remplacement de {} dans le hall.",
         "Indisponibilité de {}.", "Une affiche est placée devant {}.", "{}."))
    de = (
        ("Bitte nutzen Sie {}.", "Als Alternative steht {} zur Verfügung.",
         "Sie können auf {} ausweichen.", "Weichen Sie auf {} aus.",
         "Bitte benutzen Sie {} am Ausgang.", "Nehmen Sie {}.",
         "Fahrgäste werden gebeten, {} zu benutzen.", "Bitte auf {} ausweichen.",
         "Alternativ erreichen Sie den Zug über {}.", "Wir empfehlen {}.",
         "Bitte verwenden Sie {}.", "Nutzen Sie stattdessen {}.",
         "{} kann alternativ genutzt werden.", "Als Ersatz nutzen Sie {}.",
         "Umleitung über {}.", "Benutzen Sie bitte {} bis zum Bahnsteig.",
         "Wechseln Sie zu {}.", "Ausweichmöglichkeit ist {}."),
        ("{} ist außer Betrieb.", "Bitte {} nicht benutzen.", "Der Standort von {}.",
         "{} steht nicht zur Verfügung.", "Störung am {}.", "{} ist defekt.",
         "{} wird erneuert.", "Bauarbeiten am {}.", "Wir tauschen {} aus.",
         "Kein Zugang über {}.", "Arbeiten an {}.", "{} wurde ausgetauscht.",
         "{} ist wieder in Betrieb.", "Die Treppe neben {} ist offen.",
         "Die Lage von {} ist markiert.", "Wir erneuern {} im Sommer.",
         "Wegen Wartung ist {} geschlossen.", "Nicht auf {} ausweichen.",
         "Ersatz für {} ist geplant.", "{}."))
    for pairs, names in [
            (fr, ("l'ascenseur K92", "l’ascenseur n° 05", "l'ascenseur B")),
            (de, ("den Aufzug R9", "den Fahrstuhl 19", "den Lift Nr. PQ 15"))]:
        for label, patterns in zip((True, False), pairs):
            for pattern in patterns:
                for noun in names:
                    yield pattern.format(noun), label
    for label, patterns in (
            (True, ("請改用{}", "請使用{}", "可搭乘{}離站", "改搭{}", "請乘搭{}往月台",
                    "請改乘{}前往大堂", "建議使用其他{}", "{}をご利用ください", "請改用另一部{}",
                    "可經{}前往地面", "請使用替代{}")),
            (False, ("{}暫停服務", "請勿使用{}", "{}正在維修", "因工程關閉{}", "{}停用",
                     "{}已恢復正常服務", "{}故障", "{}更新工事", "不可搭乘{}", "{}停止運作",
                     "請勿乘搭{}", "{}の利用を休止", "使用できない{}", "{}"))):
        for frame in patterns:
            for name in ("5號電梯", "升降機22", "1号エレベーター"):
                yield frame.format(name), label
    for label, patterns in (
            (True, ("Please use #{} instead.", "Take #{} upstairs.", "Proceed to #{}.",
                    "You can use #{} to exit.")),
            (False, ("Use exit #{}.", "Use stop #{}.", "Please take route #{}.", "Please take bus #{}.", "Exit #{} is closed.", "Use door #{}.",
                     "Use gate #{}.", "Route #{} is delayed.", "Stop #{}.", "Avoid #{}."))):
        for pattern in patterns:
            for name in ("25", "97", "02"):
                yield "Elevator 50 is down. " + pattern.format(name), label


def rebuild():
    rows = list(examples())
    samples = []
    counts = Counter()
    for text, y in rows:
        before = len(samples)
        for item in reader.contextualize(text):
            if item.style not in ("short", "native"):
                continue
            f = reader.features(item)
            samples.append((int(y), f))
            counts.update(f.keys())
        if len(samples) != before + 1:
            raise ValueError(f"Expected a single training target in {text!r}")
    samples = [(y, [(k, f[k]) for k in sorted(f) if counts[k] >= 3]) for y, f in samples]
    weights = Counter()
    rng = random.Random(490)
    for epoch in range(42):
        rng.shuffle(samples)
        for y, f in samples:
            error = y - reader.prob(sum(weights[k]*v for k, v in f))
            for k, v in f:
                weights[k] += .07 * (error*v - .002*weights[k])
    if not samples or weights.keys() & reader.layout.load().keys():
        raise ValueError("Check isolated features")
    return dict(training_sha256=hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
                examples=len(rows), observations=len(samples), threshold=reader.THRESHOLD,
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
        raise ValueError("Check transit training records and weights")
    print(f"Reproduced {len(saved['weights'])} additional weights from {saved['observations']} observations")
