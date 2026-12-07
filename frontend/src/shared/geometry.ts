// Where things are on screen, so effects can land on them.

import type { Point } from './Effects.svelte';

/**
 * The centre of the element matching `selector` inside `root`'s game screen.
 *
 * Search from the game's own root: several games can be mounted at once (the
 * others hidden), and a page-wide search could find a hidden twin.
 */
export function centreOf(root: Element | undefined, selector: string): Point {
  const screen = root?.closest('.game') ?? root;
  const rect = screen?.querySelector(selector)?.getBoundingClientRect();
  if (!rect || rect.width === 0) return { x: window.innerWidth / 2, y: window.innerHeight / 2 };
  return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
}
