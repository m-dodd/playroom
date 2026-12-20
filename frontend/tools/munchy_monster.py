# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["numpy", "soundfile", "praat-parselmouth"]
# ///
"""Make Munchy's monster voice locally from the clean Kokoro recordings.

Run after munchy_voice.py. The originals remain available in Grown-ups.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import parselmouth as pm
import soundfile as sf
from parselmouth.praat import call

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "public/munchy/voice"
OUT = ROOT / "public/munchy/monster"
MANIFEST = ROOT / "src/games/munchy/voice.json"


TAKES = ROOT / "tools/munchy-takes"

# Each beat has a take, a pitch/speed contour, a pause (ms) and optional gain.
# Keep the quick bite reactions short while letting milestones build.
ACTS = {
    "oh-hi-im-munchy-hear-that-rumble-my-tummy-wants-a-snack": [
        ("oh", [.78, 1.43, 1.34], 60), ("hi", [1.05, 1.5, .82], 90),
        ("i'm-munchy", [.95, 1.04, 1.27, .76], 170),
        ("hear-that-rumble", [.89, .8, .69, 1.08], 220, .73),
        ("my-tummy-wants-a-snack", [.92, 1.26, .92, .83, 1.29, .69], 0)],
    "woohoo-you-did-it-my-tummy-is-doing-a-happy-dance": [
        ("yippee", [.85, 1.12, 1.58, 1.49, .95], 95),
        ("you-did-it", [.99, 1.4, .98, .79], 135),
        ("my-tummy-is-doing-a-happy-dance", [.9, 1.27, .81, 1.09, .85, 1.27, .76], 0)],
    "ha-ha-a-crunchy-one": [("ha", [1.55, 1.26, 1.04], 0, .95), ("ha", [1.18, .87], 35, .82),
                            ("a-crunchy-one", [.96, 1.2, .71], 0)],
    "wow-my-favorite": [("wow", [.7, 1.36, .91], 75), ("my-favorite", [.95, 1.29, .74], 0)],
    "mmm-more-please": [("mmm", [.69, 1.07], 35), ("more,-please", [.89, .76, 1.29], 0)],
    "mmm": [("mmm", [.68, 1.16, .74], 0)],
    "om-nom-nom": [("nom", [.84, 1.04], 0), ("nom", [1.3, 1.13], 0), ("nom", [.98, .72], 0)],
    "munch-munch": [("munch", [1.25, 1.05], 5), ("munch", [1, .73], 0)],
    "chomp-chomp-chomp": [("chomp", [1.09, .95], 0), ("chomp", [1.34, 1.19], 0), ("chomp", [1, .7], 0)],
    "so-tasty": [("so", [.77, 1.22], 5), ("tasty", [1.26, .99, .76], 0)],
    "yummy-in-my-tummy": [("yummy", [1.23, .86], 0), ("in-my-tummy", [1.06, 1.24, .75], 0)],
    "yum": [("yum", [.81, 1.29, .7], 0)],
    "crunchy": [("crunchy", [1.18, .83, 1.21], 0)],
    "delicious": [("delicious", [.79, 1.33, .84], 0)],
    "yes": [("yes", [.96, 1.38, .92], 0)],
    "level-up": [("level-up", [.78, 1, .82, 1.43], 0)],
    "you-found-them-all": [("you-found-them-all", [.85, 1.28, .86, 1.34, .85], 0)],
    "you-got-a-new-sticker": [("wow", [.74, 1.42, 1.09], 100), ("you-got-a-new-sticker", [.98, .82, 1.32, .94, .77], 0)],
}


def beat(word, curve, pause, gain=1):
    if word == "mmm":
        t = np.arange(12000) / 12000
        hz = np.interp(t, [0, .25, .46, .62, 1], [122, 165, 202, 204, 125])
        phase = np.cumsum(hz) * (2*np.pi / 24000)
        hum = (.39*np.sin(phase) + .12*np.sin(2*phase) + .05*np.sin(3*phase))
        return np.pad(hum * np.sin(np.pi*t)**.6, (0, pause * 24))
    y, sr = sf.read(TAKES / (word + ".wav"))
    speed = {"ha": .36, "nom": .48, "chomp": .54, "munch": .54}.get(word, .73)
    return np.pad(perform(y, sr, curve, speed, gain), (0, pause * 24))


def perform(y, sr, curve, speed, gain=1, resonance=.78):
    start, end = np.flatnonzero(np.abs(y) > .006)[[0, -1]]
    y = y[max(0,start-480):end+720]
    sound = pm.Sound(y, sampling_frequency=sr * resonance)
    # Adjust pitch and timing independently while keeping the same resonance.
    m = call(sound, "To Manipulation", .008, 76, 440)
    tier = call(m, "Extract pitch tier")
    knots = np.linspace(0, 1, len(curve))
    for i in range(1, call(tier, "Get number of points") + 1):
        t = call(tier, "Get time from index", i)
        f = call(tier, "Get value at index", i)
        bend = np.interp(t / sound.duration, knots, curve)
        call(tier, "Remove point", i)
        call(tier, "Add point", t, 165 * (f / 160)**.58 * bend)
    call([tier, m], "Replace pitch tier")
    dur = call(m, "Extract duration tier")
    call(dur, "Add point", 0, speed)
    call([dur, m], "Replace duration tier")
    result = call(m, "Get resynthesis (overlap-add)")
    out = result.resample(sr).values[0]
    fade = np.linspace(0, 1, 120)
    out[:120] *= fade
    out[-120:] *= fade[::-1]
    return out * (.74 * gain / np.max(np.abs(out)))


def monster(y, sr, name):
    if name.startswith("im-hungry-for"):
        curve = [.87, 1.05, 1.65, .96, .68, .8, 1.08, 1.29, .8]
    elif name.startswith("can-i-have"):
        curve = [.91, 1.52, 1.17, .72, .85, .93, 1.32, 1.43]
    elif name.startswith("i-want"):
        curve = [.85, 1.48, 1.63, .75, .89, 1.2, .82]
    elif name.startswith("this-is"):
        curve = [.81, 1.32, 1.18, .8, .9, 1.25, .97]
    elif name.startswith("give-munchy"):
        curve = [1.3, 1.17, .77, .88, 1.23, .84]
    elif "what-letter" in name:
        curve = [1.44, .82, .74, 1.33, 1.08, .9, .85, 1.31]
    elif "starts-with" in name or "ends-with" in name or name.startswith((
        "you-", "welcome-", "next-stop", "munchy-got", "find-every", "lets-make", "how-many",
    )):
        curve = [.76, 1.49, .94, .81, 1.34, .91, .8]
    else:
        return smooth(y, sr, name)
    # Hold the big stressed vowel, rush through the lead-in, then give
    # the answer its own beat. Keep volume changes smooth and broad.
    out = perform(y, sr, curve, .67, resonance=.70)
    if name.startswith(("im-hungry-for", "i-want")):
        pace = [1.15, .77, .75, 1.14, 1.07, .96, .95]
        energy = [.6, 1.27, 1.12, .61, .68, 1.08, 1.05]
    elif name.startswith("can-i-have") or "what-letter" in name:
        pace = [.89, .93, 1.11, 1.09, 1, .94, .95]
        energy = [1, 1.22, .78, .65, .84, 1, 1]
    else:
        pace = [1.04, .86, 1.09, 1.13, .99, .92, .94]
        energy = [.85, 1.25, .93, .7, .88, 1.12, 1]
    u = np.linspace(0, 1, len(out))
    knots = np.linspace(0, 1, len(pace))
    out *= np.interp(u, knots, energy)
    time = np.cumsum(1 / np.interp(u, knots, pace))
    out = np.interp(np.arange(1, time[-1]), time, out)
    return out * (.75 / np.max(np.abs(out)))


def smooth(y, sr, name):
    start, end = np.flatnonzero(np.abs(y) > .008)[[0, -1]]
    y = y[max(0, start - 1500):end + 2000]
    cheer = name.startswith((
        "woohoo", "level-up", "om-nom", "munch-munch", "wow", "ha-ha", "chomp",
        "mmm", "yum", "crunchy", "delicious", "so-tasty", "oh-hi",
    ))
    # Lower the resonance once, leaving room for the pitch bends below.
    sound = pm.Sound(y, sampling_frequency=sr)
    y = call(sound, "Change gender", 90, 560, .82, 155, 1.25, .91).values[0]
    # Follow one smooth pitch curve. Vary the playback speed directly so
    # consonants and vowels stay together without layering processed voices.
    if cheer:
        curve = [.74, 1.15, .7, 1.06, .72, 1.12, .7]
    elif name.startswith(("can-i", "how-many")) or "what-letter" in name:
        curve = [.84, .94, .79, .88, .77, .86, .97]
    else:
        curve = [.79, .97, .76, .9, .77, .96, .76]
    rate = np.interp(np.linspace(0, 1, len(y)), [0, .15, .35, .6, .78, .89, 1], curve)
    time = np.cumsum(1 / rate)
    out = np.interp(np.arange(1, time[-1]), time, y)
    # Short fades prevent clicks at the trim points. Use linear gain with
    # headroom for Opus encoding instead of saturating the waveform.
    fade = np.linspace(0, 1, min(int(sr * .005), len(out) // 2))
    out[:len(fade)] *= fade
    out[-len(fade):] *= fade[::-1]
    return out * min(2.0, .8 / np.max(np.abs(out)))


def render(name):
    source = SOURCE / f"{name}.ogg"
    target = OUT / source.name
    if name not in ACTS and target.exists() and target.stat().st_mtime > max(source.stat().st_mtime, Path(__file__).stat().st_mtime):
        return
    if name in ACTS:
        sr = 24000
        samples = np.concatenate([beat(*part) for part in ACTS[name]])
    else:
        y, sr = sf.read(source)
        samples = monster(y, sr, name)
    if not np.isfinite(samples).all() or not np.any(samples):
        raise ValueError(name)
    temp = target.with_suffix(".tmp")
    sf.write(temp, samples, sr, format="OGG", subtype="OPUS")
    temp.replace(target)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = json.loads(MANIFEST.read_text())
    with ProcessPoolExecutor(max_workers=4) as pool:
        for i, _ in enumerate(pool.map(render, names, chunksize=8), 1):
            if i % 200 == 0 or i == len(names):
                print(f"{i}/{len(names)} monster clips ready", flush=True)
