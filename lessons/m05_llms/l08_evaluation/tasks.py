"""A 200-question benchmark written for this lesson.

Five tasks of 40 multiple-choice questions each, built from the small tables
below with a fixed seed. It is deliberately small and plain: the point of the
lesson is what you can and cannot conclude from 200 questions, and you can
read every one of them.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

SEED = 0


@dataclass(frozen=True)
class Question:
    task: str
    prompt: str  # the text the model sees
    options: tuple[str, ...]  # possible continuations, each starting with a space
    answer: int  # index of the correct option


TASKS = {
    "capitals": "Capitals",
    "antonyms": "Opposites",
    "categories": "Categories",
    "agreement": "Grammar",
    "arithmetic": "Arithmetic",
}

# Country: (capital, three other well-known cities of the same country). The wrong options
# are cities a careless reader would pick, which is what makes a question informative.
CAPITALS = {
    "France": ("Paris", "Lyon", "Marseille", "Nice"),
    "Germany": ("Berlin", "Munich", "Hamburg", "Frankfurt"),
    "Italy": ("Rome", "Milan", "Naples", "Venice"),
    "Spain": ("Madrid", "Barcelona", "Seville", "Valencia"),
    "Portugal": ("Lisbon", "Porto", "Braga", "Faro"),
    "Japan": ("Tokyo", "Osaka", "Kyoto", "Nagoya"),
    "China": ("Beijing", "Shanghai", "Shenzhen", "Guangzhou"),
    "Russia": ("Moscow", "Kazan", "Sochi", "Novosibirsk"),
    "Egypt": ("Cairo", "Alexandria", "Giza", "Luxor"),
    "Greece": ("Athens", "Thessaloniki", "Patras", "Corinth"),
    "Ireland": ("Dublin", "Cork", "Galway", "Limerick"),
    "Poland": ("Warsaw", "Krakow", "Gdansk", "Lodz"),
    "Austria": ("Vienna", "Salzburg", "Graz", "Innsbruck"),
    "Sweden": ("Stockholm", "Gothenburg", "Malmo", "Uppsala"),
    "Norway": ("Oslo", "Bergen", "Trondheim", "Stavanger"),
    "Finland": ("Helsinki", "Tampere", "Turku", "Espoo"),
    "Denmark": ("Copenhagen", "Aarhus", "Odense", "Aalborg"),
    "Hungary": ("Budapest", "Debrecen", "Szeged", "Pecs"),
    "Cuba": ("Havana", "Santiago", "Camaguey", "Holguin"),
    "Peru": ("Lima", "Cusco", "Arequipa", "Trujillo"),
    "Chile": ("Santiago", "Valparaiso", "Concepcion", "Antofagasta"),
    "Kenya": ("Nairobi", "Mombasa", "Kisumu", "Nakuru"),
    "Thailand": ("Bangkok", "Phuket", "Pattaya", "Chiang Mai"),
    "Vietnam": ("Hanoi", "Saigon", "Hue", "Haiphong"),
    "Iran": ("Tehran", "Isfahan", "Shiraz", "Tabriz"),
    "Iraq": ("Baghdad", "Basra", "Mosul", "Erbil"),
    "Syria": ("Damascus", "Aleppo", "Homs", "Latakia"),
    "Lebanon": ("Beirut", "Tripoli", "Sidon", "Tyre"),
    "Belgium": ("Brussels", "Antwerp", "Ghent", "Bruges"),
    "Canada": ("Ottawa", "Toronto", "Montreal", "Vancouver"),
    "Australia": ("Canberra", "Sydney", "Melbourne", "Perth"),
    "Turkey": ("Ankara", "Istanbul", "Izmir", "Antalya"),
    "Indonesia": ("Jakarta", "Surabaya", "Bandung", "Medan"),
    "Venezuela": ("Caracas", "Maracaibo", "Valencia", "Barquisimeto"),
    "Romania": ("Bucharest", "Cluj", "Timisoara", "Brasov"),
    "Bulgaria": ("Sofia", "Plovdiv", "Varna", "Burgas"),
    "Switzerland": ("Bern", "Zurich", "Geneva", "Basel"),
    "Afghanistan": ("Kabul", "Kandahar", "Herat", "Jalalabad"),
    "Pakistan": ("Islamabad", "Karachi", "Lahore", "Peshawar"),
    "Bangladesh": ("Dhaka", "Chittagong", "Khulna", "Sylhet"),
}

ANTONYMS = {
    "hot": "cold", "big": "small", "up": "down", "fast": "slow", "happy": "sad",
    "early": "late", "open": "closed", "rich": "poor", "strong": "weak", "tall": "short",
    "wet": "dry", "hard": "soft", "full": "empty", "young": "old", "good": "bad",
    "clean": "dirty", "cheap": "expensive", "thick": "thin", "loud": "quiet",
    "heavy": "light", "true": "false", "alive": "dead", "inside": "outside", "love": "hate",
    "day": "night", "north": "south", "east": "west", "black": "white", "top": "bottom",
    "first": "last", "push": "pull", "buy": "sell", "above": "below", "before": "after",
    "always": "never", "wide": "narrow", "deep": "shallow", "rough": "smooth",
    "asleep": "awake", "easy": "difficult",
}  # fmt: skip

CATEGORIES = {
    "bird": ["sparrow", "robin", "pigeon", "parrot", "falcon"],
    "fish": ["salmon", "trout", "tuna", "cod", "herring"],
    "tool": ["hammer", "wrench", "screwdriver", "chisel", "saw"],
    "fruit": ["banana", "peach", "pear", "plum", "lemon"],
    "insect": ["beetle", "wasp", "moth", "cricket", "mosquito"],
    "tree": ["pine", "maple", "birch", "willow", "cedar"],
    "flower": ["rose", "tulip", "daisy", "lily", "daffodil"],
    "vehicle": ["truck", "bus", "tractor", "scooter", "van"],
}

NOUNS = [
    "key", "book", "teacher", "doctor", "picture", "letter", "author", "pilot", "farmer",
    "student", "window", "bottle", "dog", "girl", "boy", "car", "manager", "painter",
    "singer", "driver",
]  # fmt: skip
PREPOSITIONS = ["near", "behind", "next to", "beside"]


def _others(rng: np.random.Generator, pool: list[str], correct: str, n: int) -> list[str]:
    """``n`` wrong options drawn from the other answers of the same task."""
    candidates = [item for item in pool if item != correct]
    return [candidates[i] for i in rng.choice(len(candidates), size=n, replace=False)]


def _question(rng: np.random.Generator, task: str, prompt: str, right: str, wrong: list[str]):
    """Shuffle the options so that the position of the right one carries no information."""
    options = [right, *wrong]
    order = rng.permutation(len(options))
    shuffled = tuple(f" {options[i]}" for i in order)
    return Question(task, prompt, shuffled, int(np.argmax(order == 0)))


# region: tasks
def build_benchmark(seed: int = SEED) -> list[Question]:
    """All 200 questions, in a fixed order."""
    rng = np.random.default_rng(seed)
    questions = []
    for country, (capital, *cities) in CAPITALS.items():
        questions.append(
            _question(rng, "capitals", f"The capital of {country} is", capital, cities)
        )
    for word, opposite in ANTONYMS.items():
        wrong = _others(rng, [o for o in ANTONYMS.values() if o != word], opposite, 3)
        questions.append(_question(rng, "antonyms", f"The opposite of {word} is", opposite, wrong))
    for category, members in CATEGORIES.items():
        for member in members:
            wrong = _others(rng, list(CATEGORIES), category, 3)
            questions.append(
                _question(rng, "categories", f"A {member} is a kind of", category, wrong)
            )
    # Every question is asked once: a repeated question adds to the count, not to the evidence.
    asked = set()
    while len(asked) < 40:
        k = len(asked)
        # The subject and the noun right before the verb disagree in number, so a model
        # that only looks at the last noun gets every one of these wrong.
        subject, other = (NOUNS[i] for i in rng.choice(len(NOUNS), size=2, replace=False))
        preposition = PREPOSITIONS[k % len(PREPOSITIONS)]
        if k % 2 == 0:
            prompt, right, wrong = f"The {subject} {preposition} the {other}s", "is", ["are"]
        else:
            prompt, right, wrong = f"The {subject}s {preposition} the {other}", "are", ["is"]
        if prompt in asked:
            continue
        asked.add(prompt)
        questions.append(_question(rng, "agreement", prompt, right, wrong))
    pairs = [(a, b) for a in range(2, 10) for b in range(2, 10)]
    for pick in rng.choice(len(pairs), size=40, replace=False):
        a, b = pairs[pick]
        near = [a + b + d for d in (-2, -1, 1, 2, 10)]
        wrong = [str(near[i]) for i in rng.choice(len(near), size=3, replace=False)]
        questions.append(_question(rng, "arithmetic", f"{a} + {b} =", str(a + b), wrong))
    return questions


# endregion


def chance_level(task: str | None, questions: list[Question]) -> float:
    """Expected accuracy of blind guessing on a task (or on everything)."""
    chosen = [q for q in questions if task is None or q.task == task]
    return float(np.mean([1 / len(q.options) for q in chosen]))
