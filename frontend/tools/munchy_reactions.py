# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["numpy", "soundfile", "praat-parselmouth"]
# ///
"""Extra monster performances. Bake the sound effects into the clip so
hush(), pause, and replay always control the whole performance together.
"""
import json
import numpy as np
import soundfile as sf
from munchy_monster import ACTS, MANIFEST, OUT, beat, perform, TAKES

SR = 24000


def voice(text, curve, speed=.69, gain=1):
    y, sr = sf.read(TAKES / (text.replace(" ", "-") + ".wav"))
    # Give punchlines a rounder, bigger mouth while leaving teaching clips alone.
    curve = [max(.62, 1 + (bend - 1)*1.42) for bend in curve]
    return perform(y, sr, curve, speed * 1.04, gain, resonance=.70)


def bubble(notes, ms, volume):
    t = np.arange(ms * 24) / (ms * 24)
    hz = np.interp(t, np.linspace(0, 1, len(notes)), notes)
    phase = np.cumsum(hz) * (2*np.pi / SR)
    y = np.sin(phase) + .52*np.sin(2*phase) + .22*np.sin(3*phase)
    return volume * np.sin(np.pi*t)**.75 * y


def mix(*parts):
    return np.concatenate([np.zeros(p * 24) if isinstance(p, int) else p for p in parts])


def record(name, *parts):
    y = mix(*parts)
    assert np.isfinite(y).all() and .05 < np.max(np.abs(y)) < .9
    path = OUT / ("monster-" + name + ".ogg")
    tmp = path.with_suffix(".tmp")
    sf.write(tmp, y, SR, format="OGG", subtype="OPUS")
    tmp.replace(path)
    return path.stem


def main():
    tummy = mix(bubble([103, 85, 114, 69, 89, 68], 370, .22),
                bubble([91, 168, 107], 110, .2), 28,
                bubble([115, 95, 198, 108], 172, .16))
    pop = bubble([240, 620, 880], 80, .19)
    gulp = mix(bubble([340, 145, 81], 121, .19), 12, bubble([180, 310], 66, .15))
    giggle = mix(voice("ha", [1.55, 1.21], .28, .84),
                 voice("ha", [1.5, 1.12], .22, .72),
                 voice("ha", [1.24, .76], .34, .68))
    hello = ACTS["oh-hi-im-munchy-hear-that-rumble-my-tummy-wants-a-snack"]
    intro = [beat(*b) for b in hello[:3]]
    greetings = [
        record("rumble", *intro, beat(*hello[3]), tummy, 95, beat(*hello[4])),
        record("listen", *intro, voice("listen", [1.2, .87], .74, .68), 130,
               tummy, 90, voice("that's my tummy", [.93, 1.34, .92, .76]), giggle),
    ]
    snacks = [
        record("tickle", voice("that tickles", [1, 1.41, .88]), giggle),
        record("manners", gulp, 45, voice("oops", [1.39, .96], .56), 65,
               voice("excuse me", [.76, 1.04, 1.37, .91], .62)),
        record("thanks", voice("my tummy says", [.94, 1.26, .9], .61), 55,
               voice("thank you", [.69, .83, .67], .76)),
        record("belly", gulp, voice("right in the belly", [1.3, .92, .82, 1.16, .7])),
        record("pop", voice("that one went", [1.13, .82, 1.05], .63), 95, pop,
               voice("pop", [1.54, .86], .59)),
        record("tiny", voice("tiny bite", [1.45, 1.28, 1.16], .54), 135,
               voice("big bite", [.77, .95, .65], .72)),
        record("more", voice("more snacks", [.87, 1.32, 1.16]), gulp),
        record("again", giggle, voice("again", [.88, 1.42, 1.22], .63)),
        record("big", voice("that was a big one", [1.16, .94, .74, 1.23, .79])),
        record("crunch", voice("what a crunch", [.81, 1.25, .76])),
        record("five", voice("monster high five", [.8, .94, 1.31, .82]), pop),
        record("hungry", voice("i'm still hungry", [.8, 1.32, 1.08, .78]), gulp),
    ]
    parties = [
        record("toes", voice("look", [1.34, .96]), 60,
               voice("my toes are dancing", [.87, 1.36, .91, 1.26, .82]), 65, giggle,
               voice("you rock", [.89, 1.39, .79])),
        record("dance", voice("you did it", [.88, 1.4, .87]), 85,
               voice("you made my tummy dance", [.88, 1.22, .81, 1.32, .79]),
               mix(pop, 70, gulp, 70, pop)),
    ]
    record("look", beat("look", [1.17, 1.52, .83], 65))
    record("oh-boy", beat("oh,-boy", [.83, 1.42, 1.18, .77], 80))
    record("yes", beat("yes", [.87, 1.48, .93], 65))
    MANIFEST.with_name("reactions.json").write_text(json.dumps(
        dict(greetings=greetings, snacks=snacks, parties=parties), indent=2) + "\n")


if __name__ == "__main__":
    main()

