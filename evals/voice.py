"""Give some calls a real voice: 132 calls, ten voices, two channels, phone sound. Everything on this machine.

    python -m evals.voice sealed

Writes the recordings, and the true second of each line into audio_truth.json, which the system never reads.
"""

import hashlib
import json
import random
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from sabab.embed import MODELS
from sabab.world import bank

ROOT = Path(__file__).resolve().parents[1]
SR = 44100
WOMEN = {"Mariam", "Fatima", "Noura", "Hessa", "Salma", "Sunita", "Kavita", "Farah", "Ritu", "Meena", "Grace", "Emma", "Amina", "Lucia", "Joy", "Nadia"}


def voice_of(call, person, who):
    if who == "agent":
        return "F" + str(1 + int(hashlib.md5(call["agent"].encode()).hexdigest(), 16) % 5)
    text = " ".join(t["text"] for t in call["turns"] if t["who"] == "customer")
    man = any(x in text for x in ("रहा हूँ", "चुका", "सुनता", "गया हूँ", "मानूँगा", "करता हूँ")) or person["name"].split()[0] not in WOMEN
    return ("M" if man else "F") + str(1 + int(hashlib.md5(call["customer"].encode()).hexdigest(), 16) % 5)


def phone(x, rng):
    """The sound of a phone line: 250 to 3600 Hz, a little hiss."""
    f = np.fft.rfft(x)
    hz = np.fft.rfftfreq(len(x), 1 / SR)
    f *= 1 / (1 + (250 / np.maximum(hz, 1)) ** 6) ** 0.5 / (1 + (hz / 3600) ** 8) ** 0.5
    return np.fft.irfft(f, len(x)) + rng.normal(0, 0.0012, len(x))


def choose(calls, truth, n=132):
    rng = random.Random(5)
    by = {"en": [], "ar": [], "hi": []}
    cause = [c for c in calls if truth[c["id"]]["kind"] == "cause"]
    other = [c for c in calls if truth[c["id"]]["kind"] != "cause" and c["week"] >= bank.LEAD]
    rng.shuffle(cause), rng.shuffle(other)
    weeks = {}
    for c in cause + other:
        lang = truth[c["id"]]["lang"]
        w = (c["week"], truth[c["id"]]["kind"] == "cause", lang)
        if len(by[lang]) < n // 3 and weeks.get(w, 0) < (3 if w[1] else 1):
            by[lang].append(c)
            weeks[w] = weeks.get(w, 0) + 1
    return [c for x in by.values() for c in x]


def main():
    from supertonic import TTS

    name = sys.argv[1]
    folder = ROOT / "data" / name
    calls, truth = bank.read(folder, "calls"), bank.read_truth(folder)["calls"]
    people = {p["id"]: p for p in bank.read(folder, "people")}
    tts = TTS(model="supertonic-3", model_dir=str(MODELS / "supertonic-3"), auto_download=False)
    styles = {v: tts.get_voice_style(voice_name=v) for v in [a + str(i) for a in "MF" for i in range(1, 6)]}
    out, wavs = ROOT / "web/audio", ROOT.parent / ".cache/wav" / name
    out.mkdir(parents=True, exist_ok=True), wavs.mkdir(parents=True, exist_ok=True)
    book_path = folder / "audio_truth.json"
    book = json.loads(book_path.read_text()) if book_path.exists() else {}
    for k, c in enumerate(choose(calls, truth)):
        if c["id"] in book and (out / f"{c['id']}.m4a").exists():
            continue
        rng = np.random.default_rng(int(c["id"][1:]))
        lang, at, parts, turns = truth[c["id"]]["lang"], 0.5, [], []
        for t in c["turns"]:
            v = voice_of(c, people[c["customer"]], t["who"])
            x, _ = tts.synthesize(t["text"], voice_style=styles[v], lang=lang, speed=1.05)
            x = np.asarray(x, np.float32).reshape(-1)
            loud = np.where(np.abs(x) > 0.02)[0]
            x = x[max(0, loud[0] - 400) : loud[-1] + 2000] if len(loud) else x
            parts.append((t["who"], int(at * SR), x))
            turns.append(dict(t0=round(at, 3), t1=round(at + len(x) / SR, 3)))
            at += len(x) / SR + float(rng.uniform(0.3, 0.75))
        n = int((at + 0.4) * SR)
        two = np.zeros((n, 2), np.float32)
        for who, a, x in parts:
            two[a : a + len(x), 0 if who == "agent" else 1] += x[: n - a]
        for ch in (0, 1):
            y = phone(two[:, ch], rng)
            two[:, ch] = 0.8 * y / max(0.05, np.abs(y).max())
        with tempfile.NamedTemporaryFile(suffix=".wav") as f:
            with wave.open(f.name, "wb") as w:
                w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
                w.writeframes((np.clip(two, -1, 1) * 32767).astype("<i2").tobytes())
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f.name, "-ar", "16000", str(wavs / f"{c['id']}.wav")], check=True)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f.name, "-ac", "1", "-ar", "24000", "-c:a", "aac", "-b:a", "40k", "-movflags", "+faststart", str(out / f"{c['id']}.m4a")], check=True)
        mono = np.abs(two).max(1)
        bars = [round(float(b.max()), 2) for b in np.array_split(mono, 150)]
        book[c["id"]] = dict(lang=lang, seconds=round(n / SR, 2), turns=turns, bars=bars)
        book_path.write_text(json.dumps(book))
        if k % 20 == 0:
            print(k, flush=True)
    print("voiced", len(book), {x: sum(b["lang"] == x for b in book.values()) for x in ("en", "ar", "hi")}, round(sum(b["seconds"] for b in book.values()) / 60, 1), "minutes")


if __name__ == "__main__":
    main()
