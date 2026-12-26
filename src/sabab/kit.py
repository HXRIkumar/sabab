"""Which tools a worker uses.

    models     the small models on this machine read every call
    recorded   the readings and meanings saved from such a run are replayed, so the product opens without any model
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np


class RecordedReader:
    def __init__(self, path: Path):
        with gzip.open(path, "rt") as f:
            self.rows = {r["call"]: r for r in map(json.loads, f)}

    def read(self, call):
        return self.rows[call["id"]]


class RecordedEmbedder:
    """Meanings of the lines that were grouped, saved from a real run."""

    def __init__(self, path: Path):
        z = np.load(path, allow_pickle=False)
        self.seen = dict(zip(z["text"].tolist(), z["vec"].astype(np.float32)))

    def __call__(self, texts):
        return np.stack([self.seen[t] for t in texts])


def tools(mode: str, data):
    from sabab.topics import Topics

    if mode == "recorded":
        return RecordedReader(data.folder / "readings.jsonl.gz"), Topics(RecordedEmbedder(data.folder / "meanings.npz"))
    from sabab import llm
    from sabab.embed import MODELS, Embedder
    from sabab.read import Reader

    e = Embedder()
    ask = llm.Saved(data.folder / "second_look.jsonl", llm.Local() if (MODELS / llm.LOCAL).exists() else None)
    return Reader(e, lambda line: llm.is_promise(ask, line)), Topics(e)


def record(folder: Path, readings: list[dict], embedder):
    with gzip.GzipFile(folder / "readings.jsonl.gz", "wb", mtime=0) as f:
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(readings, key=lambda r: r["call"])).encode())
    np.savez_compressed(folder / "meanings.npz", text=np.array(sorted(embedder)), vec=np.stack([embedder[t] for t in sorted(embedder)]).astype(np.float16))
