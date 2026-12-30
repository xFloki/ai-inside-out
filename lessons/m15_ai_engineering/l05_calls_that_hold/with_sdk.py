"""The same with the official Python SDK, which already retries. Needs an API key to run for real.

The tests run both functions against a fake transport, so they check the SDK and spend nothing.
"""

from __future__ import annotations


# region: sdk
def ask(client, text: str):
    """The client already waits, retries and gives up."""
    patient = client.with_options(max_retries=5, timeout=60.0)
    return patient.messages.create(
        model="claude-opus-5-6",
        max_tokens=1000,  # also the most this answer can cost
        messages=[{"role": "user", "content": text}],
    )


# endregion


# region: batch
def ask_tonight(client, texts: dict[str, str]):
    """Half the price, and the answers come within 24 hours."""
    return client.messages.batches.create(
        requests=[
            {
                "custom_id": name,  # the answers come in any order
                "params": {
                    "model": "claude-opus-5-6",
                    "max_tokens": 1000,
                    "messages": [{"role": "user", "content": text}],
                },
            }
            for name, text in texts.items()
        ]
    )


# endregion
