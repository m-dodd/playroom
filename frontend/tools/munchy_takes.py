# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["kokoro>=0.9", "soundfile", "numpy", "torch>=2.4,<2.8"]
# ///
"""Record the beats of Munchy's reactions separately for munchy_monster.py.
Run with the same environment as munchy_voice.py.
"""
import os
from pathlib import Path
os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")
import torch
import soundfile as sf
from kokoro import KPipeline

out = Path(__file__).parent / "munchy-takes"
out.mkdir(exist_ok=True)
torch.set_num_threads(5)
pipe = KPipeline(lang_code="a")
for word in [
    "Hey!", "Who said that?", "Me!", "Your tummy!", "You can talk?", "Yep!",
    "I'm full!", "No you're not!", "Okay!", "One more!", "Are you full?", "Nope!",
    "Hey tummy!", "What?", "Say hi!", "Hi!", "I said hi!", "Hi hi hi!",
    "I ate it!", "I helped!", "Hey, that was mine!", "Too slow!",
    "Did you chew?", "Uh", "Maybe!", "Was that you?", "Maybe...",
    "Just one bite!", "Or two!", "Or ten!", "Incoming!", "Wheeee!",
    "Ta da!", "Where'd it go?", "Down here!", "Do it again!", "Please!",
    "Wait!", "My tummy wants to sing!", "La la la!", "Take a bow!",
    "You did it!", "We did it!", "Snack attack!", "Open wide!", "Wider!",
    "Oh no!", "My tummy's got the hiccups!", "Hic!", "Bless you!", "Thanks!",
    "Guess what?", "I'm hungry!", "Me too!", "A little louder!", "Let's boogie!",
    "I spy", "My belly wants", "Pretty please?", "I'm hungry for", "Can I have", "I want",
    "Oh!", "Hi!", "I'm Munchy!", "Hear that rumble?", "My tummy wants a snack!",
    "You did it!", "My tummy is doing a happy dance!",
    "Wow!", "My favorite!", "A crunchy one!", "Yum!", "More, please?",
    "Munch!", "Chomp!", "Nom!", "So!", "Tasty!", "Yes!", "Level up!",
    "You got a new sticker!", "You found them all!", "Yippee!",
    "Yummy!", "In my tummy!", "Delicious!", "Crunchy!",
    "That tickles!", "Oops!", "Excuse me!", "Right in the belly!",
    "My tummy says", "Thank you!", "Again!", "That's my tummy!", "Oh, boy!",
    "Monster high five!", "That one went", "Pop!",
    "That was a big one!", "I'm still hungry!",
    "My toes are dancing!", "Look!", "You made my tummy dance!",
    "Listen!", "More snacks!",
    "Tiny bite!", "Big bite!", "What a crunch!", "You rock!",
]:
    target = out / (word.lower().replace("?", "").replace("!", "").replace(" ", "-") + ".wav")
    if not target.exists():
        audio = next(pipe(word, voice="af_heart", speed=.93)).audio
        sf.write(target, audio.numpy(), 24000)
        print(word, flush=True)

# A short open vowel for each laugh.
audio = next(pipe.generate_from_tokens("hˈɑ!", voice="af_heart", speed=.82)).audio
sf.write(out / "ha.wav", audio.numpy(), 24000)

