<script lang="ts">
  import { onMount } from 'svelte';
  import { friend, movies } from './adventure';
  import Pet from './Pet.svelte';
  import Bee from './Bee.svelte';
  import * as sound from '../../shared/sound';

  let { id, onclose }: { id: number; onclose: () => void } = $props();
  let pet = $derived(friend(id));
  let scene = $derived(pet.movie);
  const rainbow = ['#ff7198', '#ffa357', '#ffe362', '#81e2a0', '#7bc7ff', '#b893ff'];
  const sky = ['#99e6ff', '#33265f', '#84dafa', '#2eb9cf', '#23365e', '#addefa', '#44305e', '#91eaff'];
  const hills = ['#7bd585','#6657a7','#fff','#ffdb95','#30637c','#ecfcff','#765494','#75d9ac'];
  const ground = ['#bee775','#9881d8','#ddecff','#fbbb8e','#29435d','#fff','#574282','#b5ec74'];
  const duration = 7;
  let t = $state(0);
  let frame = 0;

  function play() {
    cancelAnimationFrame(frame);
    const start = performance.now();
    let chimed = false;
    function draw(now: number) {
      t = Math.min(duration, (now - start) / 1000);
      if (t >= 3.6 && !chimed) {
        sound.sticker();
        chimed = true;
      }
      if (t < duration) frame = requestAnimationFrame(draw);
    }
    frame = requestAnimationFrame(draw);
  }

  onMount(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) t = duration;
    else play();
    return () => cancelAnimationFrame(frame);
  });

  function ease(start: number, end: number) {
    const p = Math.max(0, Math.min(1, (t - start) / (end - start)));
    return p * p * (3 - 2 * p);
  }
  let pop = $derived(ease(3.1, 3.7));
  let fly = $derived(ease(0, 5.7));
  let bob = $derived(6 * Math.sin(t * 4));
</script>

