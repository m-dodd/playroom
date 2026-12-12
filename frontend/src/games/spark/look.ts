// What Spark Valley's things are called and how they look.

export interface Fuel {
  name: string;
  icon: string;
  color: string;
}

// Same order as the server: coal, oil, junk, atoms. Wind (4) needs no fuel.
export const FUELS: Fuel[] = [
  { name: 'Coal', icon: '🪨', color: '#4a4a52' },
  { name: 'Oil', icon: '🛢️', color: '#8a5a2b' },
  { name: 'Junk', icon: '🗑️', color: '#5f8f3f' },
  { name: 'Atoms', icon: '⚛️', color: '#a44bd1' },
];
export const WIND = 4;
export const WIND_LOOK = { name: 'Wind', icon: '🌬️', color: '#3ba9d9' };

/** station number -> [fuel, burned per run, towns it lights]. Same table as the server. */
export const STATIONS: Record<number, [number, number, number]> = {
  3: [1, 2, 1], 4: [0, 2, 1], 5: [2, 2, 1], 6: [2, 1, 1], 7: [1, 3, 2], 8: [0, 3, 2], 9: [1, 1, 1],
  10: [0, 2, 2], 11: [3, 1, 2], 12: [1, 2, 2], 13: [4, 0, 1], 14: [2, 2, 2], 15: [0, 2, 3], 16: [1, 2, 3],
  17: [3, 1, 2], 18: [4, 0, 2], 19: [2, 2, 3], 20: [0, 3, 5], 21: [1, 2, 4], 22: [4, 0, 2], 23: [3, 1, 3],
  24: [2, 2, 4], 25: [0, 2, 5], 26: [1, 2, 5], 27: [4, 0, 3], 28: [3, 1, 4], 30: [2, 3, 6], 31: [0, 3, 6],
  32: [1, 3, 6], 33: [4, 0, 4], 34: [3, 1, 5], 35: [1, 1, 5], 36: [0, 3, 7], 38: [2, 3, 7], 39: [3, 1, 6],
  40: [1, 2, 6], 42: [0, 2, 6], 44: [4, 0, 5], 50: [4, 0, 6],
};

/** Which fuel a station burns (4 = none, for wind). */
export const stationKind = (number: number): number => STATIONS[number][0];

export const fuelLook = (kind: number): Fuel => (kind === WIND ? WIND_LOOK : FUELS[kind]);

/** Seat colours: you (0) blue, then the three computer players. */
export const SEAT_COLORS = ['#2f7bff', '#ff4f9a', '#ff9f1c', '#8e5bd6'];

/** Region colours for the map's towns (decoration only). */
export const REGION_COLORS = ['#cfe8c6', '#f2e3b8', '#c9dcf0'];

/** "2🪨 1🛢️": fuel in a few characters. */
export function fuelText(units: number[]): string {
  const parts = units.flatMap((count, kind) => (count ? [`${count}${FUELS[kind].icon}`] : []));
  return parts.length ? parts.join(' ') : 'none';
}

export const totalUnits = (units: number[]) => units.reduce((sum, n) => sum + n, 0);
