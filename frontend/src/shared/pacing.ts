// Timing for animations that can be paused (menu or settings open).

export const wait = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/**
 * A `sleep` that also holds while `isHolding()` is true, so nothing moves
 * unseen while the menu or the settings sheet covers the board. Every pause
 * in a game's animation goes through one of these.
 */
export function pausableSleep(isHolding: () => boolean) {
  return async (ms: number) => {
    await wait(ms);
    while (isHolding()) await wait(120);
  };
}
