<script lang="ts">
  import { friend } from './adventure';

  let { id, happy = false }: { id: number; happy?: boolean } = $props();
  let pet = $derived(friend(id));
  const ink = '#432d52';
</script>

<svg viewBox="0 0 180 184" role="img" aria-label={pet.title} stroke={ink} stroke-width="5" stroke-linejoin="round" stroke-linecap="round">
  <g fill={pet.color}>
    <ellipse cx="90" cy="141" rx="42" ry="36" />
    <ellipse cx="90" cy="146" rx="26" ry="25" fill="#fff7e5" stroke="none" />
    {#each [false, true] as flip}
      <g transform={flip ? 'translate(180 0) scale(-1 1)' : ''}>
        <ellipse cx="57" cy="165" rx="18" ry="14" />
        <path d="M60 134Q27 105 24 128Q24 147 51 148" />
        {#if pet.kind === 'Bunny'}
          <ellipse cx="59" cy="45" rx="19" ry="42" transform="rotate(-17 59 45)" />
          <ellipse cx="59" cy="45" rx="9" ry="30" fill="#ff8f9c" stroke="none" transform="rotate(-17 59 45)" />
        {:else if pet.kind === 'Kitten' || pet.kind === 'Fox'}
          <path d="M26 85Q15 7 32 15L79 49" />
          <path d="M36 62L34 31L58 51" fill="#ff9599" stroke="none" />
        {:else if pet.kind !== 'Puppy'}
          <circle cx="39" cy="56" r="26" fill={pet.kind === 'Panda' ? ink : pet.color} />
          <circle cx="39" cy="56" r="13" fill="#ffa1a9" stroke="none" />
        {/if}
      </g>
    {/each}
    <path d="M90 39C5 39 -9 145 90 138C189 145 175 39 90 39Z" />
    {#if pet.kind === 'Fox'}
      <path d="M24 97Q56 76 90 116Q120 77 156 97Q146 142 90 135Q34 140 24 97" fill="#fff7e5" stroke="none" />
    {/if}
    {#each [false, true] as flip}
      <g transform={flip ? 'translate(180 0) scale(-1 1)' : ''}>
        {#if pet.kind === 'Puppy'}
          <path d="M48 50Q4 31 6 97Q15 130 31 99Z" fill="#85535d" />
        {:else if pet.kind === 'Kitten'}
          <path d="M33 104L8 100M34 111L11 119" stroke-width="3" />
        {:else if pet.kind === 'Panda'}
          <ellipse cx="61" cy="88" rx="19" ry="22" fill={ink} />
        {/if}
        <ellipse cx="49" cy="107" rx="11" ry="6" fill="#ff7f93" stroke="none" />
        {#if happy}
          <path d="M53 90q9 -14 18 0" fill="none" stroke={pet.kind === 'Panda' ? 'white' : ink} />
        {:else}
          <ellipse cx="62" cy="88" rx="8" ry="11" fill={ink} stroke="none" />
          <circle cx="65" cy="84" r="3.5" fill="white" stroke="none" />
        {/if}
      </g>
    {/each}
    <path d="M84 99Q90 96 96 99L90 104Z" fill={ink} />
    <path d="M77 108Q82 118 90 106Q98 118 103 108" stroke-width="4" fill="none" />
    <path d="M90 134L68 127Q58 138 68 149L90 140L112 149Q122 138 112 127Z" fill={pet.bow} stroke-width="3" />
    <circle cx="90" cy="138" r="6" fill="#ffd75b" stroke-width="3" />
  </g>
</svg>

<style>
  svg { display: block; width: 100%; }
</style>
