"""Send a day of traffic to the running container, a part at a time.

uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.live 0 120
# swap the model server for another one at the same address
uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.live 120 240
docker logs desk > lessons/m15_ai_engineering/l06_from_laptop_to_production/recorded/live.jsonl
"""

from __future__ import annotations

import sys

from lessons.m15_ai_engineering.l06_from_laptop_to_production.gate import send, wait_until_up
from lessons.m15_ai_engineering.l06_from_laptop_to_production.traffic import day

MESSAGES = 240
URL = "http://localhost:8000"


def main(first: int, last: int) -> None:
    if not wait_until_up(URL):
        sys.exit("the service does not answer")
    for case in day(MESSAGES)[first:last]:
        send(URL, case.message)
    print(f"sent messages {first + 1} to {last}")


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
