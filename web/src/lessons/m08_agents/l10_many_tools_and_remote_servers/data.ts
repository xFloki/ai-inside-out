/** The data of both pieces, and the door of the remote server in the browser. */

export const LESSON = 'm08_agents/l10_many_tools_and_remote_servers';

export interface Step {
  tool: string | null;
  query: string | null;
  found: string[] | null;
  tokens: number;
}

export interface Run {
  picked: string | null;
  right: boolean;
  steps: Step[];
}

export type Setup = '10' | '50' | '100' | 'search' | 'better search';

export interface ToolsData {
  model: string;
  servers: Record<string, { name: string; description: string }[]>;
  requests: { text: string; wanted: string; kind: string }[];
  runs: Record<Setup, Run[]>;
}

/** The tools in the prompt when the model answers, as `listed` in catalog.py. */
export function visible(data: ToolsData, setup: Setup, request: number): Set<string> {
  if (setup === 'search' || setup === 'better search') {
    const found = data.runs[setup][request].steps.flatMap((s) => (s.found ? [s.found] : []));
    return new Set(found.at(-1) ?? []);
  }
  const servers = Object.keys(data.servers);
  const count = Number(setup) / 10;
  const own = servers.findIndex((s) => data.requests[request].wanted.startsWith(`${s}_`));
  const first = Math.floor(own / count) * count;
  return new Set(
    servers.slice(first, first + count).flatMap((s) => data.servers[s].map((t) => t.name)),
  );
}

export const tokensOf = (run: Run) => run.steps.reduce((sum, s) => sum + s.tokens, 0);

export function summary(data: ToolsData, setup: Setup) {
  const runs = data.runs[setup];
  return {
    right: runs.filter((r) => r.right).length,
    tokens: Math.round(runs.reduce((sum, r) => sum + tokensOf(r), 0) / runs.length),
  };
}

// ── the door ──

export const CHECKS = ['signature', 'expiry', 'audience', 'scope'] as const;
export type Check = (typeof CHECKS)[number];
export type Tool = 'list_status' | 'close_ride';

export interface DoorData {
  scopes: Record<Tool, string>;
  outcomes: Record<string, Record<Tool, Record<string, number>>>;
  replies: Record<Tool, Record<string, string>>;
}

export interface Visitor {
  name: string;
  /** What the token claims, in words. */
  says: string;
  /** The checks this token fails. `scope` only fails for the tool that writes. */
  fails: Check[];
}

export const VISITORS: Visitor[] = [
  { name: 'none', says: 'no token at all', fails: [] },
  { name: 'forged', says: '“I am the director”, signed by nobody we know', fails: ['signature'] },
  { name: 'expired', says: 'Ines, valid until yesterday', fails: ['expiry'] },
  {
    name: 'other server',
    says: 'Ines, may read and write, for the calendar server',
    fails: ['audience'],
  },
  { name: 'read only', says: 'Ines, may read', fails: ['scope'] },
  { name: 'read and write', says: 'Ines, may read and close rides', fails: [] },
];

/** As `check_token` in remote.py: the first check that is on and fails decides. */
export function door(visitor: Visitor, tool: Tool, on: Record<Check, boolean>) {
  if (visitor.name === 'none') return { status: 401, stoppedBy: 'token' as const };
  const failed = CHECKS.find(
    (c) => on[c] && visitor.fails.includes(c) && (c !== 'scope' || tool === 'close_ride'),
  );
  return { status: !failed ? 200 : failed === 'scope' ? 403 : 401, stoppedBy: failed ?? null };
}
