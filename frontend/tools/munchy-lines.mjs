// Prints every line Munchy says as JSON, for munchy_voice.py.
// Run from frontend: node tools/munchy-lines.mjs
import { allLines, slug } from '../src/games/munchy/lines.ts';

const lines = allLines();
const slugs = new Map();
for (const line of lines) {
  const name = slug(line);
  if (slugs.has(name) && slugs.get(name) !== line) console.error(`Same file for "${line}" and "${slugs.get(name)}"`);
  slugs.set(name, line);
}
console.log(JSON.stringify([...slugs].map(([name, line]) => ({ name, line }))));
