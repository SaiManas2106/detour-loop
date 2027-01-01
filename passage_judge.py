"""CPU-only question and passage verifier. No online inference or generated text."""
from hashlib import sha256
import math
from pathlib import Path

MODEL = "thomasht86/Qwen3-Reranker-0.6B-int8-ONNX"
REVISION = "c458493cc1e1afd84c5c27d22b38c236276fba2d"
FILES = {
    "tokenizer.json": (11422776, "9aa803b36beaf43c54f4b2ab0635fdf86bf07f13221b4ec71ad1f67867394f40"),
    "model.onnx": (598212884, "5cdf86569005c208fcd3b9d62c971d58750b836ca24cf5cee2ceacb73eedd5b0"),
}

# Standard reranker format from the pinned model card.
SYSTEM = ('Judge whether the Document meets the requirements based on the Query and the Instruct provided. '
          'Note that the answer can only be "yes" or "no".')
INSTRUCTION = "Given a passenger question, retrieve a passage that directly answers the question."


def prompt(question, passage):
    if any(not isinstance(s, str) or not s.strip() or "<|" in s or "<think>" in s or "</think>" in s
           for s in (question, passage)):
        raise ValueError("Invalid text for passage comparison")
    return (f"<|im_start|>system\n{SYSTEM}<|im_end|>\n<|im_start|>user\n"
            f"<Instruct>: {INSTRUCTION}\n<Query>: {question}\n<Document>: {passage}"
            "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n")


def checked(folder, name):
    path = folder / name
    size, digest = FILES[name]
    if path.stat().st_size != size:
        raise ValueError("Wrong local passage model size")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Unexpected local passage model")
    return raw


class Judge:
    """Compare the yes and no logits for one complete pair at a time."""
    def __init__(self, directory):
        import numpy as np
        import onnxruntime as rt
        from tokenizers import Tokenizer
        self.np = np
        folder = Path(directory) / "judge"
        self.tokenizer = Tokenizer.from_str(checked(folder, "tokenizer.json").decode("utf-8"))
        self.tokenizer.no_padding()
        self.tokenizer.no_truncation()
        options = rt.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        self.model = rt.InferenceSession(checked(folder, "model.onnx"), options, providers=["CPUExecutionProvider"])
        self.yes, self.no = [self.tokenizer.token_to_id(t) for t in ("yes", "no")]
        self.inputs = [a.name for a in self.model.get_inputs()]

    def __call__(self, question, passage):
        ids = self.tokenizer.encode(prompt(question, passage), add_special_tokens=False).ids
        if len(ids) > 1536:
            raise ValueError("Review long passages manually")
        np = self.np
        values = {"input_ids": np.array([ids], dtype=np.int64),
                  "attention_mask": np.ones((1, len(ids)), dtype=np.int64),
                  "position_ids": np.arange(len(ids), dtype=np.int64)[None, :]}
        logits = self.model.run(["logits"], {k: values[k] for k in self.inputs})[0][0, -1]
        margin = float(logits[self.yes]) - float(logits[self.no])
        if not math.isfinite(margin):
            raise ValueError("Non-finite passage evidence")
        return margin
