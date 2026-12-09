<script lang="ts">
  import Menu from '../../shared/Menu.svelte';
  import Rules from './Rules.svelte';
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
  {Rules}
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
</Menu>
