// Things about the two players that every game shares.

/** Each player's colour: bottom (player 0) blue, top (player 1) pink. */
export const PLAYER_COLORS = ['#2f7bff', '#ff4f9a'] as const;

/** What the computer opponent says when things happen. */
export const REACTIONS = {
  theySteal: ['Yum! 😋', 'Mine now! 😜', 'Hee hee! 🤭'],
  youSteal: ['Hey!! 😱', 'Oh no! 😵', 'My rocks! 😭'],
  youFreeTurn: ['Ooh, nice! 😮', 'Sneaky! 🤨', 'Wow! 😲'],
  theyFreeTurn: ['Again! 😎', 'One more go! 🤩'],
  youCapture: ['Hey!! 😱', 'Oh no! 😵', 'Not my piece! 😭'],
  theyCapture: ['Gotcha! 😜', 'Hee hee! 🤭', 'Yoink! 😋'],
  youCrown: ['A king?! 😲', 'Uh oh... 😬'],
  theyCrown: ['King me! 👑😎', 'Bow down! 🤴'],
  youBlock: ['Hey! I wanted that! 😤', 'Blocked?! 😲', 'Aww! 😩'],
  theyBlock: ['Not so fast! 🛡️', 'Nope! 😎', 'Saw that! 🤓'],
  youStuck: ['Hee hee! 🤭', 'Unlucky! 😜'],
  theyStuck: ['Oh no! 😵', 'Aww! 😭', 'Not that number! 😩'],
  youAllOpen: ['WOW! 😲', 'Every door?! 🤯'],
  theyAllOpen: ['All open! 😎', 'Ta-da! 🥳'],
  youPair: ['Good memory! 🧠', 'You found one! 👏', 'How did you know?! 😲'],
  theyPair: ['Got one! 😎', 'I remembered! 🧠', 'Ha! A pair! 🃏'],
};
export type ReactionKind = keyof typeof REACTIONS;

export function randomLine(lines: string[]): string {
  return lines[Math.floor(Math.random() * lines.length)];
}
