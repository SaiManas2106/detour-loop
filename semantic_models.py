"""Pinned CPU question and passage scorers. No remote code, credentials or automatic downloads."""
from hashlib import sha256
import math
from pathlib import Path

TOKEN = (711396, "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66")
MODELS = {
    "qnli": ("cross-encoder/qnli-electra-base", "c7dea87c98b2269a935686c31336e97e837cbbeb", {
        "tokenizer.json": TOKEN,
        "onnx/model_quint8_avx2.onnx": (110780501, "06b08fd2c1eaca66567ce68a9086f40e8784f5bc77de113ac90aa89e24f0ea16"),
    }),
    "mini": ("cross-encoder/ms-marco-MiniLM-L6-v2", "233902d25c440f23af6f7d6e94d2946bac0bee0a", {
        "tokenizer.json": TOKEN,
        "onnx/model.onnx": (91011230, "5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a"),
    }),
}


def checked_file(raw, model, name):
    size, expected = MODELS[model][2][name]
    if len(raw) != size or sha256(raw).hexdigest() != expected:
        raise ValueError("Wrong pinned verifier file: " + name)
    return raw


class LocalModel:
    """One pair per inference. Dynamic quantization can depend on other examples in a batch."""
    def __init__(self, path, model):
        import numpy as np
        import onnxruntime as rt
        from tokenizers import Tokenizer
        self.np = np
        path = Path(path) / model
        graph_name = next(f for f in MODELS[model][2] if f.endswith('.onnx'))
        # Pass verified bytes directly. Keep the model loader independent of remote configuration.
        tok = checked_file((path / "tokenizer.json").read_bytes(), model, "tokenizer.json")
        self.tokenizer = Tokenizer.from_str(tok.decode("utf-8"))
        self.tokenizer.enable_truncation(max_length=512, stride=64, strategy="only_second")
        options = rt.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        graph = checked_file((path / Path(graph_name).name).read_bytes(), model, graph_name)
        self.model = rt.InferenceSession(graph, options, providers=["CPUExecutionProvider"])

    def __call__(self, question, text):
        if not isinstance(question, str) or not isinstance(text, str) or not question.strip() or not text.strip():
            raise ValueError("The question and source must both contain text")
        if len(question) > 2048 or len(text) > 8192 or len(self.tokenizer.encode(question).ids) > 192:
            raise ValueError("Review long questions and sources manually")
        pair = self.tokenizer.encode(question, text)
        scores = []
        for encoded in [pair, *pair.overflowing]:
            inputs = {"input_ids": encoded.ids, "attention_mask": encoded.attention_mask,
                      "token_type_ids": encoded.type_ids}
            batch = {i.name: self.np.asarray([inputs[i.name]], dtype=self.np.int64) for i in self.model.get_inputs()}
            value = float(self.model.run(None, batch)[0].item())
            if not math.isfinite(value):
                raise ValueError("No usable semantic score")
            scores.append(value)
        return max(scores)
