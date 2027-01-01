"""The site's random numbers, in Python.

A page that plays a game or grows a search tree in the browser draws from ``createRng`` in
``web/src/lib/core/rng.ts`` (mulberry32). ``BrowserRng`` makes the very same draws, so an export
can publish what the page is about to compute and a test can compare the two.

    rng = BrowserRng(7)
    rng.random()  # the first number createRng(7) gives
"""

from __future__ import annotations


class BrowserRng:
    """mulberry32. Has ``random()`` like a NumPy generator, so lesson code accepts either."""

    def __init__(self, seed: int) -> None:
        self.state = seed & 0xFFFFFFFF

    def random(self) -> float:
        mask = 0xFFFFFFFF
        self.state = (self.state + 0x6D2B79F5) & mask
        t = self.state
        t = ((t ^ (t >> 15)) * (t | 1)) & mask
        t ^= (t + ((t ^ (t >> 7)) * (t | 61))) & mask
        return ((t ^ (t >> 14)) & mask) / 4294967296
