// One client for every game's API (backend: playroom/core/web.py).
// The rules live on the server; the browser only sends positions and moves.

async function post<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`${path} failed: ${response.status}`);
  return response.json();
}

/**
 * The API of one game, typed by its own position, move, move-result and helper shapes.
 * Every game gets the same five calls under /api/<key>/.
 */
export function gameApi<State, Move, Moved, Helpers>(key: string) {
  const url = (route: string) => `/api/${key}/${route}`;
  return {
    newGame: (options: Record<string, unknown>) => post<State>(url('new'), { options }),
    move: (state: State, move: Move) => post<Moved>(url('move'), { state, move }),
    computer: (state: State, level: string) =>
      post<{ move: Move }>(url('computer'), { state, level }).then((reply) => reply.move),
    hint: (state: State) => post<{ move: Move }>(url('hint'), { state }).then((reply) => reply.move),
    helpers: (state: State) => post<Helpers>(url('helpers'), { state }),
  };
}
