<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import type { HomeProps } from '../../shared/Session.svelte';
  import BoardPicker from './BoardPicker.svelte';
  import { OPPONENTS, STICKERS } from './opponents.svelte';
  import RockPicker from './RockPicker.svelte';
  import { HELPERS, saveSettings, settings } from './settings.svelte';
  import { boardByKey } from './themes';

  // Pockets' menu: the shared menu plus boards, rocks and rocks per pocket.
  let props: HomeProps = $props();
</script>

<Menu
  {...props}
  game="pockets"
  title="Pockets"
  background={boardByKey(settings.board).page}
  {settings}
  save={saveSettings}
  opponents={OPPONENTS}
  helpers={HELPERS}
  book={STICKERS}
>
  {#snippet look()}
    <section>
      <h2>Pick a board</h2>
      <BoardPicker />
    </section>
    <section>
      <h2>Pick your rocks</h2>
      <RockPicker />
    </section>
  {/snippet}

  {#snippet options()}
    <label>
      Rocks per pocket
      <span class="segmented">
        {#each [3, 4, 5, 6] as n (n)}
          <button class:picked={settings.rocksPerPocket === n} onclick={() => ((settings.rocksPerPocket = n), saveSettings())}>
            {n}
          </button>
        {/each}
      </span>
    </label>
  {/snippet}

  {#snippet rules()}
    <li>👆 Pick a pocket on your side. Its rocks are dropped one by one into the next pockets, going around the board.</li>
    <li>🏠 Your store is the big pocket on your right. Rocks there are your points.</li>
    <li>🎉 If your last rock lands in your store, you get a free turn!</li>
    <li>💥 If your last rock lands in an empty pocket on your side, you steal it plus all the rocks across from it.</li>
    <li>🏁 When one side runs out of rocks, the game ends. Most rocks in their store wins!</li>
  {/snippet}
</Menu>
