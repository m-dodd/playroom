import { lines, slug, YUM } from './lines.ts';

// Alternate short, familiar bites with surprises. Draw each set without
// replacement so a run of correct answers gives a child something new.
function draw(pool: string[]) {
  const left: string[] = [];
  let previous = '';
  return () => {
    if (!left.length) left.push(...pool);
    let index = Math.floor(Math.random() * left.length);
    if (left[index] === previous) index = (index + 1) % left.length;
    previous = left.splice(index, 1)[0];
    return previous;
  };
}

export function monsterReactions(extra: { greetings: string[], snacks: string[], parties: string[] }) {
  const bites = YUM.map(slug);
  const greeting = slug(lines.hello()[0]);
  const party = slug(lines.party()[0]);
  const hello = draw(extra.greetings);
  const cheer = draw([...extra.parties, party]);
  const quick = draw(bites);
  const joke = draw(extra.snacks);
  let surprise = false;
  return (name: string) => {
    if (name === greeting) return hello();
    if (name === party) return cheer();
    if (!bites.includes(name)) return name;
    surprise = !surprise;
    return surprise ? joke() : quick();
  };
}
