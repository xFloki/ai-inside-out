"""The same service, with its notes sent to Langfuse as traces.

Needs a Langfuse server and three settings: LANGFUSE_BASE_URL, LANGFUSE_PUBLIC_KEY and
LANGFUSE_SECRET_KEY. This route sorts the messages FIRST to LAST of the day:

    MODEL_URL=http://localhost:8081 uv run --with langfuse==5.4.0 \
        python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.with_langfuse 0 40
"""

from __future__ import annotations

import sys

from lessons.m15_ai_engineering.l06_from_laptop_to_production import app
from lessons.m15_ai_engineering.l06_from_laptop_to_production.live import MESSAGES
from lessons.m15_ai_engineering.l06_from_laptop_to_production.traffic import day


# region: langfuse
def traced_route(message: str, langfuse, ask=app.ask_model) -> dict:
    """``route`` as one trace, with the model call inside it and a score on top."""

    def traced_ask(text: str) -> tuple[str, str]:
        with langfuse.start_as_current_observation(
            as_type="generation", name="model", input=text
        ) as call:
            answer, model = ask(text)
            call.update(output=answer, model=model)
            return answer, model

    with langfuse.start_as_current_observation(as_type="span", name="route", input=message) as span:
        note = app.route(message, traced_ask)
        span.update(output={"queue": note["queue"], "order": note["order"]})
        span.score_trace(
            name="to a person",
            value=float(note["problem"] is not None),
            data_type="BOOLEAN",
            comment=note["problem"],
        )
    return note


# endregion


def main(first: int, last: int) -> None:
    from langfuse import get_client

    langfuse = get_client()
    for case in day(MESSAGES)[first:last]:
        traced_route(case.message, langfuse)
    langfuse.flush()  # traces go out in batches: send the last one before the program ends


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
