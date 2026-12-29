"""The word packs: a topic, the eight words on the table, and a clue vocabulary.

The language-model players may say any word. The clue vocabulary is for the
association bots (``bots.py``), which can only pick clues they have numbers for.
The vocabulary is written by hand; how strongly each clue is tied to each word on
the table is not: ``associations.py`` measures that with an embedding model.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Pack:
    topic: str
    candidates: tuple[str, ...]
    clues: tuple[str, ...]  # hand-written vocabulary, about eight per candidate plus a few generic


def _pack(topic: str, table: dict[str, str], generic: str) -> Pack:
    clues: list[str] = []
    for words in [*table.values(), generic]:
        clues.extend(word for word in words.split() if word not in clues)
    return Pack(topic, tuple(table), tuple(clues))


PACKS: tuple[Pack, ...] = (
    _pack(
        "In the kitchen",
        {
            "kettle": "steam boil tea whistle spout water morning pour",
            "toaster": "bread crumbs slice breakfast crispy burnt spring butter",
            "fridge": "cold milk magnet leftovers door shelf hum ice",
            "oven": "bake roast heat cake timer tray pizza glove",
            "blender": "smoothie blades loud mix fruit puree lid spin",
            "sink": "tap dishes drain soap rinse sponge plug wash",
            "pan": "fry sizzle handle egg oil stove flip pancake",
            "knife": "sharp chop cut blade slice edge board steel",
        },
        "cooking food counter chef",
    ),
    _pack(
        "Weather",
        {
            "rain": "umbrella drops wet puddle cloud drizzle gutter boots",
            "snow": "white flakes sled winter shovel cold blanket ski",
            "fog": "mist gray blur horn thick morning damp ghost",
            "thunder": "rumble storm loud boom lightning roll shake clap",
            "wind": "gust kite blow howl sail breeze leaves turbine",
            "hail": "ice stones dent pellets bounce hard car roof",
            "rainbow": "colors arc prism gold after seven bridge light",
            "frost": "window crystal morning grass brittle chill glass scrape",
        },
        "sky forecast outside season",
    ),
    _pack(
        "Musical instruments",
        {
            "piano": "keys black white pedal grand chopin tuner bench",
            "violin": "bow strings fiddle chin orchestra shrill concerto solo",
            "drum": "beat sticks rhythm bang skin march loud snare",
            "flute": "breath silver whistle holes airy pan bird high",
            "guitar": "chords pick strum frets rock campfire acoustic amp",
            "trumpet": "brass valves fanfare jazz blast lips military bright",
            "harp": "angel pluck gold tall heaven glissando strings ireland",
            "accordion": "squeeze bellows polka buttons folk paris street fold",
        },
        "music sound play melody",
    ),
    _pack(
        "Animals",
        {
            "lion": "mane roar pride king savanna gold hunt africa",
            "elephant": "trunk tusk memory gray huge ivory herd ears",
            "giraffe": "neck tall spots leaves tongue tower africa legs",
            "penguin": "ice waddle tuxedo antarctic fish slide egg colony",
            "owl": "night hoot wise eyes feather barn silent mouse",
            "shark": "fin teeth ocean jaws predator gray hunt swim",
            "wolf": "howl pack moon fur forest gray hunt wild",
            "bee": "honey buzz sting hive pollen queen stripes flower",
        },
        "wild creature zoo nature",
    ),
    _pack(
        "Places",
        {
            "beach": "sand waves towel shell sunburn tide dunes surf",
            "library": "books quiet shelves card silence borrow study whisper",
            "airport": "gate luggage runway passport delay terminal boarding security",
            "hospital": "nurse ward surgery beds emergency doctor ambulance visit",
            "museum": "exhibit paintings fossils guide gallery ancient ticket statue",
            "farm": "barn tractor crops hay fence harvest rooster field",
            "castle": "moat tower knight drawbridge stone king dungeon siege",
            "lighthouse": "beam coast ships rocks keeper spiral night warning",
        },
        "building visit trip town",
    ),
    _pack(
        "Space",
        {
            "moon": "crater tide night phases cheese eclipse silver landing",
            "sun": "bright heat day flare yellow burn dawn solar",
            "comet": "tail ice streak orbit halley dust rare glow",
            "rocket": "launch fuel countdown boost thrust flame stage pad",
            "astronaut": "suit helmet float walk training crew hero mission",
            "telescope": "lens zoom observe mirror dome focus hubble stars",
            "planet": "orbit ring mars round world gas rock sphere",
            "satellite": "signal dish orbit broadcast spy relay antenna map",
        },
        "sky far cosmos science",
    ),
    _pack(
        "Jobs",
        {
            "baker": "bread flour dawn oven dough crust pastry yeast",
            "pilot": "cockpit wings captain altitude uniform takeoff radio sky",
            "dentist": "teeth drill chair cavity floss smile numb braces",
            "firefighter": "hose ladder siren smoke helmet rescue truck brave",
            "farmer": "tractor crops soil harvest dawn boots cattle seed",
            "painter": "brush canvas colors easel ladder coat portrait wall",
            "detective": "clues magnifier mystery suspect trench case evidence alibi",
            "sailor": "anchor deck knots rope sea voyage mast navy",
        },
        "work career uniform shift",
    ),
    _pack(
        "Inside a language model",
        {
            "token": "piece split chunk vocabulary count subword unit id",
            "embedding": "vector space nearby meaning dimensions map coordinates similar",
            "attention": "focus weights heads look query relevant matrix context",
            "gradient": "slope descent downhill derivative step direction steep update",
            "prompt": "instruction ask system write question template request input",
            "dataset": "examples rows collection labeled corpus split samples train",
            "loss": "error minimize wrong lower penalty curve measure score",
            "temperature": "random sampling creative heat dial variety softmax hot",
        },
        "model learning neural numbers",
    ),
)


def pack_for(topic: str) -> Pack:
    for pack in PACKS:
        if pack.topic == topic:
            return pack
    raise KeyError(f"No pack with topic {topic!r}.")
