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
        ("oh", [0.78, 1.43, 1.34], 60),
        ("hi", [1.05, 1.5, 0.82], 90),
        ("i'm-munchy", [0.95, 1.04, 1.27, 0.76], 170),
        ("hear-that-rumble", [0.89, 0.8, 0.69, 1.08], 220, 0.73),
        ("my-tummy-wants-a-snack", [0.92, 1.26, 0.92, 0.83, 1.29, 0.69], 0),
    ],
    "woohoo-you-did-it-my-tummy-is-doing-a-happy-dance": [
        ("yippee", [0.85, 1.12, 1.58, 1.49, 0.95], 95),
        ("you-did-it", [0.99, 1.4, 0.98, 0.79], 135),
        (
            "my-tummy-is-doing-a-happy-dance",
            [0.9, 1.27, 0.81, 1.09, 0.85, 1.27, 0.76],
            0,
        ),
    ],
    "ha-ha-a-crunchy-one": [
        ("ha", [1.55, 1.26, 1.04], 0, 0.95),
        ("ha", [1.18, 0.87], 35, 0.82),
        ("a-crunchy-one", [0.96, 1.2, 0.71], 0),
    ],
    "wow-my-favorite": [
        ("wow", [0.7, 1.36, 0.91], 75),
        ("my-favorite", [0.95, 1.29, 0.74], 0),
    ],
    "mmm-more-please": [
        ("mmm", [0.69, 1.07], 35),
        ("more,-please", [0.89, 0.76, 1.29], 0),
    ],
    "mmm": [("mmm", [0.68, 1.16, 0.74], 0)],
    "om-nom-nom": [
        ("nom", [0.84, 1.04], 0),
        ("nom", [1.3, 1.13], 0),
        ("nom", [0.98, 0.72], 0),
    ],
    "munch-munch": [("munch", [1.25, 1.05], 5), ("munch", [1, 0.73], 0)],
    "chomp-chomp-chomp": [
        ("chomp", [1.09, 0.95], 0),
        ("chomp", [1.34, 1.19], 0),
        ("chomp", [1, 0.7], 0),
    ],
    "so-tasty": [("so", [0.77, 1.22], 5), ("tasty", [1.26, 0.99, 0.76], 0)],
    "yummy-in-my-tummy": [
        ("yummy", [1.23, 0.86], 0),
        ("in-my-tummy", [1.06, 1.24, 0.75], 0),
    ],
    "yum": [("yum", [0.81, 1.29, 0.7], 0)],
    "crunchy": [("crunchy", [1.18, 0.83, 1.21], 0)],
    "delicious": [("delicious", [0.79, 1.33, 0.84], 0)],
    "yes": [("yes", [0.96, 1.38, 0.92], 0)],
    "level-up": [("level-up", [0.78, 1, 0.82, 1.43], 0)],
    "you-found-them-all": [("you-found-them-all", [0.85, 1.28, 0.86, 1.34, 0.85], 0)],
    "you-got-a-new-sticker": [
        ("wow", [0.74, 1.42, 1.09], 100),
        ("you-got-a-new-sticker", [0.98, 0.82, 1.32, 0.94, 0.77], 0),
    ],
}


def beat(word, curve, pause, gain=1):
    if word == "mmm":
        t = np.arange(12000) / 12000
        hz = np.interp(t, [0, 0.25, 0.46, 0.62, 1], [122, 165, 202, 204, 125])
        phase = np.cumsum(hz) * (2 * np.pi / 24000)
        hum = 0.39 * np.sin(phase) + 0.12 * np.sin(2 * phase) + 0.05 * np.sin(3 * phase)
        return np.pad(hum * np.sin(np.pi * t) ** 0.6, (0, pause * 24))
    y, sr = sf.read(TAKES / (word + ".wav"))
    speed = {"ha": 0.36, "nom": 0.48, "chomp": 0.54, "munch": 0.54}.get(word, 0.73)
    return np.pad(perform(y, sr, curve, speed, gain), (0, pause * 24))


def perform(y, sr, curve, speed, gain=1, resonance=0.78, pitch_range=0.58):
    start, end = np.flatnonzero(np.abs(y) > 0.006)[[0, -1]]
    y = y[max(0, start - 480) : end + 720]
    sound = pm.Sound(y, sampling_frequency=sr * resonance)
    # Adjust pitch and timing independently while keeping the same resonance.
    m = call(sound, "To Manipulation", 0.008, 76, 440)
    tier = call(m, "Extract pitch tier")
    knots = np.linspace(0, 1, len(curve))
    for i in range(1, call(tier, "Get number of points") + 1):
        t = call(tier, "Get time from index", i)
        f = call(tier, "Get value at index", i)
        bend = np.interp(t / sound.duration, knots, curve)
        call(tier, "Remove point", i)
        call(tier, "Add point", t, 165 * (f / 160) ** pitch_range * bend)
    call([tier, m], "Replace pitch tier")
    dur = call(m, "Extract duration tier")
    call(dur, "Add point", 0, speed)
    call([dur, m], "Replace duration tier")
    result = call(m, "Get resynthesis (overlap-add)")
    out = result.resample(sr).values[0]
    fade = np.linspace(0, 1, 120)
    out[:120] *= fade
    out[-120:] *= fade[::-1]
    return out * (0.74 * gain / np.max(np.abs(out)))


