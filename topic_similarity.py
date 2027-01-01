"""Local topic similarity. A close match by itself never establishes that an answer is sufficient."""
from pathlib import Path
import math
from hashlib import sha256

MODEL = "BAAI/bge-small-en-v1.5"
REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
FILES = {
    "tokenizer.json": (711396, "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"),
    "onnx/model.onnx": (133093490, "828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35"),
}


def checked(raw, name):
    size, digest = FILES[name]
    if len(raw) != size or sha256(raw).hexdigest() != digest:
        raise ValueError("Check local embedding files")
    return raw


class Topics:
    def __init__(self, directory):
        import numpy as np
        import onnxruntime as rt
        from tokenizers import Tokenizer
        self.np = np
        folder = Path(directory) / "dense"
        data = checked((folder / "tokenizer.json").read_bytes(), "tokenizer.json")
        self.tokenizer = Tokenizer.from_str(data.decode("utf-8"))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(max_length=512, stride=64)
        options = rt.SessionOptions()
        options.intra_op_num_threads = 3
        options.inter_op_num_threads = 1
        raw = checked((folder / "model.onnx").read_bytes(), "onnx/model.onnx")
        self.net = rt.InferenceSession(raw, options, providers=["CPUExecutionProvider"])
        self.names = [i.name for i in self.net.get_inputs()]

    def encode(self, text):
        if not isinstance(text, str) or not text.strip() or len(text) > 8192:
            raise ValueError("Check passage length")
        batch = self.tokenizer.encode(text)
        return [self.vector(item.ids) for item in (batch, *batch.overflowing)]

    def vector(self, ids):
        if not (3 <= len(ids) <= 512):
            raise ValueError("Review long passages manually")
        features = {"input_ids": [ids], "attention_mask": [[1]*len(ids)], "token_type_ids": [[0]*len(ids)]}
        a = self.net.run(None, {k: features[k] for k in self.names})[0][0, 0]
        norm = self.np.linalg.norm(a)
        if not math.isfinite(norm) or norm <= 0:
            raise ValueError("Invalid topic vector")
        return a / norm

    def scores(self, question, lines):
        q = self.encode("Represent this sentence for searching relevant passages: " + question)
        if len(q) != 1:
            raise ValueError("Check question length")
        return {k: round(max(float(q[0] @ v) for v in self.encode(t)), 5) for k, t in lines.items()}
