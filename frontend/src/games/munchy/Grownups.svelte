<script lang="ts">
  // For grown-ups: what he knows, what he's learning, and how Munchy talks.
  import { isKnown, letterOrder, LETTER_KNOWN, NUMBERS, PICTURES, readyWords, score, summary, WORDS, type Progress } from './learn';
  import { applyVoice, save, settings, zedByDefault } from './store.svelte';
  import { hasRecordings, say, voices } from './speech';
  import { lines } from './lines';

  let { progress, name, reset }: { progress: Progress; name: string; reset: () => void } = $props();
  let count = $derived(summary(progress));
  let all = $state(voices());
  let confirm = $state(false);
  $effect(() => {
    const update = () => (all = voices());
    speechSynthesis?.addEventListener?.('voiceschanged', update);
    return () => speechSynthesis?.removeEventListener?.('voiceschanged', update);
  });
  const level = (item: string) => (isKnown(progress, item) ? 'known' : item in progress.skills ? 'learning' : 'new');
  let order = $derived(letterOrder(name));
  let nextWords = $derived(readyWords(progress).filter(([word]) => !(('W:' + word) in progress.skills)).length);

  function test() {
    save();
    applyVoice();
    say([...lines.hello(), ...lines.find('U:B', 1), ...lines.praise('U:B', 6)]);
  }
  let zed = $state(String(settings.zed ?? zedByDefault()));
</script>

<div class="grown">
  <h2>For grown-ups</h2>
  <p class="lead">Munchy starts with the letters in {name || 'the player'}'s name, then teaches the rest a few at a time.
    A first-try answer adds a point. A miss takes one away. Letters and picture matches take {LETTER_KNOWN} points to learn.
    Numbers and words take 4.</p>

  <div class="key"><span class="known">learned</span><span class="learning">learning</span><span class="new">not yet</span></div>

  <h3>Big letters · {count.upper} learned, {count.upperLearning} learning</h3>
  <div class="grid">
    {#each order as letter}<span class={level('U:' + letter)} title="score {Math.max(0, score(progress, 'U:' + letter))} of 5">{letter}</span>{/each}
  </div>
  <h3>Little letters · {count.lower} learned, {count.lowerLearning} learning</h3>
  {#if count.upper < 8}<p class="note">Little letters start after 8 big letters are learned.</p>{/if}
  <div class="grid">
    {#each order as letter}<span class={level('L:' + letter.toLowerCase())}>{letter.toLowerCase()}</span>{/each}
  </div>
  <h3>First letters of picture words · {count.pictures} learned, {count.picturesLearning} learning</h3>
  <p class="note">Picture questions have their own scores. A missed picture never takes away a letter or locks a word.</p>
  <div class="grid words">
    {#each order.filter(letter => letter !== 'X') as letter}
      <span class={level('P:' + letter)} title={PICTURES[letter][0]}>{PICTURES[letter][1]} {letter}</span>
    {/each}
  </div>
  <h3>Numbers · {count.numbers} learned, {count.numbersLearning} learning</h3>
  <div class="grid">
    {#each NUMBERS as n}<span class={level('N:' + n)}>{n}</span>{/each}
  </div>
  <h3>Words · {count.words} learned, {count.wordsLearning} learning</h3>
  <p class="note">Words open after 3 can be built from learned big letters ({nextWords} ready to meet now).</p>
  <div class="grid words">
    {#each WORDS.filter(([word]) => ('W:' + word) in progress.skills) as [word, face]}<span class={level('W:' + word)}>{face} {word}</span>{/each}
  </div>

  <h3>Tips</h3>
  <ul>
    <li>One snack time takes about three minutes. Short and often beats long and rare.</li>
    <li>Sit with him for the first few. Say the letters together and cheer when Munchy eats.</li>
    <li>Point out the letters he's learning on signs, cereal boxes and books.</li>
    <li>Say the first sound together, like “mmm” for moon. After one miss, Munchy shows and says the first letter. Tap the picture to hear it again.</li>
  </ul>

  <h3>Munchy's voice</h3>
  {#if hasRecordings()}
    <label class="row"><input type="checkbox" bind:checked={settings.recorded} onchange={save} /> Use Munchy's recorded voice (recommended)</label>
    {#if settings.recorded}
      <label class="row">Voice
        <select bind:value={settings.monster} onchange={save}>
          <option value={true}>Munchy the monster</option>
          <option value={false}>Gentle voice</option>
        </select>
      </label>
    {/if}
  {/if}
  <div class="row">
    <label>Say Z as
      <select bind:value={zed} onchange={() => { settings.zed = zed === 'true'; save(); }}>
        <option value="true">"zed"</option><option value="false">"zee"</option>
      </select>
    </label>
    <button class="pill" onclick={test}>🔊 Test</button>
  </div>
  <p class="note">{hasRecordings() && settings.recorded
    ? 'Munchy\'s lines are recorded ahead of time, so no internet is needed. The browser voice below fills in any line that has no recording.'
    : 'Munchy is using a voice built into this browser. In Edge, the voices marked "Natural" sound the friendliest.'}</p>
  <div class="row">
    <select bind:value={settings.voice} onchange={save}>
      <option value="">Browser voice: automatic</option>
      {#each all as v (v.voiceURI)}<option value={v.voiceURI}>{v.name} ({v.lang})</option>{/each}
    </select>
    <label>Browser voice speed <input type="range" min=".6" max="1.2" step=".05" bind:value={settings.rate} onchange={save} /></label>
  </div>
  <label class="row"><input type="checkbox" bind:checked={settings.effects} onchange={save} /> Sound effects</label>

  <h3>Start over</h3>
  <button class="pill" onclick={() => (confirm ? (reset(), (confirm = false)) : (confirm = true))}>
    {confirm ? 'Tap again to clear progress' : 'Clear progress'}
  </button>
</div>

<style>
  .grown { text-align: left; font-weight: 600; }
  h2 { margin: 0 0 6px; }
  h3 { margin: 18px 0 6px; }
  .lead, .note, li { font-size: 15px; line-height: 1.4; }
  .note { color: #75608f; margin: 4px 0; }
  .grid { display: flex; flex-wrap: wrap; gap: 5px; }
  .grid span { min-width: 34px; padding: 4px 6px; text-align: center; border-radius: 10px; font-size: 20px; font-weight: 800; box-sizing: border-box; }
  .words span { font-size: 16px; }
  .known { background: #9ee6a8; color: #12512a; }
  .learning { background: #ffe08a; color: #6b4a00; }
  .new { background: #eee8f4; color: #a497b3; }
  .key { display: flex; gap: 8px; font-size: 14px; }
  .key span { padding: 2px 10px; border-radius: 8px; }
  .row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin: 6px 0; }
  select { max-width: 100%; font: inherit; padding: 6px; border-radius: 10px; }
</style>
