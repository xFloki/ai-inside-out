"""Does the search find the right photo? Forty searches with a known answer.

    uv run python -m lessons.m13_capstones.c04_semantic_image_search.evaluate

The searches in ``SEARCHES`` were written by looking at the photos. Neither they nor the plain
sentences of ``search.py`` were changed after the first score. The answers were corrected once: a
reviewer saw that ``reading_room`` has chandeliers too, so finding it was right all along. A search counts as right when any
of its listed photos comes first (or among the first three).
"""

from __future__ import annotations

import numpy as np

from lessons.common.export import export_dir
from lessons.m13_capstones.c04_semantic_image_search.encoder import ClipEncoder
from lessons.m13_capstones.c04_semantic_image_search.search import (
    LESSON,
    Index,
    build_index,
    search_names,
)

# what a person might type: the photos that answer it
SEARCHES: dict[str, tuple[str, ...]] = {
    "somewhere to swim indoors": ("indoor_pool",),
    "trees in fog": ("misty_pines",),
    "a bath under a skylight": ("modern_bathroom",),
    "gravestones": ("snowy_cemetery",),
    "footprints on a frozen lake": ("winter_lake_01",),
    "a red train": ("hamburg_hbf",),
    "stars": ("rogland_clear_night",),
    "a pool table": ("billiard_hall",),
    "handmade blankets": ("witsand_woolshop",),
    "a wooden horse": ("sculpture_exhibition",),
    "cracked mud": ("dry_cracked_lake",),
    "sailing boats": ("simons_town_harbour",),
    "a place to lift weights": ("gym_01",),
    "a fire burning at home": ("fireplace",),
    "water lilies": ("chinese_garden",),
    "a chandelier": ("ballroom", "reading_room"),
    "rows of red seats and an organ": ("music_hall_01",),
    "a stage with a red curtain": ("theater_01",),
    "where I parked the car": ("parking_garage", "autoshop_01"),
    "vegetables growing under a net": ("aloe_farm_shade_house",),
    "a broken building": ("abandoned_games_room_02", "abandoned_greenhouse"),
    "an empty football stadium": ("orlando_stadium",),
    "the sun setting over the sea": ("venice_sunset",),
    "colorful holds on a wall": ("climbing_gym",),
    "a road into the mountains": ("goegap_road",),
    "a cliff beside a road": ("chapmans_drive",),
    "view of the sea from a tower": ("lighthouse_top",),
    "a small stream in a green forest": ("lauter_waterfall",),
    "orange leaves on the ground": ("autumn_forest_04",),
    "a narrow street after dark": ("cobblestone_street_night",),
    "old shops with red and green fronts": ("leadenhall_market",),
    "a room with religious paintings": ("small_cathedral",),
    "a bar with wooden stools": ("warm_bar",),
    "a barn": ("hayloft",),
    "a tent with blue lights": ("circus_arena",),
    "a ramp for skateboards": ("skate_park",),
    "sand dunes": ("pansy_shell_bank",),
    "a yellow armchair": ("hotel_room",),
    "red flowers on a table": ("reading_room",),
    "a sofa beside the window": ("kiara_interior",),
}


def stems(index: Index) -> list[str]:
    return [name.rsplit(".", 1)[0] for name in index.names]


# region: score
def score(rankings: list[list[str]]) -> dict[str, float]:
    """Share of searches with a right photo in first place, and among the first three."""
    answers = list(SEARCHES.values())
    return {
        f"top_{k}": float(
            np.mean([bool(set(r[:k]) & set(a)) for r, a in zip(rankings, answers, strict=True)])
        )
        for k in (1, 3)
    }


# endregion


def evaluate(index: Index, encoder: ClipEncoder) -> list[dict]:
    names = stems(index)
    plain = encoder.texts(list(SEARCHES))
    templated = encoder.texts([f"a photo of {search}" for search in SEARCHES])

    def ranked(vectors: np.ndarray, corrected: bool) -> list[list[str]]:
        photo_names = Index(names, index.vectors, index.usual)
        return [
            [n for n, _ in photo_names.search(v, len(names), corrected=corrected)] for v in vectors
        ]

    by_name = [[names[i] for i in search_names(names, search)] for search in SEARCHES]
    return [
        {"method": "words in the file name", **score(by_name)},
        {"method": "CLIP", **score(ranked(plain, False))},
        {"method": "CLIP, with “a photo of”", **score(ranked(templated, False))},
        {"method": "CLIP, minus each photo's usual score", **score(ranked(plain, True))},
        {"method": "both changes", **score(ranked(templated, True))},
    ]


def main() -> None:
    encoder = ClipEncoder()
    index = build_index(export_dir(LESSON) / "photos", encoder)
    print(f"{len(SEARCHES)} searches over {len(index.names)} photos")
    print("right photo                              first   in top 3")
    for row in evaluate(index, encoder):
        first, three = (round(row[k] * len(SEARCHES)) for k in ("top_1", "top_3"))
        print(f"{row['method']:40s} {first:5d}   {three:8d}")
    hub = np.bincount(
        [int(np.argmax(index.vectors @ q)) for q in encoder.texts(list(SEARCHES))],
        minlength=len(index.names),
    )
    print("most often first:", index.names[hub.argmax()], f"({hub.max()} searches)")


if __name__ == "__main__":
    main()
