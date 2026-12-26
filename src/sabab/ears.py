"""From sound to lines: who said what, and at which second. Runs on this machine.

Contact centres record two channels, so nobody has to guess who is speaking. Pauses cut the sound into pieces, each
piece is written down on its own, and its place in the recording is known before a model hears a single word. A wrong
word can't move the second.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from sabab.embed import MODELS

SR = 16000


def load(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        assert w.getframerate() == SR and w.getnchannels() == 2, "expected 16 kHz with two channels"
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(np.float32) / 32768


def pieces(x: np.ndarray, pause: float = 0.62, least: float = 0.18):
    """Where somebody speaks on one channel: (start, end) in seconds. The threshold follows the noise of the line."""
    hop = SR // 100
    e = np.sqrt(np.add.reduceat(x**2, np.arange(0, len(x) - hop, hop)) / hop + 1e-12)
    on = e > max(4 * np.percentile(e, 12), 0.006)
    out, start, quiet = [], None, 0
    for i, v in enumerate(on):
        if v:
            start, quiet = (i if start is None else start), 0
        elif start is not None:
            quiet += 1
            if quiet * 0.01 >= pause:
                out.append((start * 0.01, (i - quiet) * 0.01))
                start = None
    if start is not None:
        out.append((start * 0.01, len(on) * 0.01))
    return [(a, b) for a, b in out if b - a >= least]


class Ears:
    def __init__(self, model: Path | None = None):
        self.path = str(model or MODELS / "whisper-large-v3-turbo-q4")

    def _write(self, x: np.ndarray, lang: str | None):
        import mlx_whisper

        r = mlx_whisper.transcribe(np.pad(x, (3200, 3200)), path_or_hf_repo=self.path, language=lang, condition_on_previous_text=False, temperature=0.0, no_speech_threshold=0.5, verbose=None)
        return r["text"].strip(), r["language"]

    def hear(self, path: Path, known=("en", "ar", "hi")) -> dict:
        two = load(path)
        spans = sorted([(a, b, who) for ch, who in ((0, "agent"), (1, "customer")) for a, b in pieces(two[:, ch])])
        cut = lambda a, b, who: two[int(a * SR) : int(b * SR) + 1, 0 if who == "agent" else 1]
        longest = max((s for s in spans if s[2] == "customer"), key=lambda s: s[1] - s[0])
        _, lang = self._write(cut(*longest), None)
        lang = {"ur": "hi", "fa": "ar"}.get(lang, lang)
        lang = lang if lang in known else "en"
        turns = []
        for a, b, who in spans:
            text, _ = self._write(cut(a, b, who), lang)
            if text:
                turns.append(dict(i=len(turns), who=who, text=text, t0=round(a, 2), t1=round(b, 2)))
        return dict(lang=lang, turns=turns, seconds=round(len(two) / SR, 2))
