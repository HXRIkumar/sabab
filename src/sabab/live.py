"""The same product with paid models. Shows what it will cost, stops at the budget, and updates the numbers.

    ears    ElevenLabs Scribe hears the recorded calls, and the seconds are measured again
    names   GPT-6 Luna names the problems and drafts the fixes
    simple  GPT-6 Luna plays the simple method, so the comparison uses a strong model too
    voice   ElevenLabs speaks the call back
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from sabab import llm

ROOT = Path(__file__).resolve().parents[2]
KEYS = {"OPENAI_API_KEY": "GPT-6 Luna: names, drafts, and the simple method (https://platform.openai.com/api-keys)", "ELEVENLABS_API_KEY": "hearing the recordings and speaking the call back (https://elevenlabs.io/app/settings/api-keys)"}
HOUR_OF_HEARING, THOUSAND_LETTERS = 0.20, 0.04  # dollars, list prices read on 26 December 2026
API = "https://api.elevenlabs.io/v1"


def settings():
    f = ROOT / ".env"
    for row in f.read_text().splitlines() if f.exists() else []:
        k, eq, v = row.partition("=")
        if eq and v.strip() and not k.strip().startswith("#"):
            os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


class Purse:
    """Money is set aside before a request goes out. When it is gone, the answer is no."""

    def __init__(self, limit: float):
        self.limit, self.spent = limit, 0.0

    def take(self, dollars: float, what: str):
        if self.spent + dollars > self.limit:
            raise llm.OverBudget(f"{what} could cost ${dollars:.3f}, and only ${self.limit - self.spent:.3f} is left of ${self.limit:.2f}")
        self.spent += dollars


def eleven(path: str, body: bytes | None = None, kind: str = "application/json") -> bytes:
    req = urllib.request.Request(API + path, body, {"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": kind})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def scribe(wav: Path) -> dict:
    """Two channels in, lines with seconds out, in the same shape as sabab.ears."""
    b = uuid.uuid4().hex
    fields = dict(model_id=os.environ.get("SABAB_STT_MODEL", "scribe_v2"), use_multi_channel="true", timestamps_granularity="word", diarize="false")
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="call.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + wav.read_bytes() + f"\r\n--{b}--\r\n".encode()
    a = json.loads(eleven("/speech-to-text", body, f"multipart/form-data; boundary={b}"))
    turns = []
    for ch in a.get("transcripts", [a]):
        who, line = ("agent", "customer")[ch.get("channel_index", 0)], None
        for w in (w for w in ch["words"] if w["type"] == "word"):
            if line and w["start"] - line["t1"] < 0.62:
                line["text"] += " " + w["text"]
                line["t1"] = w["end"]
            else:
                line = dict(who=who, text=w["text"], t0=w["start"], t1=w["end"])
                turns.append(line)
    turns.sort(key=lambda t: t["t0"])
    return dict(lang={"ara": "ar", "hin": "hi", "urd": "hi"}.get(a.get("language_code", a.get("transcripts", [{}])[0].get("language_code")), "en"), turns=[dict(i=i, **t) for i, t in enumerate(turns)])


def main():
    settings()
    missing = [k for k in KEYS if not os.environ.get(k)]
    if missing:
        print("\nLive mode needs keys, and .env has none for:\n")
        for k in missing:
            print(f"  {k:20} {KEYS[k]}")
        print(f"\nPut them into {ROOT / '.env'} (copy .env.example), then run make live again.\nNothing was called and nothing was spent. make demo works without any key.\n")
        return 0
    folder, wavs = ROOT / "data/sealed", ROOT / "run/wav"
    book = json.loads((folder / "audio_truth.json").read_text())
    story = json.loads((folder / "story.json").read_text())
    hours = sum(b["seconds"] for b in book.values()) / 3600
    letters = sum(len(x) for c in story["callback"].values() for x in c["lines"].values())
    cost = {"hearing the calls": hours * HOUR_OF_HEARING, "names and drafts": 0.02, "the simple method, 960 calls": 0.12, "speaking the call back": letters / 1000 * THOUSAND_LETTERS}
    limit = float(os.environ.get("SABAB_BUDGET", "3"))
    print("\nThis will cost about:\n" + "\n".join(f"  {k:32} ${v:.3f}" for k, v in cost.items()) + f"\n  {'together':32} ${sum(cost.values()):.2f}, and it stops at ${limit:.2f}\n")
    purse = Purse(limit)
    try:
        wavs.mkdir(parents=True, exist_ok=True)
        heard_path = folder / "heard-live.json"
        heard = json.loads(heard_path.read_text()) if heard_path.exists() else {}
        for i, (cid, b) in enumerate(book.items()):
            if cid in heard:
                continue
            purse.take(b["seconds"] / 3600 * HOUR_OF_HEARING * 2, "hearing one call")
            wav = wavs / f"{cid}.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ROOT / f"data/sealed/two/{cid}.m4a"), "-ar", "16000", "-ac", "2", str(wav)], check=True)
            heard[cid] = dict(call=scribe(wav), seconds=b["seconds"], bars=b["bars"])
            heard_path.write_text(json.dumps(heard, ensure_ascii=False))
            wav.unlink()
            if i % 20 == 0:
                print(f"  heard {i + 1} of {len(book)}, ${purse.spent:.3f} so far", flush=True)
        voices = json.loads(eleven("/voices"))["voices"]
        voice = next((v["voice_id"] for v in voices if v.get("labels", {}).get("gender") == "female"), voices[0]["voice_id"])
        for lang, c in story["callback"].items():
            for key, text in c["lines"].items():
                purse.take(len(text) / 1000 * THOUSAND_LETTERS, "one sentence")
                mp3 = eleven(f"/text-to-speech/{voice}?output_format=mp3_44100_64", json.dumps(dict(text=text, model_id="eleven_flash_v2_5", language_code=lang)).encode())
                (wavs / "s.mp3").write_bytes(mp3)
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wavs / "s.mp3"), "-c:a", "aac", "-b:a", "48k", str(ROOT / f"web/audio/cb-{lang}-{key}.m4a")], check=True)
    except llm.OverBudget as e:
        print(f"\nStopped: {e}. What is done is saved, and the next run goes on from here.\n")
        return 1
    except urllib.error.HTTPError as e:
        print(f"\nThe service said {e.code}: {e.read()[:300].decode(errors='replace')}\nWhat is done is saved.\n")
        return 1
    env = {**os.environ, "SABAB_LIVE_LEFT": f"{limit - purse.spent:.4f}", "PYTHONPATH": f"{ROOT / 'src'}:{ROOT}"}
    for step in (["evals.hearing", "sealed", "--live"], ["evals.baseline", "sealed", "60", "--live"], ["evals.snapshot", "sealed", "--live"], ["evals.promises"]):
        print("\n>", " ".join(step), flush=True)
        if subprocess.run([sys.executable, "-m", *step], env=env, cwd=ROOT).returncode:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
