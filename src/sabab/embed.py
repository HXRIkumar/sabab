"""Sentence meaning as numbers: multilingual-e5-small, on the CPU of this machine."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np

MODELS = Path(os.environ.get("SABAB_MODELS", Path(__file__).resolve().parents[3] / ".cache" / "models"))


class Embedder:
    def __init__(self, folder: Path | None = None):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        d = folder or MODELS / "multilingual-e5-small"
        self.tok = Tokenizer.from_file(str(d / "tokenizer.json"))
        self.tok.enable_truncation(96)
        self.tok.enable_padding(pad_id=1, pad_token="<pad>")
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = int(os.environ.get("SABAB_THREADS", "4"))
        self.net = ort.InferenceSession(str(d / "onnx/model_qint8_avx512_vnni.onnx"), opt, providers=["CPUExecutionProvider"])
        self.names = {i.name for i in self.net.get_inputs()}
        self.seen: dict[str, np.ndarray] = {}

    def keep(self, path: Path, load: bool = False):
        """Between test rounds the calls stay the same, so their meanings are kept on disk."""
        if load and path.exists():
            z = np.load(path)
            self.seen.update(zip(z["text"].tolist(), z["vec"].astype(np.float32)))
        elif not load:
            path.parent.mkdir(exist_ok=True)
            np.savez(path, text=np.array(list(self.seen)), vec=np.stack(list(self.seen.values())).astype(np.float16))

    def __call__(self, texts: list[str]) -> np.ndarray:
        new = sorted({t for t in texts if t not in self.seen}, key=len)
        for i in range(0, len(new), 64):
            part = new[i : i + 64]
            enc = self.tok.encode_batch(["query: " + t for t in part])
            ids = np.array([e.ids for e in enc], dtype=np.int64)
            mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
            feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
            h = self.net.run(None, {k: v for k, v in feed.items() if k in self.names})[0]
            v = (h * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
            v = v / np.linalg.norm(v, axis=1, keepdims=True)
            for t, x in zip(part, v):
                self.seen[t] = x.astype(np.float32)
        return np.stack([self.seen[t] for t in texts]) if texts else np.zeros((0, 384), np.float32)
