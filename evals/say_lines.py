"""Speak the fixed lines of the call back, in three languages, with Supertonic 3 on this machine."""

import json
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from sabab.embed import MODELS

ROOT = Path(__file__).resolve().parents[1]


def main():
    from supertonic import TTS

    tts = TTS(model="supertonic-3", model_dir=str(MODELS / "supertonic-3"), auto_download=False, intra_op_num_threads=3)
    style = tts.get_voice_style(voice_name="F1")
    for lang, c in json.loads((ROOT / "data/sealed/story.json").read_text())["callback"].items():
        for key, text in c["lines"].items():
            x = np.asarray(tts.synthesize(text, voice_style=style, lang=lang, speed=1.05)[0], np.float32).reshape(-1)
            with tempfile.NamedTemporaryFile(suffix=".wav") as f:
                with wave.open(f.name, "wb") as w:
                    w.setnchannels(1), w.setsampwidth(2), w.setframerate(44100)
                    w.writeframes((np.clip(x / max(0.3, np.abs(x).max()) * 0.85, -1, 1) * 32767).astype("<i2").tobytes())
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f.name, "-c:a", "aac", "-b:a", "56k", "-movflags", "+faststart", str(ROOT / f"web/audio/cb-{lang}-{key}.m4a")], check=True)
            print(lang, key, round(len(x) / 44100, 1), flush=True)


if __name__ == "__main__":
    main()
