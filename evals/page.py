"""The 16 calls a visitor can play. They were recorded again with natural voices, so they are heard again too.

    python -m evals.page <folder with two-channel recordings>            heard on this computer
    python -m evals.page <folder with two-channel recordings> --live     heard by ElevenLabs Scribe

The measurements in results/ come from the 136 older recordings and don't change.
"""

import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evals.hearing import errors, words
from sabab import kit, live
from sabab.work import Data

ROOT = Path(__file__).resolve().parents[1]


def main():
    two, folder, paid = Path(sys.argv[1]), ROOT / "data/sealed", "--live" in sys.argv
    book, data = json.loads((folder / "page.json").read_text()), Data(folder)
    reader, _ = kit.tools("models", data)
    if paid:
        live.settings()
        listen = live.scribe
    else:
        from sabab.ears import Ears

        listen = Ears().hear

    def one(cid):
        with tempfile.NamedTemporaryFile(suffix=".wav") as f:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(two / f"{cid}.m4a"), "-ar", "16000", "-ac", "2", "-c:a", "pcm_s16le", f.name], check=True)
            return listen(Path(f.name))

    with ThreadPoolExecutor(4 if paid else 1) as e:
        got = dict(zip(book, e.map(one, book)))
    heard, wrong = {}, {}
    for cid, h in got.items():
        turns = []
        for t in h["turns"]:  # one line lasts until the other person speaks
            if turns and turns[-1]["who"] == t["who"]:
                turns[-1].update(text=f"{turns[-1]['text']} {t['text']}", t1=t["t1"])
            else:
                turns.append(dict(who=t["who"], text=t["text"], t0=t["t0"], t1=t["t1"], i=len(turns)))
        call = dict(id=cid, lang=book[cid]["lang"], turns=turns, date=data.calls[cid]["date"])
        heard[cid] = dict(call=call, seconds=book[cid]["seconds"], bars=book[cid]["bars"], reading=reader.read(call), by="scribe" if paid else "whisper")
        a, b = wrong.get(call["lang"], (0, 0))
        for who in ("customer", "agent"):
            said, got_it = (words(" ".join(t["text"] for t in x["turns"] if t["who"] == who)) for x in (book[cid], call))
            a, b = a + errors(said, got_it), b + len(said)
        wrong[call["lang"]] = (a, b)
        p = call["turns"][heard[cid]["reading"]["problem"]["turn"]]
        print(cid, p["t0"], p["text"])
    print("words wrong", {k: f"{a} of {b}" for k, (a, b) in wrong.items()})
    (folder / f"heard-page{'' if paid else '-offline'}.json").write_text(json.dumps(heard, ensure_ascii=False))


if __name__ == "__main__":
    main()
