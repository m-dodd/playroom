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
from munchy_monster import ACTS, MANIFEST, OUT, beat, perform, TAKES, bounce

SR = 24000


def voice(text, curve, speed=0.69, gain=1):
    y, sr = sf.read(TAKES / (text.replace(" ", "-") + ".wav"))
    # Give punchlines a rounder, bigger mouth while leaving teaching clips alone.
    curve = [max(0.62, 1 + (bend - 1) * 1.42) for bend in curve]
    return perform(y, sr, curve, speed * 1.04, gain, resonance=0.70)


def bubble(notes, ms, volume):
    t = np.arange(ms * 24) / (ms * 24)
    hz = np.interp(t, np.linspace(0, 1, len(notes)), notes)
    phase = np.cumsum(hz) * (2 * np.pi / SR)
    y = np.sin(phase) + 0.52 * np.sin(2 * phase) + 0.22 * np.sin(3 * phase)
    return volume * np.sin(np.pi * t) ** 0.75 * y


def mix(*parts):
    return np.concatenate(
        [np.zeros(p * 24) if isinstance(p, int) else p for p in parts]
    )


def record(name, *parts):
    y = mix(*parts)
    assert np.isfinite(y).all() and 0.05 < np.max(np.abs(y)) < 0.9
    path = OUT / ("monster-" + name + ".ogg")
    tmp = path.with_suffix(".tmp")
    sf.write(tmp, y, SR, format="OGG", subtype="OPUS")
    tmp.replace(path)
    return path.stem


def actor(text, notes, length=0.68, tiny=False):
    y, sr = sf.read(TAKES / (text.replace(" ", "-") + ".wav"))
    out = perform(
        y,
        sr,
        notes,
        length * (0.95 if tiny else 0.87),
        0.82 if tiny else 1,
        1.07 if tiny else 0.65,
    )
    return bounce(out, notes, tiny)


def tummy(text, notes=(1.54, 2.04, 1.68), length=0.76):
    return actor(text, notes, length, True)


def munch(text, notes=(0.77, 1.54, 0.76), length=0.65):
    return actor(text, notes, length)


def duets():
    boop = bubble([290, 680, 820], 72, 0.13)
    gulp = mix(bubble([370, 135, 80], 129, 0.18), 8, bubble([167, 330], 76, 0.15))
    rumble = mix(bubble([110, 76, 88, 72, 116, 68], 320, 0.23), gulp)
    hello = mix(
        munch("hey", [1, 1.55, 1.12]),
        25,
        munch("i'm munchy", [0.87, 1.28, 1.54, 0.8]),
        80,
        rumble,
        70,
        tummy("hi"),
        125,
        munch("who said that", [1.64, 1.17, 0.78, 1.05]),
        105,
        tummy("me", [1.48, 2.04]),
        40,
        tummy("your tummy"),
        120,
        munch("you can talk", [0.8, 0.9, 1.85, 1.9], 0.81),
        115,
        tummy("yep"),
        boop,
    )
    jokes = {
        "full": mix(
            munch("i'm full", [1.18, 0.84, 0.63], 0.69),
            85,
            tummy("no you're not", [1.99, 1.7, 1.34]),
            95,
            munch("okay", [0.74, 1.38, 0.81], 0.54),
        ),
        "nope": mix(
            munch("are you full", [1.33, 0.83, 0.72, 1.69]),
            130,
            tummy("nope", [2.11, 1.38]),
            boop,
        ),
        "chew": mix(
            munch("did you chew", [1.35, 0.76, 0.89, 1.64]),
            95,
            gulp,
            90,
            tummy("maybe", [1.35, 1.55, 2.2], 0.9),
        ),
        "where": mix(
            munch("where'd it go", [1.55, 0.89, 0.73, 1.37]),
            110,
            tummy("down here", [1.95, 1.38, 2.08]),
        ),
        "ten": mix(
            munch("just one bite", [1.15, 0.79, 1.35, 0.77]),
            40,
            tummy("or two"),
            125,
            tummy("or ten", [1.56, 2.09, 1.69], 0.88),
        ),
    }
    # Hold three steady notes over the syllables of the recorded "la la la".
    la, sr = sf.read(TAKES / "la-la-la.wav")
    tune = perform(
        la,
        sr,
        np.array([246, 246, 246, 246, 370, 370, 370, 370, 494, 494, 494, 494, 494])
        / 165,
        1.66,
        0.72,
        1.05,
        pitch_range=0,
    )
    party = mix(
        munch("you did it", [1.02, 1.6, 0.85]),
        90,
        tummy("we did it"),
        110,
        munch("wait", [1.44, 0.91]),
        80,
        munch("my tummy wants to sing", [0.84, 1.3, 0.74, 1.13, 1.52]),
        155,
        tune,
        60,
        boop,
    )
    second = mix(
        munch("hey tummy", [1.29, 0.93, 0.81]),
        50,
        tummy("what"),
        55,
        munch("say hi"),
        90,
        tummy("hi"),
        120,
        munch("a little louder", [0.79, 0.88, 1.25, 1.57]),
        100,
        tummy("hi hi hi", [1.48, 1.89, 2.03, 2.13], 1.02),
    )
    waiting = mix(
        munch("guess what", [1.13, 0.78, 1.44]),
        85,
        munch("i'm hungry", [0.76, 1.55, 0.79]),
        65,
        tummy("me too"),
    )
    wide = mix(
        munch("open wide", [0.93, 1.2, 0.74]),
        95,
        tummy("wider", [1.44, 1.98, 1.74], 0.93),
    )
    snack = mix(munch("snack attack", [0.74, 1.26, 0.89, 1.36, 0.72]), gulp)
    helped = mix(
        munch("i ate it", [0.81, 1.42, 0.87]), 65, tummy("i helped", [1.6, 2.03, 1.49])
    )
    jokes.update(wide=wide, attack=snack, helped=helped)
    return {
        "greetings": [
            record("talk", hello),
            record("louder", second),
            record("guess", waiting),
        ],
        "duets": [record(name, audio) for name, audio in jokes.items()],
        "parties": [record("sing", party)],
    }


