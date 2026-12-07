// Sticker books: little rewards for things worth celebrating, one book per game,
// kept on this device.

export interface Sticker {
  key: string;
  face: string;
  name: string;
  how: string; // shown under a sticker not earned yet
}

export interface StickerBook {
  title: string;
  stickers: Sticker[];
  /** Has this sticker been earned? (reactive) */
  has: (key: string) => boolean;
  /** Give a sticker; returns it if it is new (so the game can celebrate), else null. */
  award: (key: string) => Sticker | null;
}

/** A sticker book saved under `storageKey`. `renameOld` maps keys saved by older versions. */
export function createStickerBook(
  title: string,
  storageKey: string,
  stickers: Sticker[],
  renameOld: (key: string) => string = (key) => key,
): StickerBook {
  const earned: { keys: string[] } = $state({ keys: load() });

  function load(): string[] {
    try {
      const keys: string[] = JSON.parse(localStorage.getItem(storageKey) ?? '[]');
      return keys.map(renameOld);
    } catch {
      return [];
    }
  }

  return {
    title,
    stickers,
    has: (key) => earned.keys.includes(key),
    award(key) {
      if (earned.keys.includes(key)) return null;
      earned.keys = [...earned.keys, key];
      localStorage.setItem(storageKey, JSON.stringify(earned.keys));
      return stickers.find((sticker) => sticker.key === key) ?? null;
    },
  };
}