<div class="theater">
  <h2>🎬 {movies[scene]}</h2>
  <svg viewBox="0 0 720 340" aria-label={movies[scene]} role="img" style:background={sky[scene]}>
    {#if scene === 1 || scene === 4}
      <circle cx="585" cy="74" r="48" fill="#ffe99b"/>
      <circle cx="565" cy="57" r="46" fill={sky[scene]}/>
      {#each Array(46) as _, i}
        <circle cx={(i*113+27)%720} cy={(i*73+19)%335} r={2+Math.sin(t*3+i)} fill="white"/>
      {/each}
    {:else if scene === 6}
      {#each Array(14) as _, i}
        <path d="M{i*55-45} 0l47 {48+(i*139)%86}L{i*55+57} 0" fill={i%2 ? '#64458a' : '#77559c'}/>
        <path d="M{i*55-38} 315l35 -{40+(i*153)%85}L{i*55+43} 315" fill="#916bc2"/>
      {/each}
    {:else if scene === 3}
      {#each Array(25) as _, i}
        <circle cx={(i*291)%720 + Math.sin(t+i)*12} cy={360-(i*71+t*55)%390} r={4+i%10} fill="#fff3" stroke="#fffa" stroke-width="2"/>
      {/each}
      {#each [0,1,2] as i}
        <g transform="translate({800+85*i-t*160} {68+35*i+10*Math.sin(t*4+i)})" fill={rainbow[i]}>
          <ellipse rx="30" ry="16"/><path d="M21 0L46 -16V16Z"/><circle cx="-16" cy="-3" r="4" fill="#452d65"/>
        </g>
      {/each}
    {:else}
      <circle cx="604" cy="70" r="45" fill="#fff393"/>
      {#if scene === 2}
        {#each rainbow as color,i}
          <path d="M{60+16*i} 300a{300-16*i} {260-16*i} 0 0 1 {600-32*i} 0" fill="none" stroke={color} stroke-width="17" pathLength="1" stroke-dasharray="1" stroke-dashoffset={1-ease(.6,4.3)}/>
        {/each}
      {/if}
      {#each [[52,87],[352,31],[548,162]] as [x,y]}
        <g transform="translate({x-t*8} {y})" fill="#fffd"><rect width="133" height="38" rx="19"/><circle cx="56" r="28"/><circle cx="90" cy="9" r="22"/></g>
      {/each}
    {/if}
    <path d="M0 260Q130 220 320 265T720 236V340H0Z" fill={hills[scene]}/>
    <path d="M0 306Q215 324 470 285T720 302V340H0Z" fill={ground[scene]}/>

    {#if scene === 0}
      <svg x={-140+360*ease(0,1.6)+72*ease(2,2.5)-105*ease(2.5,3.6)} y={65+bob+68*ease(2,2.5)-68*ease(2.5,3.6)} width="120" height="104"><Bee happy={t>3}/></svg>
      <g transform="rotate({(1-pop)*Math.sin(t*20)*t*3} 360 291)" stroke="#693c62" stroke-width="5">
        <path d="M286 206C310 66 410 66 434 206L398 191L360 213L320 188Z" fill="#fff6c6" transform="translate({pop*180} {-pop*310}) rotate({pop*90} 360 180)"/>
        <path d="M286 206L320 188L360 213L398 191L434 206C450 324 270 324 286 206Z" fill="#fff6c6"/>
        <circle cx="330" cy="228" r="13" fill="#ff9d96" stroke="none"/><circle cx="383" cy="255" r="20" fill="#9ae5df" stroke="none"/>
      </g>
      <g transform="translate(360 {206-44*pop-58*Math.abs(Math.sin((t-3.1)*4))*pop}) scale({pop})">
        <svg x="-88" y="-90" width="176" height="180"><Pet {id} happy={t>4.5}/></svg>
      </g>
    {:else if scene === 1}
      {@const x = -130 + 595*fly}
      {@const y = 212 - 75*Math.sin(fly*9) + bob}
      <g transform="translate({x} {y}) rotate({-22*Math.cos(fly*9)})">
        {#each rainbow as color,i}
          <path d="M-25 {i*9-18}h-520" stroke={color} stroke-width="10" />
        {/each}
        <svg x="-67" y="-132" width="134" height="137"><Pet {id} happy={t>3.5}/></svg>
        <path d="M0 -60L23 -20L69 -15L36 16L44 61L0 39L-44 61L-36 16L-69 -15L-23 -20Z" fill="#ffdd4b" stroke="#fff9a1" stroke-width="10" stroke-linejoin="round"/>
      </g>
    {:else if scene === 2}
      <g transform="translate({130+280*fly} {470-271*ease(0,3.6)+bob}) rotate({7*Math.sin(t*3)})">
        {#each [-1,0,1] as i}
          <path d="M0 0L{i*61} -95" stroke="#63456d" stroke-width="3"/>
          <ellipse cx={i*61} cy={-126+Math.abs(i)*22} rx="38" ry="47" fill={rainbow[2+i*2]} stroke="white" stroke-width="4"/>
          <ellipse cx={i*61-14} cy={-142+Math.abs(i)*22} rx="7" ry="12" fill="#fffc"/>
        {/each}
        <svg x="-67" y="-61" width="134" height="137"><Pet {id} happy={t>3.5}/></svg>
      </g>
    {:else if scene === 3}
      <g transform="translate({-120+416*fly} {24+113*fly+bob}) rotate({22-22*fly})">
        <svg width="153" height="157"><Pet {id} happy={t>4}/></svg>
      </g>
      <g transform="translate(527 266)" stroke="#86508a" stroke-width="5" fill="#ff98b7">
        <path d="M-77 0Q-16 -90 78 0Z" transform="rotate({pop*82} 78 0)"/>
        <circle cy={-80*pop} r={27*pop} fill="#fff8e4"/>
        <path d="M-77 0Q0 88 78 0Z"/>
      </g>
    {:else if scene === 4}
      <g transform="translate(360 295) rotate({12*Math.sin(t*5)})">
        <svg x="-92" y={-180-Math.abs(bob)*4} width="184" height="188"><Pet {id} happy={t>3.5}/></svg>
      </g>
      {#each Array(36) as _, i}
        {@const a = i*Math.PI/18}
        {@const heart = ease(2.4,4.9)}
        {@const x = 360 + (1-heart)*335*Math.sin(2*t+a) + heart*243*Math.sin(a)**3}
        {@const y = 161 + (1-heart)*135*Math.cos(3*t+a*4) - heart*8.9*(13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a))}
        <circle cx={x} cy={y} r={15+5*Math.sin(t*4+i)} fill="#fff67844"/>
        <circle cx={x} cy={y} r="6" fill="#fff79c"/>
      {/each}
    {:else if scene === 5}
      <g transform="translate({-156+367*ease(0,3.4)} {114+bob})">
        <svg width="158" height="163"><Pet {id} happy={t>3}/></svg>
      </g>
      <g transform="translate({-20+486*ease(0,3.4)} 223)">
        <circle r="77" fill="white" stroke="#79b6d4" stroke-width="4"/>
        <g transform="translate(0 {-120-320*(1-ease(2.6,3.6))+bob})">
          <circle r="59" fill="white" stroke="#79b6d4" stroke-width="4"/>
          <circle cx="-24" cy="-7" r="6" fill="#3b2c4c"/><circle cx="23" cy="-7" r="6" fill="#3b2c4c"/>
          <path d="M-8 1L-48 14L-6 12Z" fill="#ff8d38"/>
          <path d="M-15 22q13 17 32 -3" fill="none" stroke="#3b2c4c" stroke-width="6" stroke-linecap="round"/>
          <path d="M-54 46Q0 67 54 46" fill="none" stroke="#ff528c" stroke-width="23" stroke-linecap="round"/>
        </g>
      </g>
      {#each Array(63) as _,i}
        <circle cx={(i*137)%720+bob} cy={(i*73+t*74)%340} r={i%4+2} fill="white"/>
      {/each}
    {:else if scene === 6}
      {@const size = ease(1.7,3.8)}
      <g transform="translate({-120+356*ease(0,2.1)} {143+bob}) rotate({-10*size})">
        <svg width="154" height="157"><Pet {id} happy={t>3.5}/></svg>
      </g>
      {#each Array(12) as _, i}
        <path transform="translate(500 {264-116*size}) rotate({30*i+t*20}) scale({size})" d="M-8 -98L0 -238L8 -98Z" fill="#ffeaa055"/>
      {/each}
      <g transform="translate(500 {264-116*size+bob}) scale({.2+size})">
        <path d="M-80 -24L-42 -66H42L80 -24L0 66Z" fill="#60f4fa" stroke="#fff" stroke-width="6"/>
        <path d="M-80 -24H80L0 66Z" fill="#3baae2"/>
        <path d="M-33 -24L0 -66L33 -24L0 66Z" fill="#b6ffff"/>
      </g>
    {:else}
      {@const lift = 270 - ease(.2,4.1)*117}
      <path d="M360 346V{lift}" stroke="#368f69" stroke-width="22"/>
      <path d="M360 301Q291 210 196 241Q250 324 360 301M360 309Q464 239 517 265Q459 329 360 309" fill="#47bd74"/>
      <g transform="translate(360 {lift}) scale({.1+ease(1.5,3.5)})">
        {#each Array(12) as _, i}
          <ellipse cy="-78" rx="35" ry="53" fill={rainbow[i%6]} transform="rotate({30*i+t*15})"/>
        {/each}
        <circle r="78" fill="#fff394"/>
        <g transform="scale({pop})">
          <svg x="-63" y="-68" width="126" height="130"><Pet {id} happy={t>4}/></svg>
        </g>
      </g>
    {/if}
    {#each Array(18) as _, i}
      {@const r = 185 * ease(3.5,4.8)}
      <path transform="translate({360+1.6*r*Math.cos(i*2.4)} {160+r*Math.sin(i*2.4)}) scale({pop*(1-ease(4.2,5.3))})" d="M0 -17L5 -4L13 0L5 4L0 17L-5 4L-13 0L-5 -4Z" fill="#fff7a1"/>
    {/each}
  </svg>
  <p>{t < 3.6 ? 'Who’s coming to play?' : `Meet ${pet.title}!`}</p>
  <button class="pill" onclick={play}>↻ Replay</button>
  <button class="big" onclick={onclose}>{t >= duration ? 'Continue ▶' : 'Skip ▶'}</button>
</div>

<style>
  .theater { width: min(100%, 820px); margin: auto; background: #392659; border: 5px solid white; padding: 14px; border-radius: 32px; box-sizing: border-box; color: white; }
  h2, p { margin: 0 0 12px; font-size: clamp(20px, 3.4vh, 32px); }
  .theater > svg { width: 100%; display: block; border-radius: 20px; margin-bottom: 14px; }
  button { margin: 4px 6px 12px; }
</style>
