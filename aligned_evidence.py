"""Independent evidence features from a frozen local encoder and passage readers."""
import math
import re

from complete_answer import decide, mismatch
from passage_support import Decision, applicable, linear
from sentence_witness import STOP, anchors
from topic_similarity import Topics


class Alignment(Topics):
    """Align the question's content words to a passage without retrieval rank or other answers."""
    def _encode(self, text):
        if not isinstance(text, str) or not text.strip() or len(text) > 8192:
            raise ValueError("Check passage text")
        first = self.tokenizer.encode(text)
        for item in (first, *first.overflowing):
            ids = item.ids
            features = {"input_ids": [ids], "attention_mask": [[1]*len(ids)], "token_type_ids": [[0]*len(ids)]}
            vecs = self.net.run(None, {k: features[k] for k in self.names})[0][0]
            unit = vecs / self.np.maximum(self.np.linalg.norm(vecs, axis=1, keepdims=True), 1e-8)
            # Ignore function words and punctuation. Merge pieces of each original word.
            by_word = {}
            for i, index in enumerate(item.word_ids):
                if index is not None:
                    by_word.setdefault(index, []).append(i)
            words = []
            for group in by_word.values():
                start, end = item.offsets[group[0]][0], item.offsets[group[-1]][1]
                word = text[start:end].lower()
                if word not in STOP and any(c.isalnum() for c in word):
                    value = vecs[group].mean(axis=0)
                    words.append(value / max(self.np.linalg.norm(value), 1e-8))
            yield unit[0], self.np.stack(words) if words else unit[:1]

    def read(self, question, texts):
        np = self.np
        query = list(self._encode(question))
        if len(query) != 1:
            raise ValueError("Check question length")
        q, terms = query[0]
        results = []
        for passage in texts:
            windows = list(self._encode(passage))
            dense = max(float(q @ v) for v, _ in windows)
            # Take the best match per question term across all windows, including short replies.
            scores = np.maximum.reduce([(terms @ words.T).max(axis=1) for _, words in windows])
            values = [dense, float(scores.mean()), float(scores.min()), float(scores.max())]
            if not all(math.isfinite(x) for x in values):
                raise ValueError("Invalid alignment")
            results.append([round(x, 5) for x in values])
        return results


# Reproduce with tools/fit_alignment.py. Scores are uncalibrated.
WEIGHTS = (0.72931274, 1.02443945, 0.47591347, 0.77675359, 0.10963389, 0.8176772, 0.17723887, 0.43787981,
           -0.44946567, -1.03799819, -0.71078355, -0.440277, 0.55781308, 0.08532017, -0.05138528,
           -0.12349058, -0.02849933, -0.20830003)
FEATURES = ("bias", "question", "relevance", "span", "passage", "sentence", "mean_alignment",
            "weakest_alignment", "strongest_alignment", "anchor_share", "binary", "reply",
            "binary_reply", "number", "condition", "negation", "explanation", "specificity")


def features(q, passage, pair, margin, check, alignment):
    """Use one question and one passage. No company, source order, retrieval rank or URL features."""
    dense, average, low, high = alignment
    a, b = pair
    z = [a/2, b/6, margin/5, check/3, (dense-.65)*8,
         (average-.5)*6, (low-.4)*6, (high-.6)*6]
    if not all(math.isfinite(x) for x in z):
        raise ValueError("Invalid signal")
    terms = anchors(q)
    share = len(terms & anchors(passage)) / max(1, len(terms))
    binary = bool(re.match(r"\s*(?:am|are|can|could|does|do|did|has|have|is|may|should|will|would|must)\b", q, re.I))
    reply = bool(re.match(r"\s*(?:yes|no|certainly|of course|absolutely|unfortunately)\b", passage, re.I))

    def cue(pattern):
        return bool(re.search(r"\b(?:"+pattern+r")\b", passage, re.I))

    return [1, *(round(max(-3., min(3., x)), 5) for x in z), round(share, 5),
            int(binary), int(reply), int(binary and reply), int(cue(r"\d+")),
            int(cue("if|unless|must|required|provided|subject to|except|depends|only")),
            int(cue("not|cannot|no|never|prohibited|unable")),
            int(cue("because|due to|as a result|so that|which means")),
            round(min(3.,len(terms)/3), 5)]


def assess(question, lines, signals, labels, alignments):
    """The independent score for any one candidate never depends on which other lines remain."""
    if len(lines) < 2 or set(lines) != set(alignments) or any(set(x) != set(lines) for x in signals):
        raise ValueError("Check current evidence")
    old = decide(question, lines, signals, labels)[1]
    scores, margins, checks, _ = signals
    values = {k: linear(features(question, text, scores[k], margins[k], checks[k], alignments[k]),
                        WEIGHTS) for k, text in lines.items()}
    new = old
    if old.line is not None:
        k = old.line
        # A low score alone cannot veto a reply. Require independent disagreement and
        # low overlap with the requested subject, so terse indirect answers can survive.
        terms = anchors(question)
        missing = len(terms) > 0 and 2*len(terms & anchors(lines[k])) <= len(terms)
        if values[k] <= -math.log(3) and labels[k] == "unrelated" and missing:
            new = Decision("abstain", basis="check_subject")
    elif old.status == "abstain":
        # The text must pass the original applicability and requested value checks.
        eligible = [k for k, value in values.items() if value >= math.log(2)
                    and labels[k] != "unrelated" and applicable(question, lines[k])
                    and not mismatch(question, lines[k])]
        if len(eligible) == 1:
            new = Decision("inspect", eligible[0], "aligned_support")
    return old, new, values
