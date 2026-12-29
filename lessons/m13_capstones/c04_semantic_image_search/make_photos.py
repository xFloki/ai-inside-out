"""Step 0: make the folder of photos that the lesson searches.

    uv run python -m lessons.m13_capstones.c04_semantic_image_search.make_photos

You do not need to run this: the 60 finished photos are in the repository. It is here so that
you can see where they come from. Poly Haven publishes 360-degree photographs of places under
CC0 (public domain). Each photo is what a normal camera would see from the middle of one of
them. The script downloads about 2 GB, one panorama at a time, and keeps 2 MB.
"""

from __future__ import annotations

import json
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from lessons.common.export import export_dir

LESSON = "m13_capstones/c04_semantic_image_search"
SOURCE = "https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/{name}.jpg"
SIZE = (480, 360)
FIELD_OF_VIEW = 85  # degrees, left to right: a wide-angle phone camera

# name of the panorama: the direction to look at, in degrees to the right of its middle
SCENES: dict[str, int] = dict.fromkeys(
    [
        "abandoned_church",
        "abandoned_games_room_02",
        "abandoned_greenhouse",
        "derelict_airfield_01",
        "pansy_shell_bank",
        "secluded_beach",
        "cape_hill",
        "lighthouse_top",
        "simons_town_harbour",
        "lake_pier",
        "venice_sunset",
        "winter_lake_01",
        "aristea_wreck",
        "dry_cracked_lake",
        "rogland_clear_night",
        "goegap_road",
        "sunflowers",
        "aloe_farm_shade_house",
        "lauter_waterfall",
        "misty_pines",
        "autumn_forest_04",
        "birchwood",
        "bamboo_tunnel",
        "snowy_forest_path_01",
        "small_hangar_01",
        "ushaka_sea_world_aquarium",
        "sculpture_exhibition",
        "theater_01",
        "warm_bar",
        "comfy_cafe",
        "warm_restaurant",
        "circus_arena",
        "ballroom",
        "music_hall_01",
        "hamburg_hbf",
        "small_cathedral",
        "modern_bathroom",
        "hotel_room",
        "kiara_interior",
        "fireplace",
        "reading_room",
        "leadenhall_market",
        "witsand_woolshop",
        "basement_boxing_ring",
        "billiard_hall",
        "gym_01",
        "climbing_gym",
        "indoor_pool",
        "hayloft",
        "autoshop_01",
        "chinese_garden",
        "sunny_rose_garden",
        "snowy_cemetery",
        "skate_park",
        "orlando_stadium",
        "night_bridge",
        "parking_garage",
        "little_paris_eiffel_tower",
        "cobblestone_street_night",
        "chapmans_drive",
    ],
    0,
)


# region: view
def view(panorama: np.ndarray, yaw: float) -> np.ndarray:
    """What a camera sees from the middle of a 360-degree photo, looking ``yaw`` degrees right."""
    height, width = panorama.shape[:2]
    w, h = SIZE
    focal = w / 2 / np.tan(np.radians(FIELD_OF_VIEW) / 2)
    x, y = np.meshgrid(np.arange(w) + 0.5 - w / 2, np.arange(h) + 0.5 - h / 2)
    longitude = np.arctan2(x, focal) + np.radians(yaw)
    latitude = np.arctan2(-y, np.hypot(x, focal))
    column = ((longitude / (2 * np.pi) + 0.5) * width).astype(int) % width
    row = ((0.5 - latitude / np.pi) * height).astype(int).clip(0, height - 1)
    return panorama[row, column]


# endregion


def make(name: str, yaw: int, folder: Path) -> None:
    request = urllib.request.Request(
        SOURCE.format(name=name), headers={"User-Agent": "photo-folder/1.0"}
    )
    with tempfile.TemporaryFile() as file, urllib.request.urlopen(request, timeout=300) as reply:
        while chunk := reply.read(1 << 20):
            file.write(chunk)
        Image.MAX_IMAGE_PIXELS = None
        image = Image.open(file)
        image.draft("RGB", (3000, 1500))  # decode at reduced size: enough for a 480-pixel view
        image = image.convert("RGB").resize((2400, 1200), Image.Resampling.LANCZOS)
    Image.fromarray(view(np.asarray(image), yaw)).save(folder / f"{name}.jpg", quality=82)


def main() -> None:
    folder = export_dir(LESSON) / "photos"
    folder.mkdir(parents=True, exist_ok=True)
    missing = [(name, yaw) for name, yaw in SCENES.items() if not (folder / f"{name}.jpg").exists()]
    with ThreadPoolExecutor(4) as pool:
        for job in [pool.submit(make, name, yaw, folder) for name, yaw in missing]:
            job.result()
    print(json.dumps({"photos": len(list(folder.glob("*.jpg")))}))


if __name__ == "__main__":
    main()
