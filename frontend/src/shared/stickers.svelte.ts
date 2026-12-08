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

// Every book, so a removed player's stickers can be cleared.
const allBooks: { drop: (owner: string) => void }[] = [];

// Stickers earned before there were players belonged to nobody in particular,
// so when players arrived every book started again from empty. This runs once
// per browser; bump the number to wipe every sticker book again.
const STICKER_RESET = 1;
const RESET_KEY = 'playroom-sticker-reset';

function resetOldStickers() {
  if (Number(localStorage.getItem(RESET_KEY) ?? 0) >= STICKER_RESET) return;
  const bookKeys = Object.keys(localStorage).filter((key) => /-stickers(:|$)/.test(key));
  for (const key of bookKeys) localStorage.removeItem(key);
  localStorage.setItem(RESET_KEY, String(STICKER_RESET));
}

resetOldStickers();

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

/** A player was removed: clear their stickers in every book. */
export function forgetStickers(owner: string) {
  for (const book of allBooks) book.drop(owner);
}
