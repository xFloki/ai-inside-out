"""Export the data that the "Prompting Claude" page shows.

    uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.export

Writes to web/public/data/m06_working_with_llms/l05_prompting_claude/. Running it twice gives
identical files. It never calls a model.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m06_working_with_llms.l05_prompting_claude import request as r
from lessons.m06_working_with_llms.l05_prompting_claude.checks import CHECKS, check, load_replies
from lessons.m06_working_with_llms.l05_prompting_claude.lint import MESSAGES, REJECTED, lint
from lessons.m06_working_with_llms.l05_prompting_claude.replies import CASES, VERDICTS

LESSON = "m06_working_with_llms/l05_prompting_claude"
SEED = 0
#: Three sets of repairs whose full text the page's own code is tested against.
SAMPLES = ((), r.FIXES, ("prefill", "reason", "last"))


def build_workshop() -> dict:
    """The two versions of every part of the request, and three full requests as a reference."""
    return {
        "model": r.MODEL,
        "question": r.QUESTION,
        "fixes": [
            {"id": name, "problem": MESSAGES[name], "rejected": name in REJECTED}
            for name in r.FIXES
        ],
        "parts": {
            "sampling": ['"temperature": 0', '"output_config": {"effort": "low"}'],
            "role": [r.GENERIC_ROLE, r.ROLE],
            "reason": [r.SHOUTED_RULE, r.REASONED_RULE],
            "positive": [r.DONT_FORMAT, r.DO_FORMAT],
            "examples": ["", r.EXAMPLES],
            "tags": [r.loose_documents(), r.tagged_documents()],
            "prefill": ["Dear customer,", ""],
        },
        "samples": [
            {
                "fixes": list(fixes),
                "text": r.show(r.build_request(r.QUESTION, fixes)),
                "found": lint(r.build_request(r.QUESTION, fixes), r.QUESTION),
            }
            for fixes in SAMPLES
        ],
    }


def build_checks() -> dict:
    """Every reply with the result of its four checks."""
    replies = load_replies()
    verdicts = VERDICTS if replies["source"] == "illustrative" else {}
    return {
        "source": replies["source"],
        "model": replies["model"],
        "checks": list(CHECKS),
        "cases": [
            {
                "id": case.id,
                "question": case.question,
                "needs": case.needs,
                "forbidden": case.forbidden,
                **{
                    version: {
                        "verdict": verdicts.get(version, {}).get(case.id),
                        "reply": replies[version][case.id],
                        "words": len(replies[version][case.id].split()),
                        "passed": [check(case, replies[version][case.id])[c] for c in CHECKS],
                    }
                    for version in ("before", "after")
                },
            }
            for case in CASES
        ],
    }


def main() -> None:
    for name, build in (("workshop", build_workshop), ("checks", build_checks)):
        print(f"wrote {write_json(LESSON, name, build(), seed=SEED)}")


if __name__ == "__main__":
    main()
