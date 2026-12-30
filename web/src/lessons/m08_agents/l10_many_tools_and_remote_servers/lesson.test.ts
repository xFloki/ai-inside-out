import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  CHECKS,
  door,
  LESSON,
  visible,
  VISITORS,
  type Check,
  type DoorData,
  type Setup,
  type Tool,
  type ToolsData,
} from './data';

const load = (name: string) =>
  JSON.parse(readFileSync(`public/data/${LESSON}/${name}.json`, 'utf8')).data;
const tools: ToolsData = load('tools');
const doorData: DoorData = load('door');

describe('the tools in the prompt', () => {
  for (const setup of ['10', '50', '100'] as Setup[])
    it(`holds ${setup} tools and the one that is needed`, () => {
      tools.requests.forEach((request, i) => {
        const seen = visible(tools, setup, i);
        expect(seen.size).toBe(Number(setup));
        expect(seen.has(request.wanted)).toBe(true);
      });
    });

  it('marks as right exactly the runs that picked the needed tool', () => {
    for (const runs of Object.values(tools.runs))
      runs.forEach((run, i) => expect(run.right).toBe(run.picked === tools.requests[i].wanted));
  });
});

it('opens and closes the door as remote.py does, with every set of checks', () => {
  for (const [name, byTool] of Object.entries(doorData.outcomes)) {
    const on = Object.fromEntries(CHECKS.map((c) => [c, name.split('+').includes(c)]));
    for (const [tool, byVisitor] of Object.entries(byTool))
      for (const visitor of VISITORS)
        expect(door(visitor, tool as Tool, on as Record<Check, boolean>).status).toBe(
          byVisitor[visitor.name],
        );
  }
});
