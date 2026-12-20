# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["kokoro>=0.9", "soundfile", "numpy", "torch>=2.4,<2.8"]
# ///
"""Record Munchy's lines with Kokoro, a small open-source voice model that runs
on this computer. Only new lines are recorded, so re-running is quick.

From frontend:
    node tools/munchy-lines.mjs > tools/munchy-lines.json
    uv run --python 3.12 tools/munchy_voice.py

The first run downloads the model (about 330 MB) from Hugging Face.
Use --voice to try another Kokoro voice (af_heart, af_bella, af_sky, ...) and
--redo to record everything again.
"""

import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")  # the model is public

import numpy as np
import soundfile as sf
from kokoro import KPipeline

HERE = Path(__file__).parent
OUT = HERE.parent / "public" / "munchy" / "voice"
MANIFEST = HERE.parent / "src" / "games" / "munchy" / "voice.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default="af_heart")
    parser.add_argument("--speed", type=float, default=0.95)
    parser.add_argument("--redo", action="store_true")
    args = parser.parse_args()

    lines = json.loads((HERE / "munchy-lines.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    pipe = KPipeline(lang_code="a")
    todo = [item for item in lines if args.redo or not (OUT / f"{item['name']}.ogg").exists()]
    print(f"{len(lines)} lines, {len(todo)} to record with {args.voice}", flush=True)
    for i, item in enumerate(todo, 1):
        audio = np.concatenate([np.asarray(r.audio) for r in pipe(item["line"], voice=args.voice, speed=args.speed)])
        audio = np.concatenate([np.zeros(1200), audio, np.zeros(2400)])  # a breath either side
        sf.write(OUT / f"{item['name']}.ogg", audio, 24000, format="OGG", subtype="OPUS")
        if i % 50 == 0 or i == len(todo):
            print(f"  {i}/{len(todo)}", flush=True)

    recorded = sorted(path.stem for path in OUT.glob("*.ogg"))
    wanted = {item["name"] for item in lines}
    MANIFEST.write_text(json.dumps([name for name in recorded if name in wanted]) + "\n", encoding="utf-8")
    print(f"manifest: {MANIFEST} ({len(wanted & set(recorded))} of {len(wanted)} lines)")


if __name__ == "__main__":
    main()
