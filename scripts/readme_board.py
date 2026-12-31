"""Draw the README's title and its board of module tiles as SVG files in docs/readme/.

    uv run --no-project --with fonttools --with brotli python scripts/readme_board.py

Run it when a module changes its title or its number of lessons: `build-readme.mjs` says so. It
needs the site's dependencies (`pnpm run setup`), because it takes the fonts and colors from there.

GitHub shows an SVG but blocks fonts, pictures and scripts inside it. So letters are drawn as
outlines and movement is plain CSS. Each drawing builds up once and stops; the file itself holds
the finished picture, which is what a reader with reduced motion sees.
"""

import json
import random
import re
from html import escape
from itertools import pairwise
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "readme"
FONTS = ROOT / "web" / "node_modules" / "@fontsource-variable"
TOKENS = (ROOT / "web" / "src" / "styles" / "tokens.css").read_text(encoding="utf-8")
# The data palette, as it looks on an instrument. A tile takes the color of what its module is about.
COLOR = dict(re.findall(r"--lum-(\w+): (#[0-9a-f]{6});", TOKENS))
SCREEN, INK, SOFT = "#0e1519", "#e2ebec", "#b9c5c9"
THEMES = {"dark": ("#e6eaeb", "#aab4b8"), "light": ("#18212b", "#47525f")}


class Font:
    def __init__(self, file: str, **axes: float):
        font = instantiateVariableFont(TTFont(FONTS / file), axes)
        self.glyphs, self.names = font.getGlyphSet(), font.getBestCmap()
        self.em = font["head"].unitsPerEm

    def width(self, text: str, size: float) -> float:
        return sum(self.glyphs[self.names[ord(c)]].width for c in text) * size / self.em

    def draw(self, text: str, x: float, y: float, size: float, fill: str, middle=False) -> str:
        if middle:
            x -= self.width(text, size) / 2
        pen, k = (
            SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".removesuffix(".0")),
            size / self.em,
        )
        for c in text:
            glyph = self.glyphs[self.names[ord(c)]]
            glyph.draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
            x += glyph.width * k
        return f'<path fill="{fill}" d="{pen.getCommands()}"/>'

    def wrap(self, text: str, size: float, room: float) -> list[str]:
        lines = [""]
        for word in text.split():
            longer = f"{lines[-1]} {word}".strip()
            if self.width(longer, size) <= room:
                lines[-1] = longer
            else:
                lines.append(word)
        return lines


TITLE = Font("fraunces/files/fraunces-latin-opsz-normal.woff2", opsz=144, wght=520)
SERIF = Font("fraunces/files/fraunces-latin-opsz-normal.woff2", opsz=30, wght=560)
SANS_FILE = "atkinson-hyperlegible-next/files/atkinson-hyperlegible-next-latin-wght-normal.woff2"
SANS, BOLD = Font(SANS_FILE, wght=450), Font(SANS_FILE, wght=650)


def save(name: str, width: int, height: int, label: str, body: str, css: str = "") -> None:
    style = f"<style>{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
        f'height="{height}" role="img" aria-label="{escape(label)}">{style if css else ""}{body}</svg>\n',
        encoding="utf-8",
    )


# ---------------------------------------------------------------- the small drawing on each tile
def dot(x, y, r, color):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}"/>'


def bar(x, y, w, h, color, opacity=1.0, r=3):
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{r}" '
        f'fill="{color}" opacity="{opacity:.2f}"/>'
    )


def box(x, y, w, h, color, opacity=1.0):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="{color}" '
        f'stroke-width="1.6" opacity="{opacity}"/>'
    )


