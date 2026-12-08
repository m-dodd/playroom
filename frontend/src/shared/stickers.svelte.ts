// Sticker books: little rewards for things worth celebrating. Each game has
// one book, and every player keeps their own copy of it, on this device.
// Guests share one copy.

export interface Sticker {
  key: string;
  face: string;
  name: string;
  how: string; // shown under a sticker not earned yet
}

/** The owner of a guest's stickers and stats. */
export const GUEST = 'guest';

export interface StickerBook {
  title: string;
  stickers: Sticker[];
  /** Has this player earned this sticker? (reactive) */
  has: (key: string, owner: string) => boolean;
  /** How many of this book's stickers the player has. (reactive) */
  count: (owner: string) => number;
  /** Give a sticker; returns it if it is new (so the game can celebrate), else null. */
  award: (key: string, owner: string) => Sticker | null;
}

// Every book, so a new player can take over stickers saved before there were
// players, and a removed player's stickers can be cleared.
const allBooks: { storageKey: string; drop: (owner: string) => void }[] = [];

/** A sticker book saved under `storageKey:<owner>`. `renameOld` maps keys saved by older versions. */
export function createStickerBook(
  title: string,
  storageKey: string,
  stickers: Sticker[],
  renameOld: (key: string) => string = (key) => key,
): StickerBook {
  // Books load lazily per owner. The cache is plain (loading must not write to
  // reactive state while a page draws); `version` tells the page to redraw.
  const cache = new Map<string, string[]>();
  let version = $state(0);

  function keysOf(owner: string): string[] {
    void version; // track changes
    let keys = cache.get(owner);
    if (!keys) {
      keys = load(owner);
      cache.set(owner, keys);
    }
    return keys;
  }

  function load(owner: string): string[] {
    try {
      const keys: string[] = JSON.parse(localStorage.getItem(`${storageKey}:${owner}`) ?? '[]');
      return keys.map(renameOld);
    } catch {
      return [];
    }
  }

  allBooks.push({
    storageKey,
    drop(owner) {
      cache.delete(owner);
      localStorage.removeItem(`${storageKey}:${owner}`);
      version += 1;
    },
  });

  return {
    title,
    stickers,
    has: (key, owner) => keysOf(owner).includes(key),
    count: (owner) => stickers.filter((sticker) => keysOf(owner).includes(sticker.key)).length,
    award(key, owner) {
      const keys = keysOf(owner);
      if (keys.includes(key)) return null;
      const updated = [...keys, key];
      cache.set(owner, updated);
      localStorage.setItem(`${storageKey}:${owner}`, JSON.stringify(updated));
      version += 1;
      return stickers.find((sticker) => sticker.key === key) ?? null;
    },
  };
}

/** The first player gets the stickers earned before there were players. */
export function adoptOldStickers(owner: string) {
  for (const { storageKey } of allBooks) {
    const old = localStorage.getItem(storageKey);
    if (old === null) continue;
    localStorage.setItem(`${storageKey}:${owner}`, old);
    localStorage.removeItem(storageKey);
  }
}

/** A player was removed: clear their stickers in every book. */
export function forgetStickers(owner: string) {
  for (const book of allBooks) book.drop(owner);
}