# Ease off the pitch bends at the end so the target stays clear.
REQUESTS = {
    "im-hungry-for-": [0.86, 1.42, 1.33, 0.74, 0.88, 1.11, 1],
    "can-i-have-": [1.15, 1.32, 0.72, 0.79, 0.96, 1.12, 1.2],
    "i-want-": [0.8, 1.39, 0.87, 0.8, 1.1, 1],
    "this-is-": [0.83, 1.36, 0.9, 0.87, 1.15, 0.95],
    "give-munchy-the-": [1.2, 1.28, 0.78, 0.87, 1.13, 0.94],
}


def bounce(out, notes, tiny=False):
    shape = np.interp(np.linspace(0, 1, len(out)), np.linspace(0, 1, len(notes)), notes)
    rate = np.clip(1 + (shape - (1.68 if tiny else 0.97)) * 0.39, 0.81, 1.27)
    u = np.cumsum(1 / rate)
    return np.interp(np.arange(1, u[-1]), u, out)


def monster(y, sr, name):
    if name.startswith("im-hungry-for"):
        curve = [0.87, 1.05, 1.65, 0.96, 0.68, 0.8, 1.08, 1.29, 0.8]
    elif name.startswith("can-i-have"):
        curve = [0.91, 1.52, 1.17, 0.72, 0.85, 0.93, 1.32, 1.43]
    elif name.startswith("i-want"):
        curve = [0.85, 1.48, 1.63, 0.75, 0.89, 1.2, 0.82]
    elif name.startswith("this-is"):
        curve = [0.81, 1.32, 1.18, 0.8, 0.9, 1.25, 0.97]
    elif name.startswith("give-munchy"):
        curve = [1.3, 1.17, 0.77, 0.88, 1.23, 0.84]
    elif "what-letter" in name:
        curve = [1.44, 0.82, 0.74, 1.33, 1.08, 0.9, 0.85, 1.31]
    elif (
        "starts-with" in name
        or "ends-with" in name
        or name.startswith(
            (
                "you-",
                "welcome-",
                "next-stop",
                "munchy-got",
                "find-every",
                "lets-make",
                "how-many",
            )
        )
    ):
        curve = [0.76, 1.49, 0.94, 0.81, 1.34, 0.91, 0.8]
    else:
        return smooth(y, sr, name)
    # Hold the big stressed vowel, rush through the lead-in, then give
    # the answer its own beat. Keep volume changes smooth and broad.
    out = perform(y, sr, curve, 0.67, resonance=0.70)
    if name.startswith(("im-hungry-for", "i-want")):
        pace = [1.15, 0.77, 0.75, 1.14, 1.07, 0.96, 0.95]
        energy = [0.6, 1.27, 1.12, 0.61, 0.68, 1.08, 1.05]
    elif name.startswith("can-i-have") or "what-letter" in name:
        pace = [0.89, 0.93, 1.11, 1.09, 1, 0.94, 0.95]
        energy = [1, 1.22, 0.78, 0.65, 0.84, 1, 1]
    else:
        pace = [1.04, 0.86, 1.09, 1.13, 0.99, 0.92, 0.94]
        energy = [0.85, 1.25, 0.93, 0.7, 0.88, 1.12, 1]
    u = np.linspace(0, 1, len(out))
    knots = np.linspace(0, 1, len(pace))
    out *= np.interp(u, knots, energy)
    time = np.cumsum(1 / np.interp(u, knots, pace))
    out = np.interp(np.arange(1, time[-1]), time, out)
    for prefix, notes in REQUESTS.items():
        if name.startswith(prefix):
            out = bounce(out, notes)
            break
    return out * (0.75 / np.max(np.abs(out)))


def smooth(y, sr, name):
    start, end = np.flatnonzero(np.abs(y) > 0.008)[[0, -1]]
    y = y[max(0, start - 1500) : end + 2000]
    cheer = name.startswith(
        (
            "woohoo",
            "level-up",
            "om-nom",
            "munch-munch",
            "wow",
            "ha-ha",
            "chomp",
            "mmm",
            "yum",
            "crunchy",
            "delicious",
            "so-tasty",
            "oh-hi",
        )
    )
    # Lower the resonance once, leaving room for the pitch bends below.
    sound = pm.Sound(y, sampling_frequency=sr)
    y = call(sound, "Change gender", 90, 560, 0.82, 155, 1.25, 0.91).values[0]
    # Follow one smooth pitch curve. Vary the playback speed directly so
    # consonants and vowels stay together without layering processed voices.
    if cheer:
        curve = [0.74, 1.15, 0.7, 1.06, 0.72, 1.12, 0.7]
    elif name.startswith(("can-i", "how-many")) or "what-letter" in name:
        curve = [0.84, 0.94, 0.79, 0.88, 0.77, 0.86, 0.97]
    else:
        curve = [0.79, 0.97, 0.76, 0.9, 0.77, 0.96, 0.76]
    rate = np.interp(
        np.linspace(0, 1, len(y)), [0, 0.15, 0.35, 0.6, 0.78, 0.89, 1], curve
    )
    time = np.cumsum(1 / rate)
    out = np.interp(np.arange(1, time[-1]), time, y)
    # Short fades prevent clicks at the trim points. Use linear gain with
    # headroom for Opus encoding instead of saturating the waveform.
    fade = np.linspace(0, 1, min(int(sr * 0.005), len(out) // 2))
    out[: len(fade)] *= fade
    out[-len(fade) :] *= fade[::-1]
    return out * min(2.0, 0.8 / np.max(np.abs(out)))


def render(name):
    source = SOURCE / f"{name}.ogg"
    target = OUT / source.name
    if (
        name not in ACTS
        and target.exists()
        and target.stat().st_mtime
        > max(source.stat().st_mtime, Path(__file__).stat().st_mtime)
    ):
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