def main():
    tummy = mix(
        bubble([103, 85, 114, 69, 89, 68], 370, 0.22),
        bubble([91, 168, 107], 110, 0.2),
        28,
        bubble([115, 95, 198, 108], 172, 0.16),
    )
    pop = bubble([240, 620, 880], 80, 0.19)
    gulp = mix(bubble([340, 145, 81], 121, 0.19), 12, bubble([180, 310], 66, 0.15))
    giggle = mix(
        voice("ha", [1.55, 1.21], 0.28, 0.84),
        voice("ha", [1.5, 1.12], 0.22, 0.72),
        voice("ha", [1.24, 0.76], 0.34, 0.68),
    )
    hello = ACTS["oh-hi-im-munchy-hear-that-rumble-my-tummy-wants-a-snack"]
    intro = [beat(*b) for b in hello[:3]]
    greetings = [
        record("rumble", *intro, beat(*hello[3]), tummy, 95, beat(*hello[4])),
        record(
            "listen",
            *intro,
            voice("listen", [1.2, 0.87], 0.74, 0.68),
            130,
            tummy,
            90,
            voice("that's my tummy", [0.93, 1.34, 0.92, 0.76]),
            giggle,
        ),
    ]
    snacks = [
        record("tickle", voice("that tickles", [1, 1.41, 0.88]), giggle),
        record(
            "manners",
            gulp,
            45,
            voice("oops", [1.39, 0.96], 0.56),
            65,
            voice("excuse me", [0.76, 1.04, 1.37, 0.91], 0.62),
        ),
        record(
            "thanks",
            voice("my tummy says", [0.94, 1.26, 0.9], 0.61),
            55,
            voice("thank you", [0.69, 0.83, 0.67], 0.76),
        ),
        record(
            "belly", gulp, voice("right in the belly", [1.3, 0.92, 0.82, 1.16, 0.7])
        ),
        record(
            "pop",
            voice("that one went", [1.13, 0.82, 1.05], 0.63),
            95,
            pop,
            voice("pop", [1.54, 0.86], 0.59),
        ),
        record(
            "tiny",
            voice("tiny bite", [1.45, 1.28, 1.16], 0.54),
            135,
            voice("big bite", [0.77, 0.95, 0.65], 0.72),
        ),
        record("more", voice("more snacks", [0.87, 1.32, 1.16]), gulp),
        record("again", giggle, voice("again", [0.88, 1.42, 1.22], 0.63)),
        record("big", voice("that was a big one", [1.16, 0.94, 0.74, 1.23, 0.79])),
        record("crunch", voice("what a crunch", [0.81, 1.25, 0.76])),
        record("five", voice("monster high five", [0.8, 0.94, 1.31, 0.82]), pop),
        record("hungry", voice("i'm still hungry", [0.8, 1.32, 1.08, 0.78]), gulp),
    ]
    parties = [
        record(
            "toes",
            voice("look", [1.34, 0.96]),
            60,
            voice("my toes are dancing", [0.87, 1.36, 0.91, 1.26, 0.82]),
            65,
            giggle,
            voice("you rock", [0.89, 1.39, 0.79]),
        ),
        record(
            "dance",
            voice("you did it", [0.88, 1.4, 0.87]),
            85,
            voice("you made my tummy dance", [0.88, 1.22, 0.81, 1.32, 0.79]),
            mix(pop, 70, gulp, 70, pop),
        ),
    ]
    record("look", beat("look", [1.17, 1.52, 0.83], 65))
    record("oh-boy", beat("oh,-boy", [0.83, 1.42, 1.18, 0.77], 80))
    record("yes", beat("yes", [0.87, 1.48, 0.93], 65))
    new = duets()
    MANIFEST.with_name("reactions.json").write_text(
        json.dumps(
            dict(
                greetings=new["greetings"] + greetings,
                snacks=snacks,
                duets=new["duets"],
                parties=new["parties"] + parties,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
