"""Local span versus no-answer evidence. Never supplies wording or a travel decision."""
from hashlib import sha256
import math
from pathlib import Path

MODEL = "onnx-community/roberta-base-squad2-ONNX"
REVISION = "6d1aeed784b6386659454d3be72de76fad8b73db"
FILES = {
    "tokenizer.json": (3558642, "2bb1a22cfbe25b8e5a232b7fc4d7fc5073923b45724a5f813b00811bb6620f66"),
    "onnx/model_int8.onnx": (125257626, "b573474247f705a1d0bd21997e690d8b7f8bc4379066fc11498bcdd08f735b6b"),
}


def checked(raw, name):
    size, digest = FILES[name]
    if len(raw) != size or sha256(raw).hexdigest() != digest:
        raise ValueError("Unrecognized answer reader file")
    return raw


def margin(start, end, sequence_ids):
    """Compare the best ordered span of up to 32 context tokens against the null token."""
    if len(start) != len(end) or len(start) != len(sequence_ids):
        raise ValueError("Invalid answer reader output")
    positions = [i for i, sequence in enumerate(sequence_ids) if sequence == 1]
    if not positions or positions[0] == 0 or positions[-1]-positions[0]+1 != len(positions):
        raise ValueError("Missing or broken context")
    if not all(math.isfinite(x) for scores in (start, end) for x in scores):
        raise ValueError("Invalid answer reader logits")
    best = max(start[i] + max(end[i:min(i+32, positions[-1]+1)]) for i in positions)
    return float(best-start[0]-end[0])


class Reader:
    def __init__(self, directory):
        import numpy as np
        import onnxruntime as rt
        from tokenizers import Tokenizer
        self.np = np
        folder = Path(directory) / "answer"
        tokenizer = checked((folder / "tokenizer.json").read_bytes(), "tokenizer.json")
        self.tokenizer = Tokenizer.from_str(tokenizer.decode("utf-8"))
        self.tokenizer.enable_truncation(max_length=512, stride=64, strategy="only_second")
        options = rt.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        graph = checked((folder / "model_int8.onnx").read_bytes(), "onnx/model_int8.onnx")
        self.model = rt.InferenceSession(graph, options, providers=["CPUExecutionProvider"])

    def __call__(self, question, text):
        if not (isinstance(question, str) and isinstance(text, str) and question.strip() and text.strip()
                and len(question) <= 2048 and len(text) <= 8192 and len(self.tokenizer.encode(question).ids) <= 192):
            raise ValueError("Verify long or empty queries manually")
        encoded = self.tokenizer.encode(question, text)
        scores = []
        for window in (encoded, *encoded.overflowing):
            inputs = {"input_ids": [window.ids], "attention_mask": [window.attention_mask]}
            start, end = self.model.run(["start_logits", "end_logits"],
                                        {k: self.np.asarray(v, dtype=self.np.int64) for k, v in inputs.items()})
            scores.append(margin(start[0].tolist(), end[0].tolist(), window.sequence_ids))
        return max(scores)
