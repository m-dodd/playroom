<script lang="ts">
  // How to play Spark Valley, for the menu and the game screen (shared/RulesPopup.svelte).
  // Written for someone who has never played this kind of game: the goal first,
  // then one round step by step, then the finer rules.
</script>

<li>
  <b>🎯 The goal:</b> you run an electric company. Wire up towns, then light as many as you can. When the game
  ends, <b>the company that lit the most towns wins</b> (most money breaks a tie).
</li>
<li>
  <b>🔁 A round has four parts:</b> 1) <b>Auction</b> power stations. 2) Buy <b>fuel</b>. 3) <b>Wire</b> new towns.
  4) <b>Pay day</b>: light towns and get paid. Then a new round starts.
</li>
<li>
  <b>🏭 1. Auction:</b> companies are ranked by towns wired (ties: the best station). First place goes first.
  On your turn pick a station from the market (the cheapest few) to put up for auction: it starts at its number
  in 💰. The others then bid more, one after another, or fold. Highest bid wins. <b>You may buy one station per
  round</b>, and you can <b>pass</b> (not in round 1). You can own 3 stations; a 4th replaces your lowest.
</li>
<li>
  <b>💡 What a station does:</b> the card shows its fuel and how many towns it lights. Burning 2🪨 to light 3 towns
  means it needs 2 coal that pay day. 🌬️ wind stations are free to run. Each station stores up to <i>twice</i> what
  one run burns.
</li>
<li>
  <b>⛽ 2. Fuel:</b> last place buys first. There are four fuels: 🪨 coal, 🛢️ oil, 🗑️ junk, ⚛️ atoms. The
  next unit costs the price shown; as the market runs low, it gets dearer. Only buy what you will burn. Each pay
  day the market restocks a little.
</li>
<li>
  <b>🔌 3. Wiring:</b> last place goes first. Tap a glowing town to wire it. You pay <b>10</b> for the town, plus
  the lines from your nearest town to it (the numbers on the lines; your first town has no lines to pay). A town
  holds one company at first.
</li>
<li>
  <b>💡 4. Pay day:</b> your stations burn fuel to light towns (the best choice is made for you, you can't
  light more towns than you have wired). You are paid for towns lit: 10 for none, 22 for one, 33 for two...
  more for each extra town.
</li>
<li>
  <b>🔥 Step 2:</b> when someone wires 7 towns (or every town is taken), a second company may share each town
  (for 15 plus lines), and six stations can be picked at once. The cheapest station is scrapped.
</li>
<li>
  <b>🏁 The end:</b> the round after someone wires <b>13 towns</b> (<b>15</b> with two rivals), pay day is the
  last. Stations numbered at or below the biggest company's town count are scrapped as too small.
</li>
<li>
  <b>🧠 Tips:</b> get stations that light more towns than you have wired. Don't wire towns you can't light. Cash
  you can't use is wasted: spend it on better stations. Hint 💡 shows what the Dragon would do.
</li>