def line(d, color, opacity=1.0, w=3.0):
    return (
        f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" opacity="{opacity}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def drawing(key: str, c: str) -> list[str]:
    """The parts of a tile's drawing, in the order they appear. It fills x 160-304, y 14-114."""
    rng = random.Random(3)
    if key == "m00_start_here":
        return [
            f'<circle cx="{246 - r * 0.55:.0f}" cy="66" r="{r}" fill="{c}" fill-opacity=".13" '
            f'stroke="{c}" stroke-width="2"/>'
            for r in (50, 36, 22, 9)
        ]
    if key == "m01_learning_from_data":
        points = [(170 + k * 14, 104 - k * 9 + rng.uniform(-13, 13)) for k in range(9)]
        return [dot(x, y, 4, COLOR["token"]) for x, y in points] + [line("M164 110L294 26", c)]
    if key == "m02_neural_networks":
        layers = [[(176, 40), (176, 92)], [(232, 22), (232, 66), (232, 110)], [(288, 66)]]
        links = [
            line(f"M{a} {b}L{x} {y}", c, 0.6, 2)
            for left, right in pairwise(layers)
            for a, b in left
            for x, y in right
        ]
        return (
            [dot(x, y, 8, c) for x, y in layers[0]]
            + links[:6]
            + [dot(x, y, 8, c) for x, y in layers[1]]
            + links[6:]
            + [dot(288, 66, 8, c)]
        )
    if key == "m03_text_to_numbers":
        words = [bar(x, 24, w, 26, c, r=5) for x, w in ((166, 50), (222, 30), (258, 38))]
        cells = [
            bar(
                170 + k * 18.4,
                68 + r * 18,
                15,
                14,
                COLOR["vector"],
                0.3 + (k * 7 + r * 5) % 6 * 0.13,
                2,
            )
            for r in range(3)
            for k in range(7)
        ]
        return words + cells
    if key == "m04_transformer":
        arcs = []
        for k in range(6):
            x, top, strong = 168 + k * 21, 100 - (6 - k) * 17, k == 1
            arcs.append(
                line(
                    f"M294 100C294 {top} {x} {top} {x} 100",
                    c,
                    1 if strong else 0.4,
                    5 if strong else 2,
                )
            )
        return [dot(168 + k * 21, 100, 5, c) for k in range(7)] + arcs
    if key == "m05_llms":
        chances = (1, 0.8, 0.52, 0.3, 0.17)
        return [
            bar(170, 24 + k * 20, 122 * p, 12, c, 0.55 if k else 1) for k, p in enumerate(chances)
        ]
    if key == "m06_working_with_llms":
        return [
            line("M190 24C176 24 184 62 172 66C184 70 176 108 190 108", c),
            bar(202, 38, 60, 8, INK, 0.8),
            bar(202, 62, 42, 8, c),
            bar(202, 86, 54, 8, INK, 0.8),
            line("M278 24C292 24 284 62 296 66C284 70 292 108 278 108", c),
        ]
    if key == "m07_rag":
        page = [
            bar(168, 24 + k * 19, 58 - k % 3 * 10, 9, c if k == 2 else INK, 1 if k == 2 else 0.35)
            for k in range(5)
        ]
        others = [dot(x, y, 5, "#6b777c") for x, y in ((272, 88), (292, 74), (254, 102))]
        return page + others + [line("M232 66C252 66 250 44 270 44", c), dot(280, 44, 9, c)]
    if key == "m08_agents":
        return [
            bar(227, 53, 26, 26, c, r=5),
            line("M272 36A44 44 0 1 0 282 74", c),
            line("M274 16L274 38L252 38", c),
        ]
    if key == "m09_generative_media":
        cells = []
        for r in range(6):
            for k in range(8):
                shape = 0.95 if (k - 5.5) ** 2 + (r - 2.5) ** 2 < 6 else 0.13
                shade = rng.uniform(0.1, 0.9) if k < 3 else shape
                cells.append((k, bar(166 + k * 16.4, 20 + r * 15.4, 14, 13, c, shade, 2)))
        return [cell for _, cell in sorted(cells, key=lambda pair: pair[0])]
    if key == "m10_reinforcement_learning":
        floor = "".join(
            bar(170 + k * 25, 18 + r * 25, 22, 22, INK, 0.12) for k in range(5) for r in range(4)
        )
        walk = "M181 104L206 104L206 79L231 79L231 54L256 54L256 29L278 29"
        return [f"<g>{floor}</g>", line(walk, c, w=4), dot(281, 29, 8, COLOR["prob"])]
    if key == "m11_beyond_transformers":
        filled = (5, 0, 10, 3, 6)
        place = [(168 + k % 4 * 32, 26 + k // 4 * 30) for k in range(12)]
        return [f"<g>{''.join(box(x, y, 27, 20, c, 0.6) for x, y in place)}</g>"] + [
            bar(*place[k], 27, 20, c, r=4) for k in filled
        ]
    if key == "m12_production_and_responsibility":
        spans = [(0, 60), (18, 48), (30, 82), (52, 40), (66, 60)]
        return [
            bar(168 + start, 24 + k * 18, size, 11, c, 0.4 + 0.12 * k)
            for k, (start, size) in enumerate(spans)
        ] + [line("M298 16L298 112", INK, 0.5, 2)]
    if key == "m13_capstones":
        return [
            bar(170, 78, 54, 30, c, r=4),
            bar(230, 78, 54, 30, c, 0.55, 4),
            bar(200, 44, 54, 30, c, 0.75, 4),
            box(230, 14, 40, 26, c),
        ]
    if key == "m14_java_ai":
        return [
            line("M184 56L184 84C184 104 260 104 260 84L260 56Z", c),
            line("M260 62C284 60 284 86 258 86", c),
            line("M208 42C202 32 214 28 208 18", c, 0.6),
            line("M234 42C228 32 240 28 234 18", c, 0.6),
        ]
    if key == "m15_ai_engineering":
        rows = []
        for k in range(3):
            y = 32 + k * 30
            rows += [
                bar(208, y - 4, 86 - k * 16, 9, INK, 0.4),
                line(f"M172 {y}L180 {y + 8}L194 {y - 8}", c),
            ]
        return rows
    if key == "routes":
        return [
            dot(170, 96, 8, c),
            line("M170 96C210 96 200 30 240 30L292 30", c),
            line("M170 96C220 96 220 66 250 66L292 66", c, 0.6),
            line("M170 96L292 102", c, 0.35),
            dot(294, 30, 8, c),
        ]
    if key == "tests":
        rows = []
        for k in range(3):
            fill = c if k == 1 else "none"
            rows.append(
                f'<circle cx="182" cy="{32 + k * 32}" r="10" fill="{fill}" stroke="{c}" stroke-width="3"/>'
            )
            rows.append(bar(206, 28 + k * 32, 84 - k * 12, 9, INK, 0.4))
        return rows
    if key == "ghost-driver":
        track = "M196 28C236 6 298 24 292 62C288 104 232 78 210 104C186 122 160 60 196 28Z"
        return [
            line(track, INK, 0.18, 16),
            line("M196 28C236 6 298 24 292 62", c, w=4),
            dot(292, 62, 8, COLOR["prob"]),
        ]
    if key == "bank-statement":
        paper = "M190 16L270 16L270 110L256 100L243 110L230 100L217 110L203 100L190 110Z"
        kinds = ("prob", "grad", "token")
        rows = [
            f"<g>{bar(202, 32 + k * 18, 30, 7, INK, 0.4)}{bar(242, 32 + k * 18, 16, 7, COLOR[kind])}</g>"
            for k, kind in enumerate(kinds)
        ]
        return [line(paper, c), *rows]
    raise SystemExit(f"readme_board.py has no drawing for {key}. Add one to drawing().")


def build_up(parts: list[str], start: float) -> tuple[str, str]:
    """The parts one after another, over a faint copy of the whole. Returns the SVG and its CSS."""
    css = ["@keyframes f{from{opacity:0}}@keyframes d{from{stroke-dashoffset:1}}"]
    body = [f'<g opacity=".22">{"".join(parts)}</g>']
    for n, part in enumerate(parts):
        at = start + n * 0.9 / len(parts)
        drawn = part.startswith("<path")
        css.append(
            f".a{n}{{animation:{'d .7s' if drawn else 'f .15s'} {at:.2f}s ease-out backwards}}"
        )
        if drawn:  # a line draws itself; anything else appears
            part = part.replace(
                "<path", f'<path class="a{n}" pathLength="1" stroke-dasharray="1"', 1
            )
        else:
            part = f'<g class="a{n}">{part}</g>'
        body.append(part)
    return "".join(body), "".join(css)


def tile(key: str, number: str, title: str, note: str, kind: str, start: float) -> None:
    c = COLOR[kind]
    art, css = build_up(drawing(key, c), start)
    body = (
        f'<rect x="2" y="2" width="316" height="236" rx="12" fill="{SCREEN}" stroke="{c}" '
        f'stroke-opacity=".7" stroke-width="3"/>{art}'
    )
    if number:
        body += SERIF.draw(number, 20, 68, 62, INK)
    lines = BOLD.wrap(title, 29, 288)
    top = 186 - 32 * (len(lines) - 1)
    for k, text in enumerate(lines):
        body += BOLD.draw(text, 18, top + 32 * k, 29, INK)
    save(key, 320, 240, f"{title}, {note}", body + SANS.draw(note, 18, 220, 24, SOFT), css)


# One color per module, by what it is mostly about (docs/DESIGN.md, "The data palette").
KINDS = "vector grad param token attention prob token attention tool vector grad param prob tool token prob"
STAGES = [
    "Start with|the ideas",
    "Meet the|language model",
    "Go wider",
    "Build|for real",
    "Take|a detour",
]
DETOURS = [
    ("routes", "Pick a route", "if time is short", "vector"),
    ("tests", "Final tests", "see what stuck", "prob"),
    ("ghost-driver", "Ghost driver", "a racing game lab", "attention"),
    ("bank-statement", "Bank statement", "an everyday project", "token"),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    modules = json.loads((ROOT / "curriculum.json").read_text(encoding="utf-8"))["modules"]
    for n, (module, kind) in enumerate(zip(modules, KINDS.split(), strict=True)):
        note = f"{len(module['lessons'])} lessons"
        tile(module["id"], str(n), module["title"], note, kind, 0.4 + n * 0.09)
    for n, (key, title, note, kind) in enumerate(DETOURS):
        tile(key, "", title, note, kind, 0.4 + (16 + n) * 0.09)
    for theme, (ink, soft) in THEMES.items():
        name = "AI Inside Out"
        save(f"title-{theme}", 1000, 128, name, TITLE.draw(name, 500, 96, 112, ink, middle=True))
        save(
            f"title-{theme}-phone", 600, 110, name, TITLE.draw(name, 300, 84, 98, ink, middle=True)
        )
        for n, words in enumerate(STAGES):
            lines = words.split("|")
            body = "".join(
                SERIF.draw(text, 14, 140 - 42 * (len(lines) - 1 - k), 37, ink)
                for k, text in enumerate(lines)
            )
            arrow = f'<path d="M14 188H300M288 178L300 188L288 198" fill="none" stroke="{soft}" stroke-width="2.4"/>'
            save(f"stage-{n}-{theme}", 320, 240, words.replace("|", " "), body + arrow)
    print(f"docs/readme/: {len(list(OUT.glob('*.svg')))} drawings")


if __name__ == "__main__":
    main()
