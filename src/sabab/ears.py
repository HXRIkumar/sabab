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

    def _write(self, x: np.ndarray, lang: str | None, words: bool = True):
        import mlx_whisper

        return mlx_whisper.transcribe(x, path_or_hf_repo=self.path, language=lang, condition_on_previous_text=False, temperature=0.0, no_speech_threshold=0.6, word_timestamps=words, verbose=None)

    def hear(self, path: Path, known=("en", "ar", "hi")) -> dict:
        """The pieces of one speaker are laid out with a second of silence between them and heard in one go, up to 28 seconds.
        Each word goes back to the piece it falls into. The piece already knows its second."""
        two = load(path)
        lang, turns = None, []
        for ch, who in ((1, "customer"), (0, "agent")):  # the customer first: their language is the language of the call
            packs, room = [[]], 28.0
            for a, b in pieces(two[:, ch]):
                if packs[-1] and room < b - a + 1:
                    packs.append([])
                    room = 28.0
                packs[-1].append((a, b))
                room -= b - a + 1
            for pack in filter(None, packs):
                sound, spots, at = [np.zeros(SR // 4, np.float32)], [], 0.25
                for a, b in pack:
                    cut = two[int(max(0, a - 0.05) * SR) : int((b + 0.1) * SR), ch]
                    spots.append([at, at + len(cut) / SR, a, b, []])
                    sound += [cut, np.zeros(SR, np.float32)]
                    at += len(cut) / SR + 1
                r = self._write(np.concatenate(sound), lang)
                if lang is None:
                    lang = {"ur": "hi", "fa": "ar"}.get(r["language"], r["language"])
                    if lang not in known:
                        lang = "en"
                    if lang != r["language"]:
                        r = self._write(np.concatenate(sound), lang)
                for w in (w for s in r["segments"] for w in s.get("words", [])):
                    mid = (w["start"] + w["end"]) / 2
                    min(spots, key=lambda s: max(s[0] - mid, mid - s[1], 0))[4].append(w["word"])
                turns += [dict(who=who, text="".join(ws).strip(), t0=round(a, 2), t1=round(b, 2)) for _, _, a, b, ws in spots if "".join(ws).strip()]
        turns.sort(key=lambda t: t["t0"])
        return dict(lang=lang, turns=[dict(i=i, **t) for i, t in enumerate(turns)], seconds=round(len(two) / SR, 2))
