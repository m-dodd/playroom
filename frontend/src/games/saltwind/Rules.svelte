<script lang="ts">
  // How to play Saltwind, for the menu and the game screen (shared/RulesPopup.svelte).
  // Written for someone who has never played this kind of game: the goal and the
  // points first, then one turn step by step, then the finer rules.
</script>

<li>
  <b>🎯 The goal: be first to 10 points.</b> You score points by building on the island. Everything else
  (dice, cards, trading) is about getting the cards you need to build.
</li>
<li>
  <b>⭐ Points:</b> each village 🛖 = 1 point. Each town 🏰 = 2 points (a town replaces one of your villages, so
  upgrading adds 1). Longest trail 🛤️ (5+ trail pieces in a row) = 2 points. Grand fleet ⚓ (play 3+ captain
  charts) = 2 points. Treasure charts 💎 = 1 point each.
</li>
<li>
  <b>🛤️ What trails are for:</b> trails are your roads. A new village can only go at the end of one of your own
  trails, so trails are how you reach new corners of the island. Villages need an empty corner between them, so
  it usually takes 2 trails to reach the next village spot. Only one trail fits on each side, so your trails also
  block rivals from getting somewhere first. A single trail scores nothing, but the longest unbroken trail on the
  island (5 or more) is worth 2 points.
</li>
<li>
  <b>🌾 Where cards come from:</b> each tile has a number. When the dice roll that number, every village touching
  that tile gets 1 card of its kind (a town gets 2). That's for <i>everyone</i>, on every player's roll. So build
  villages touching good numbers: 6 and 8 come up most, then 5 and 9; 2 and 12 hardly ever (more dots = more often).
</li>
<li>
  <b>🔁 Your turn:</b> 1) press 🎲 <b>Roll</b>, and everyone collects. 2) Spend: build, trade, buy a chart, as much
  as your cards allow. 3) Press <b>End turn</b>.
</li>
<li>
  <b>🔨 What things cost:</b> trail 🛤️ = 🌲🧱. Village 🛖 = 🌲🧱🐟🌾. Town 🏰 = 🌾🌾🪨🪨🪨. Chart 📜 = 🐟🌾🪨. The
  build buttons show what you're missing.
</li>
<li>
  <b>📍 Where you can build:</b> a village goes on a corner where tiles meet, at the end of one of your trails,
  and never right next to another village (leave at least one empty corner between). A trail goes along a tile's
  edge, joined to your own village or trail.
</li>
<li>
  <b>🏁 The start:</b> everyone places 2 free villages, each with a trail, going round the table and back. Your
  second village gives you one card from each tile it touches, to get you going.
</li>
<li>
  <b>🤝 Trading:</b> missing a card? Press Trade. The bank gives you 1 card for 4 of the same kind (3 or even 2
  if you have a village on a harbor ⚓ by the coast). Or offer cards to the other players: they say yes or no.
</li>
<li>
  <b>⛈️ Rolling a 7:</b> no tile pays. Anyone holding more than 7 cards throws away half, so spend your cards
  rather than hoard them. Whoever rolled moves the storm onto a tile (that tile stops paying until it moves) and
  steals a card from a player with a village there.
</li>
<li>
  <b>📜 Charts</b> (bought cards, usable from your next turn, one per turn): ⚓ Captain moves the storm and steals.
  🥾 Trailblazer = 2 free trails. 🎁 Bounty = take any 2 cards. 🚫 Embargo = name a resource and everyone gives you
  all of theirs. 💎 Treasure = a secret point.
</li>
<li>
  <b>💡 First game tips:</b> put your first villages on 6s, 8s and 5s, touching different resources. Early on,
  build trails toward a good open corner and build villages there (each one also brings in more cards). Later,
  turn villages into towns: that's how most of the 10 points come. Stuck? Press 💡 Hint.
</li>
