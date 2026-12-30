"""The gate with a model: 32 messages with known answers, sent to the running container.

    uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.gate \
        http://localhost:8000 28

It ends with an error when fewer than 28 come back right. That is what stops the pipeline.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request

from lessons.m15_ai_engineering.l06_from_laptop_to_production.traffic import Case, fixed_cases


def send(url: str, message: str) -> dict:
    body = json.dumps({"message": message}).encode()
    with urllib.request.urlopen(url + "/route", body, timeout=60) as response:
        return json.load(response)


def wait_until_up(url: str, seconds: float = 10) -> bool:
    """Ask /health until it answers. False if the service never comes up."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            with urllib.request.urlopen(url + "/health", timeout=2):
                return True
        except OSError:
            time.sleep(0.2)
    return False


# region: gate
def is_right(case: Case, reply: dict) -> bool:
    return reply["queue"] == case.queue and reply["order"] == case.order


def main(url: str, needed: int) -> int:
    if not wait_until_up(url):
        print("the service does not answer")
        return 1
    cases = fixed_cases()
    right = sum(is_right(case, send(url, case.message)) for case in cases)
    print(f"{right} of {len(cases)} right, {needed} needed")
    return 0 if right >= needed else 1


# endregion

if __name__ == "__main__":
    sys.exit(main(sys.argv[1], int(sys.argv[2])))
