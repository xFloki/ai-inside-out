"""The same walk with NetworkX, whose ``pagerank`` takes the starting nodes as ``personalization``.

uv run python -m lessons.m07_rag.l10_graph_rag.with_libraries
"""

from __future__ import annotations

# region: library
import networkx as nx


def pagerank_scores(edges: list[tuple[str, str]], start: dict[str, float]) -> dict[str, float]:
    graph = nx.Graph(edges)
    # alpha is the chance to follow a link, so 1 - alpha is our jump_back.
    return nx.pagerank(graph, alpha=0.5, personalization=start, tol=1e-10)


# endregion


def main() -> None:
    edges = [
        ("defibrillator", "Medical care"),
        ("RV Kittiwake", "Medical care"),
        ("defibrillator", "RV Kittiwake"),
        ("RV Kittiwake", "Boats"),
        ("8.5 metres", "Boats"),
        ("RV Kittiwake", "8.5 metres"),
        ("ferry", "Getting here"),
    ]
    scores = pagerank_scores(edges, {"defibrillator": 1.0})
    for name, value in sorted(scores.items(), key=lambda item: -item[1]):
        print(f"{value:.3f}  {name}")


if __name__ == "__main__":
    main()
