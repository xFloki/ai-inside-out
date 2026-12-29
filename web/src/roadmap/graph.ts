/** Which lessons one lesson builds on, and which ones it opens the way to. */
export type Graph = Record<string, string[]>;

/** Everything `id` builds on, directly or through another lesson. */
export function ancestors(graph: Graph, id: string): Set<string> {
  const out = new Set<string>();
  const queue = [...(graph[id] ?? [])];
  while (queue.length) {
    const next = queue.pop() as string;
    if (out.has(next) || next === id) continue;
    out.add(next);
    queue.push(...(graph[next] ?? []));
  }
  return out;
}

/** The lessons that name `id` as something they build on. */
export function children(graph: Graph, id: string): string[] {
  return Object.keys(graph).filter((other) => graph[other].includes(id));
}
