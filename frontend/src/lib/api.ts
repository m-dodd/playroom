// Thin client for the Python game server. All rules live on the server.

export interface GameState {
  board: number[];
  to_move: 0 | 1;
  is_over: boolean;
  winner: 0 | 1 | -1 | null;
  legal_moves: number[];
}

export interface Capture {
  pocket: number;
  opposite: number;
  rocks: number;
  store: number;
}

export interface SweepStep {
  pocket: number;
  rocks: number;
  store: number;
}

export interface MoveResult {
  state: GameState;
  sow_path: number[];
  capture: Capture | null;
  extra_turn: boolean;
  sweep: SweepStep[];
}

export interface MovePreview {
  pocket: number;
  sow_path: number[];
  extra_turn: boolean;
  steal: number;
}

export interface Preview {
  moves: MovePreview[];
  danger: { pocket: number; rocks: number }[];
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw new Error(`${path} failed: ${response.status}`);
  return response.json();
}

function slim(state: GameState) {
  return { board: state.board, to_move: state.to_move };
}

export const api = {
  newGame: (rocks: number, firstPlayer: 0 | 1) =>
    post<GameState>('/api/new', { rocks, first_player: firstPlayer }),
  move: (state: GameState, pocket: number) =>
    post<MoveResult>('/api/move', { state: slim(state), pocket }),
  computer: (state: GameState, level: string) =>
    post<{ pocket: number }>('/api/computer', { state: slim(state), level }),
  hint: (state: GameState) => post<{ pocket: number }>('/api/hint', slim(state)),
  preview: (state: GameState) => post<Preview>('/api/preview', slim(state)),
};
