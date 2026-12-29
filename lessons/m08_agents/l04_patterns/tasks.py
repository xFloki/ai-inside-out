"""The concrete jobs each pattern is run on, and the scripted model that answers them.

All the jobs come from one small world: the support and docs desk of Tern, a made-up
note-taking app. Each pattern gets inputs that send it down different paths.

The model here is **scripted**: ``scripted_model()`` returns a ``ScriptedLLM`` whose
replies are written by hand, picked by what the prompt says. That keeps every run
reproducible and offline. The control flow is real: the gate, the dispatch, the vote
count, the number of workers and the number of evaluation rounds all come out of
``patterns.py`` reacting to those replies.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from lessons.common.llm import LLM, Message, ScriptedLLM
from lessons.m08_agents.l04_patterns.patterns import (
    chain,
    evaluate_optimize,
    orchestrate,
    parallel_sections,
    parallel_vote,
    route,
)
from lessons.m08_agents.l04_patterns.tracing import Event, TracingLLM

# ------------------------------------------------------------------ prompt chaining

CHAIN_STEPS = [
    ("summarize", "Summarize this changelog in one sentence. Keep the version number.\n\n{input}"),
    ("draft", "Write a two-sentence release announcement from this summary.\n\n{input}"),
    ("translate", "Translate this announcement into Spanish.\n\n{input}"),
]


def mentions_version(text: str) -> bool:
    """The gate after ``summarize``: a release summary must name a version such as 2.4."""
    return re.search(r"\d+\.\d+", text) is not None


CHAIN_GATES = {"summarize": mentions_version}

CHANGELOGS = {
    "clear": (
        "Tern 2.4\n- Offline mode: notes open and save without a connection\n"
        "- Fixed: two devices editing one note no longer lose changes"
    ),
    "vague": "Tern 2.4.1\n- cleanup\n- perf tweaks\n- bump deps",
}

# -------------------------------------------------------------------------- routing

ROUTES = {
    "billing": (
        "You are a billing specialist. Say what happened and the next step, "
        "in two sentences.\n\nTicket: {input}"
    ),
    "technical": (
        "You are a support engineer. Give the likely cause and one thing to try, "
        "in two sentences.\n\nTicket: {input}"
    ),
    "general": "Answer this customer briefly and kindly.\n\nTicket: {input}",
}
ROUTE_FALLBACK = "general"

TICKETS = {
    "charge": "I was charged twice for my subscription this month.",
    "crash": "The app crashes every time I open a PDF attachment.",
    "discount": "Do you offer a student discount?",
}

# ------------------------------------------------------------------ parallelization

SECTIONS = {
    "security": "Review this function for security problems only. One sentence.\n\n{input}",
    "performance": "Review this function for performance problems only. One sentence.\n\n{input}",
    "correctness": "Review this function for bugs and edge cases only. One sentence.\n\n{input}",
}

SNIPPETS = {
    "find_user": (
        "def find_user(db, name):\n"
        '    rows = db.execute("SELECT * FROM users WHERE name = \'" + name + "\'")\n'
        "    return [r for r in rows][0]"
    ),
    "load_tags": (
        "def load_tags(path):\n"
        "    tags = []\n"
        "    for line in open(path).readlines():\n"
        "        if line not in tags:\n"
        "            tags.append(line)\n"
        "    return tags"
    ),
}

VOTERS = [
    "Forum rules: no spam, no insults. Does this comment break them? "
    "Answer YES or NO.\n\nComment: {input}",
    "You are a strict moderator. Should this comment be hidden? "
    "Answer YES or NO.\n\nComment: {input}",
    "You are a lenient moderator who hides only clear violations. Should this comment "
    "be hidden? Answer YES or NO.\n\nComment: {input}",
]

COMMENTS = {
    "spam": "Buy cheap followers at fastfollowers.example, 50% off today",
    "insult": "Only an idiot would design sync this way.",
    "harsh": "This update is garbage. Did anyone test it?",
}

# ------------------------------------------------------------- orchestrator-workers

DOC_REQUESTS = {
    "faq": "Write a FAQ entry: how do I export my notes?",
    "guide": "Write a guide for moving from Tern 1 to Tern 2.",
}

# -------------------------------------------------------------- evaluator-optimizer

CRITERIA = "Under 60 characters. Plain words a new user knows, no jargon."

TAGLINES = {
    "dark_mode": "a one-line app store description of dark mode",
    "offline": "a one-line app store description of offline mode",
    "encryption": "a one-line app store description of end-to-end encryption",
}


# ---------------------------------------------------------------- the scripted model
#
# One small function per kind of prompt. Each reads the prompt it was really sent, so
# a different input gives a different reply and the pattern takes a different path.


def _prompt(messages: Sequence[Message]) -> str:
    return messages[-1].content


def _summarize(messages: Sequence[Message]) -> str:
    if "Offline mode" in _prompt(messages):
        return "Tern 2.4 adds offline mode and stops edits from two devices overwriting each other."
    return "This update includes cleanup, performance tweaks and dependency updates."


def _classify(messages: Sequence[Message]) -> str:
    ticket = _prompt(messages).lower()
    if "charged" in ticket or "refund" in ticket:
        return "billing"
    if "crash" in ticket or "error" in ticket:
        return "technical"
    if "discount" in ticket or "price" in ticket:
        return "sales"  # not one of the routes: the code has to cope with that
    return "general"


def _review(aspect: str) -> Callable[[Sequence[Message]], str]:
    findings = {
        ("security", "find_user"): (
            "SQL injection: name is concatenated into the query, so use a parameterized query."
        ),
        ("performance", "find_user"): (
            "SELECT * loads every column of every match to use one row: "
            "select what you need and add LIMIT 1."
        ),
        ("correctness", "find_user"): (
            "Indexing [0] raises IndexError when no user matches: return None instead."
        ),
        ("security", "load_tags"): (
            "The path is opened as given: check that it stays inside the notes folder."
        ),
        ("performance", "load_tags"): (
            "line not in tags scans the list each time, which is quadratic: use a set."
        ),
        ("correctness", "load_tags"): (
            "The file is never closed and each tag keeps its newline: "
            "use with open(...) and strip()."
        ),
    }

    def reply(messages: Sequence[Message]) -> str:
        function = "find_user" if "find_user" in _prompt(messages) else "load_tags"
        return findings[(aspect, function)]

    return reply


def _vote(strictness: int, wrong_about: str = "\0") -> Callable[[Sequence[Message]], str]:
    """A moderator that hides a comment when its severity reaches ``strictness``.

    ``wrong_about`` makes it answer the opposite when the comment contains that text, so the
    vote has a mistake to correct.
    """

    def reply(messages: Sequence[Message]) -> str:
        comment = _prompt(messages).split("Comment:")[-1].lower()
        severity = 3 if "followers" in comment else 2 if "idiot" in comment else 0
        hide = (severity >= strictness) != (wrong_about in comment)
        return "YES" if hide else "NO"

    return reply


def _plan(messages: Sequence[Message]) -> str:
    if "export" in _prompt(messages):
        return "Explain how to export notes as PDF\nExplain how to export notes as Markdown"
    return (
        "Explain how to back up notes in Tern 1\n"
        "Explain how to install Tern 2 and sign in\n"
        "Explain how to import the backup into Tern 2\n"
        "List what changed in Tern 2"
    )


WORKER_REPLIES = {
    "export notes as PDF": "Open the note, choose Share > Export > PDF, and pick a folder.",
    "export notes as Markdown": (
        "Choose Share > Export > Markdown; attachments are saved next to the .md file."
    ),
    "back up notes": "In Tern 1, go to Settings > Backup and save the .ternbackup file.",
    "install Tern 2": "Download Tern 2 from the store and sign in with the same account.",
    "import the backup": "In Tern 2, choose File > Import and select the .ternbackup file.",
    "what changed": "Tags replace folders, and sync is on by default.",
}


def _work(messages: Sequence[Message]) -> str:
    subtask = _prompt(messages).split("Your subtask:")[-1]
    for key, reply in WORKER_REPLIES.items():
        if key in subtask:
            return reply
    return "No information on that."


def _synthesize(messages: Sequence[Message]) -> str:
    """Join whatever results the prompt really contains, in order."""
    results = [
        line.split(": ", 1)[1]
        for line in _prompt(messages).split("Results:")[-1].splitlines()
        if line.startswith("- ")
    ]
    return " ".join(results)


DRAFTS = {
    "dark mode": ["Easy on the eyes: switch to dark mode at night."],
    "offline mode": [
        "Local-first CRDT sync engine enables seamless offline persistence.",
        "Your notes stay available offline thanks to local-first sync.",
        "Read and edit your notes without a connection.",
    ],
    "end-to-end encryption": [
        "E2EE with zero-knowledge key derivation.",
        "End-to-end encryption with client-side keys.",
        "Zero-knowledge encryption keeps your notes private.",
    ],
}


def _generate(messages: Sequence[Message]) -> str:
    """Return the next draft: one further down the list for every piece of feedback received."""
    prompt = _prompt(messages)
    revision = sum(line.startswith("- ") for line in prompt.splitlines())
    drafts = next(drafts for topic, drafts in DRAFTS.items() if topic in prompt)
    return drafts[min(revision, len(drafts) - 1)]


JARGON = ("CRDT", "sync engine", "local-first", "E2EE", "zero-knowledge", "client-side")
MAX_CHARS = 60


def _evaluate(messages: Sequence[Message]) -> str:
    """Judge the attempt that is really in the prompt: measure it, look for jargon."""
    attempt = _prompt(messages).split("Attempt:")[-1].strip()
    problems = []
    if len(attempt) > MAX_CHARS:
        problems.append(f"too long ({len(attempt)} characters, limit {MAX_CHARS})")
    found = [word for word in JARGON if word.lower() in attempt.lower()]
    if found:
        problems.append("jargon: " + ", ".join(found))
    return "PASS" if not problems else ("; ".join(problems)).capitalize() + "."


def scripted_model() -> ScriptedLLM:
    """The stand-in model. The first rule whose text appears in the prompt answers."""
    return ScriptedLLM(
        rules={
            "Summarize this changelog": _summarize,
            "Write a two-sentence release announcement": (
                "Tern 2.4 is out. Your notes now open and save without a connection, "
                "and edits from two devices no longer overwrite each other."
            ),
            "Translate this announcement": (
                "Ya está disponible Tern 2.4. Tus notas ahora se abren y se guardan sin "
                "conexión, y las ediciones desde dos dispositivos ya no se sobrescriben."
            ),
            "Classify the text below": _classify,
            "You are a billing specialist": (
                "Your renewal was charged twice. I have flagged the second charge for a "
                "refund, which arrives within 5 business days."
            ),
            "You are a support engineer": (
                "The PDF preview in version 2.3 crashes on files with embedded fonts. "
                "Update to 2.4, or turn previews off under Settings > Attachments."
            ),
            "Answer this customer briefly": (
                "There is no student plan yet. The free tier covers up to 3 devices."
            ),
            "for security problems": _review("security"),
            "for performance problems": _review("performance"),
            "for bugs and edge cases": _review("correctness"),
            "Forum rules:": _vote(strictness=2, wrong_about="garbage"),
            "You are a strict moderator": _vote(strictness=1),
            "You are a lenient moderator": _vote(strictness=3),
            "Break this task into": _plan,
            "You are one worker": _work,
            "Combine these results": _synthesize,
            "Evaluate the attempt": _evaluate,
            "Write: ": _generate,
        }
    )


# ------------------------------------------------------------------------- the runs


@dataclass(frozen=True)
class Run:
    """One pattern run on one input: what went in, what happened, what came out."""

    pattern: str
    case: str
    label: str
    input: str
    events: tuple[Event, ...]
    result: str
    outcome: str


def _run_chain(llm: LLM, text: str) -> tuple[str, str]:
    result = chain(llm, text, CHAIN_STEPS, CHAIN_GATES)
    if result is None:
        return "", "stopped at the gate"
    return result, "passed the gate"


def _run_route(llm: LLM, text: str) -> tuple[str, str]:
    label, answer = route(llm, text, ROUTES, fallback=ROUTE_FALLBACK)
    return answer, f"routed to {label}"


def _run_sections(llm: LLM, text: str) -> tuple[str, str]:
    return parallel_sections(llm, text, SECTIONS), f"{len(SECTIONS)} reviews joined"


def _run_vote(llm: LLM, text: str) -> tuple[str, str]:
    hide, votes = parallel_vote(llm, text, VOTERS)
    result = "hide the comment" if hide else "keep the comment"
    return result, f"{sum(votes)} of {len(votes)} voted to hide"


def _run_orchestrate(llm: LLM, text: str) -> tuple[str, str]:
    result = orchestrate(llm, text)
    workers = sum(1 for event in getattr(llm, "events", ()) if event.node.startswith("worker_"))
    return result, f"{workers} workers"


def _run_evaluate(llm: LLM, text: str) -> tuple[str, str]:
    draft, accepted, rounds = evaluate_optimize(llm, text, CRITERIA)
    outcome = f"accepted in round {rounds}" if accepted else f"not accepted after {rounds} rounds"
    return draft, outcome


#: Pattern id -> (function that runs it, {case id: (label shown on the page, input)}).
CASES: dict[str, tuple[Callable[[LLM, str], tuple[str, str]], dict[str, tuple[str, str]]]] = {
    "chain": (
        _run_chain,
        {
            "clear": ("A clear changelog", CHANGELOGS["clear"]),
            "vague": ("A vague changelog", CHANGELOGS["vague"]),
        },
    ),
    "route": (
        _run_route,
        {
            "charge": ("Charged twice", TICKETS["charge"]),
            "crash": ("App crashes", TICKETS["crash"]),
            "discount": ("Student discount", TICKETS["discount"]),
        },
    ),
    "sections": (
        _run_sections,
        {
            "find_user": ("find_user", SNIPPETS["find_user"]),
            "load_tags": ("load_tags", SNIPPETS["load_tags"]),
        },
    ),
    "vote": (
        _run_vote,
        {
            "spam": ("Spam", COMMENTS["spam"]),
            "insult": ("An insult", COMMENTS["insult"]),
            "harsh": ("Harsh feedback", COMMENTS["harsh"]),
        },
    ),
    "orchestrate": (
        _run_orchestrate,
        {
            "faq": ("A FAQ entry", DOC_REQUESTS["faq"]),
            "guide": ("A migration guide", DOC_REQUESTS["guide"]),
        },
    ),
    "evaluate": (
        _run_evaluate,
        {
            "dark_mode": ("Dark mode", TAGLINES["dark_mode"]),
            "offline": ("Offline mode", TAGLINES["offline"]),
            "encryption": ("Encryption", TAGLINES["encryption"]),
        },
    ),
}


def run_case(pattern: str, case: str, llm: LLM | None = None) -> Run:
    """Run one pattern on one of its inputs and return everything that happened."""
    runner, cases = CASES[pattern]
    label, text = cases[case]
    tracer = TracingLLM(llm or scripted_model())
    result, outcome = runner(tracer, text)
    return Run(pattern, case, label, text, tuple(tracer.events), result, outcome)


def run_all(llm: LLM | None = None) -> list[Run]:
    """Every pattern on every one of its inputs, in the order of ``CASES``."""
    return [run_case(pattern, case, llm) for pattern, (_, cases) in CASES.items() for case in cases]
