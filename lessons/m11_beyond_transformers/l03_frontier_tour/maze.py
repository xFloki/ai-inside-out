"""Mazes with exactly one route from the start to the exit, and the route itself.

A maze of size n is a grid of (2n + 1) x (2n + 1) cells: 0 = floor, 1 = wall, 2 = start, 3 = exit.
"""

from __future__ import annotations

import numpy as np

FLOOR, WALL, START, EXIT = range(4)
STEPS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def make_maze(n: int, rng: np.random.Generator) -> np.ndarray:
    """Carve a maze by walking at random and stepping back at every dead end."""
    maze = np.full((2 * n + 1, 2 * n + 1), WALL)
    trail = [(1, 1)]
    maze[1, 1] = FLOOR
    while trail:
        r, c = trail[-1]
        ways = [
            (dr, dc)
            for dr, dc in STEPS
            if 0 < r + 2 * dr < 2 * n
            and 0 < c + 2 * dc < 2 * n
            and maze[r + 2 * dr, c + 2 * dc] == WALL
        ]
        if not ways:
            trail.pop()
            continue
        dr, dc = ways[rng.integers(len(ways))]
        maze[r + dr, c + dc] = maze[r + 2 * dr, c + 2 * dc] = FLOOR
        trail.append((r + 2 * dr, c + 2 * dc))
    rooms = rng.permutation(n * n)[:2]
    for room, mark in zip(rooms, (START, EXIT), strict=True):
        maze[2 * (room // n) + 1, 2 * (room % n) + 1] = mark
    return maze


def solve_maze(maze: np.ndarray) -> np.ndarray:
    """The route as a grid of 0 and 1, found the classic way: fill every dead end."""
    open_cells = (maze != WALL).astype(int)
    while True:
        around = np.zeros_like(open_cells)
        around[1:-1, 1:-1] = sum(
            np.roll(open_cells, step, axis=(0, 1))[1:-1, 1:-1] for step in STEPS
        )
        dead_end = (open_cells == 1) & (around <= 1) & (maze == FLOOR)
        if not dead_end.any():
            return open_cells
        open_cells[dead_end] = 0


def make_mazes(count: int, n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """count mazes (count, 2n + 1, 2n + 1) and their routes, same shape."""
    mazes = np.array([make_maze(n, rng) for _ in range(count)])
    return mazes, np.array([solve_maze(m) for m in mazes])


def draw(maze: np.ndarray, route: np.ndarray | None = None) -> str:
    marks = {FLOOR: "  ", WALL: "##", START: "S ", EXIT: "E "}
    lines = []
    for r, row in enumerate(maze):
        on = [route is not None and route[r, c] and v == FLOOR for c, v in enumerate(row)]
        lines.append("".join(". " if o else marks[v] for o, v in zip(on, row, strict=True)))
    return "\n".join(lines)
