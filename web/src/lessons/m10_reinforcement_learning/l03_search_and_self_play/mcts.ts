/**
 * Tic-tac-toe and Monte Carlo tree search, draw for draw the same as
 * lessons/m10_reinforcement_learning/l03_search_and_self_play/mcts.py (mcts.test.ts compares the
 * tree it grows with the exported Python one).
 */
export const EMPTY = '.........';
const LINES = [
  [0, 1, 2],
  [3, 4, 5],
  [6, 7, 8],
  [0, 3, 6],
  [1, 4, 7],
  [2, 5, 8],
  [0, 4, 8],
  [2, 4, 6],
] as const;

export type Player = 'X' | 'O';
export type Result = Player | 'draw';

const count = (board: string, player: Player) => board.split(player).length - 1;
export const toMove = (board: string): Player =>
  count(board, 'X') === count(board, 'O') ? 'X' : 'O';
export const other = (player: Player): Player => (player === 'X' ? 'O' : 'X');
export const legalMoves = (board: string): number[] =>
  [...board].flatMap((cell, i) => (cell === '.' ? [i] : []));
export const play = (board: string, move: number): string =>
  board.slice(0, move) + toMove(board) + board.slice(move + 1);

export function winningLine(board: string): readonly number[] | null {
  return (
    LINES.find(([a, b, c]) => board[a] !== '.' && board[a] === board[b] && board[a] === board[c]) ??
    null
  );
}

export function winner(board: string): Result | null {
  const line = winningLine(board);
  if (line) return board[line[0]] as Player;
  return board.includes('.') ? null : 'draw';
}

export interface Node {
  board: string;
  move: number | null;
  parent: Node | null;
  children: Node[];
  visits: number;
  /** Score for the player who moved into this position: 1 a win, 0.5 a draw, 0 a loss. */
  score: number;
}

export const newNode = (
  board: string,
  move: number | null = null,
  parent: Node | null = null,
): Node => ({ board, move, parent, children: [], visits: 0, score: 0 });

function untried(node: Node): number[] {
  if (winner(node.board)) return [];
  return legalMoves(node.board).filter((m) => !node.children.some((c) => c.move === m));
}

export function ucb(child: Node, c: number): number {
  return child.score / child.visits + c * Math.sqrt(Math.log(child.parent!.visits) / child.visits);
}

/** What one simulation did, so the page can show its four parts. */
export interface Trace {
  /** Cells played from the root to the new node. */
  path: number[];
  /** The board after the random finish. */
  final: string;
  result: Result;
  /** Score for the player who moved into the new node. */
  value: number;
}

export function simulate(root: Node, rng: () => number, c: number): Trace {
  let node = root;
  const path: number[] = [];
  let open = untried(node);
  while (open.length === 0 && node.children.length > 0) {
    let best = node.children[0];
    for (const child of node.children) if (ucb(child, c) > ucb(best, c)) best = child;
    node = best;
    path.push(node.move!);
    open = untried(node);
  }
  if (open.length > 0) {
    const move = open[Math.floor(rng() * open.length)];
    const child = newNode(play(node.board, move), move, node);
    node.children.push(child);
    node = child;
    path.push(move);
  }
  const mover = other(toMove(node.board));
  let final = node.board;
  while (winner(final) === null) {
    const moves = legalMoves(final);
    final = play(final, moves[Math.floor(rng() * moves.length)]);
  }
  const result = winner(final)!;
  const value = result === 'draw' ? 0.5 : result === mover ? 1 : 0;
  let back = value;
  for (let at: Node | null = node; at; at = at.parent) {
    at.visits += 1;
    at.score += back;
    back = 1 - back;
  }
  return { path, final, result, value };
}

export function bestMove(root: Node): number {
  let best = root.children[0];
  for (const child of root.children) if (child.visits > best.visits) best = child;
  return best.move!;
}

/** 1 if the player to move wins against any defense, 0 for a draw, -1 for a loss. */
const known = new Map<string, number>();
export function perfectValue(board: string): number {
  const cached = known.get(board);
  if (cached !== undefined) return cached;
  const result = winner(board);
  const value =
    result !== null
      ? result === 'draw'
        ? 0
        : -1
      : Math.max(...legalMoves(board).map((m) => 0 - perfectValue(play(board, m))));
  known.set(board, value);
  return value;
}

/** A node of the finished tree with its place in the drawing and its whole history. */
export interface Placed {
  id: number;
  parent: number;
  depth: number;
  move: number | null;
  /** Place across the drawing, 0 to 1. */
  x: number;
  /** The simulation that added it, counted from 1 (0 for the root). */
  born: number;
}

export interface Growth {
  traces: Trace[];
  nodes: Placed[];
  /** Node ids from the root to the new node, for every simulation. */
  routes: number[][];
  maxDepth: number;
}

/** Runs a whole search and lays out its final tree, so that every earlier moment can be drawn. */
export function grow(board: string, simulations: number, rng: () => number, c: number): Growth {
  const root = newNode(board);
  const ids = new Map<Node, number>([[root, 0]]);
  const born = [0];
  const traces: Trace[] = [];
  const routes: number[][] = [];
  for (let n = 1; n <= simulations; n++) {
    const trace = simulate(root, rng, c);
    const route = [0];
    let at = root;
    for (const move of trace.path) {
      at = at.children.find((child) => child.move === move)!;
      if (!ids.has(at)) {
        ids.set(at, ids.size);
        born.push(n);
      }
      route.push(ids.get(at)!);
    }
    traces.push(trace);
    routes.push(route);
  }
  const nodes: Placed[] = [];
  let leaf = 0;
  let maxDepth = 0;
  // Leaves take equal places from left to right; a parent stands above the middle of its children.
  const place = (node: Node, parent: number, depth: number): number => {
    const id = ids.get(node)!;
    maxDepth = Math.max(maxDepth, depth);
    const sorted = [...node.children].sort((a, b) => a.move! - b.move!);
    const xs = sorted.map((child) => place(child, id, depth + 1));
    const x = xs.length ? (xs[0] + xs[xs.length - 1]) / 2 : leaf++;
    nodes[id] = { id, parent, depth, move: node.move, x, born: born[id] };
    return x;
  };
  place(root, -1, 0);
  for (const node of nodes) node.x = leaf > 1 ? node.x / (leaf - 1) : 0.5;
  return { traces, nodes, routes, maxDepth };
}

export interface MoveStats {
  move: number;
  visits: number;
  average: number;
}

/** Visits of every node, and the statistics of the root's moves, after the first n simulations. */
export function statsAt(growth: Growth, n: number): { visits: number[]; moves: MoveStats[] } {
  const visits = growth.nodes.map(() => 0);
  const scores = new Map<number, number>();
  for (let i = 0; i < n; i++) {
    const { routes, traces } = growth;
    for (const id of routes[i]) visits[id] += 1;
    const depth = routes[i].length - 1;
    // The value flips at every level on the way up to the root's child, at depth 1.
    const forMover = (depth - 1) % 2 === 0 ? traces[i].value : 1 - traces[i].value;
    const child = routes[i][1];
    scores.set(child, (scores.get(child) ?? 0) + forMover);
  }
  const moves = growth.nodes
    .filter((node) => node.depth === 1)
    .map((node) => ({
      move: node.move!,
      visits: visits[node.id],
      average: visits[node.id] ? scores.get(node.id)! / visits[node.id] : 0,
    }));
  return { visits, moves };
}
