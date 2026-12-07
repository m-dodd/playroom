// Choices remembered between visits, one saved set per game.

export type Speed = 'slow' | 'normal' | 'fast';

/** Milliseconds between animation steps (one rock dropped, one hop of a jump). */
export const STEP_DELAY_MS: Record<Speed, number> = { slow: 400, normal: 240, fast: 120 };

/**
 * A reactive settings object saved in localStorage under `storageKey`.
 *
 * `migrate` gets the raw saved object (possibly from an older version) and the
 * merged settings, and may fix them up before use.
 */
export function persistedSettings<T extends object>(
  storageKey: string,
  defaults: T,
  migrate?: (saved: Record<string, unknown>, merged: T) => void,
): { settings: T; save: () => void } {
  const settings: T = $state(load());

  function load(): T {
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey) ?? '{}');
      const merged = { ...defaults, ...saved };
      migrate?.(saved, merged);
      return merged;
    } catch {
      return { ...defaults };
    }
  }

  return { settings, save: () => localStorage.setItem(storageKey, JSON.stringify(settings)) };
}
