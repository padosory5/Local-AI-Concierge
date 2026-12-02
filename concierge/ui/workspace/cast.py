"""The cast: the small characters the workspace window gives its helpers.

One character is drawn in layers (the hair behind the shoulders, the body, the head, a
face, and what it works at), so every helper gets a face of its own from the same few
drawings: the page picks a hair style and colour from the helper's name, and a coat and
a thing to work at from what kind of helper it is. Each layer is rows of one-letter inks
('.' is see-through), so a drawing can be read and changed by hand, and the page gets
them as text (web/parts.js) and needs no picture files.

    python -m concierge.ui.workspace.cast             writes web/parts.js again
    python -m concierge.ui.workspace.cast sheet.png   also a sheet of every pose, to look at
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PARTS_FILE = Path(__file__).parent / "web" / "parts.js"
SIZE = 40  # art pixels each way; the page shows them two or four times as big

# Inks that are the same for everyone.
FIXED = {
    "K": "#1d1826",  # the line round everything
    "s": "#f8e2d2", "d": "#e6bca6", "p": "#f3a79d",  # skin, its shade, a blush
    "e": "#2b1c26", "w": "#fffaf4", "m": "#c9686a",  # an eye, white, a mouth
    "t": "#c4b4cc",  # a hair tie, in the app's lilac
    "L": "#3d3c57", "M": "#2e2d45", "E": "#5b5a80", "G": "#ffe9a6",  # a screen's back, its shade, its edge, its light
    "c": "#b88a5e", "C": "#d3a878", "q": "#8f6844", "T": "#eadfc6",  # cardboard and its tape
    "W": "#f3eee2", "n": "#b9b3a4", "o": "#9aa0b4", "y": "#e9c35a",  # paper, its lines, a clip, a pencil or a highlight
    "B": "#58a593", "D": "#2f6f64", "R": "#c46c93", "S": "#8a3f63",  # two books
}
# Inks a helper has its own of. Hair: dark, mid, light, and the colour of its eyes.
HAIRS = {
    "brown": ("#4a2f26", "#75503f", "#a8785d", "#8a5443"),
    "black": ("#2a2740", "#3d3860", "#6a6392", "#7a6ab0"),
    "silver": ("#6e6690", "#a39bc6", "#d9d3f0", "#7d6fb5"),
    "blonde": ("#8a6a2c", "#c9a04a", "#f2d98c", "#5f8a7a"),
    "pink": ("#8a3f5c", "#c96a8c", "#f3a9c2", "#a04a6a"),
    "teal": ("#1f5650", "#2f8479", "#74c9b9", "#2f7f8a"),
    "ginger": ("#7a2f22", "#b54a30", "#e98a62", "#6f7a3a"),
}
# A coat: dark, mid, light. One for each kind of helper, and Noir's own.
COATS = {
    "noir": ("#2c2b44", "#45446c", "#6a6a98"),
    "mint": ("#1f4a44", "#2f6f64", "#58a593"),
    "sage": ("#3f5226", "#5f7a38", "#9dbb62"),
    "pink": ("#5a2a42", "#8a3f63", "#c46c93"),
    "lilac": ("#3c3157", "#5d4c86", "#8d79bd"),
    "sky": ("#24405f", "#37618e", "#6492c4"),
}
STYLES = ("pony", "bob", "twin", "long", "buns")
EYES = ("open", "up", "down", "shut", "glad")
MOUTHS = ("smile", "open", "small", "o")
# What a character works at, and the ways its hands can be: resting, the two halves of
# working, and (for a screen) switched off.
PROPS = {
    "laptop": ("rest", "a", "b", "off"),
    "screen": ("rest", "a", "b", "off"),
    "globe": ("rest", "a", "b", "off"),
    "box": ("rest", "a", "b"),
    "board": ("rest", "a", "b"),
    "page": ("rest", "a", "b"),
    "books": ("rest", "a", "b"),
}
# A pose: the eyes, the mouth, how far the head has dropped, and the hands. The page
# shows them in this order, side by side in one strip.
POSES = {
    "idle": ("open", "smile", 0, "rest"),
    "blink": ("shut", "smile", 0, "rest"),
    "work_a": ("down", "small", 0, "a"),
    "work_b": ("down", "small", 1, "b"),
    "glad": ("glad", "open", 0, "rest"),
    "ask": ("up", "o", 0, "rest"),
    "sleep": ("shut", "small", 1, "off"),
}
# Where the fringe ends, for the columns 10 to 29 of the face.
FRINGE = (17, 16, 15, 14, 14, 15, 14, 13, 13, 14, 14, 13, 12, 13, 14, 14, 15, 16, 17, 18)


class Grid:
    """A small drawing: one ink, or nothing, in every cell."""

    def __init__(self, width: int = SIZE, height: int = SIZE):
        self.width, self.height = width, height
        self.cells = [["."] * width for _ in range(height)]

    def at(self, x: int, y: int) -> str:
        return self.cells[y][x] if 0 <= x < self.width and 0 <= y < self.height else "."

    def dot(self, x: int, y: int, ink: str) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            self.cells[y][x] = ink

    def box(self, x0: int, y0: int, x1: int, y1: int, ink: str) -> None:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.dot(x, y, ink)

    def shape(self, cells: list[tuple[int, int]], ink: str, edge: str = "") -> None:
        """Fill these cells; with an edge, a line of that ink goes round them first."""
        own = set(cells)
        if edge:
            for x, y in cells:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if (x + dx, y + dy) not in own:
                        self.dot(x + dx, y + dy, edge)
        for x, y in cells:
            self.dot(x, y, ink)

    def _filled(self, draw) -> list[tuple[int, int]]:
        # Pillow fills a shape without softening its edge when the picture has one channel.
        from PIL import Image, ImageDraw

        picture = Image.new("L", (self.width, self.height), 0)
        draw(ImageDraw.Draw(picture))
        dots = picture.load()
        return [(x, y) for y in range(self.height) for x in range(self.width) if dots[x, y]]

    def oval(self, x0: int, y0: int, x1: int, y1: int, ink: str, edge: str = "") -> None:
        self.shape(self._filled(lambda d: d.ellipse((x0, y0, x1, y1), fill=255)), ink, edge)

    def corners(self, points: list[tuple[int, int]], ink: str, edge: str = "") -> None:
        self.shape(self._filled(lambda d: d.polygon(points, fill=255)), ink, edge)

    def outline(self, ink: str) -> None:
        """A line round the whole drawing, wherever it meets nothing."""
        empty = [(x, y) for y in range(self.height) for x in range(self.width) if self.cells[y][x] == "."
                 and any(self.at(x + dx, y + dy) not in (".", ink) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        for x, y in empty:
            self.cells[y][x] = ink

    def paste(self, other: "Grid", down: int = 0) -> None:
        for y in range(other.height):
            for x in range(other.width):
                if other.cells[y][x] != ".":
                    self.dot(x, y + down, other.cells[y][x])

    def rows(self) -> list[str]:
        return ["".join(row) for row in self.cells]


def back(style: str) -> Grid:
    """What shows behind the shoulders: the back of the hair, and whatever hangs from it."""
    g = Grid()
    if style == "pony":
        g.oval(28, 18, 35, 30, "h", edge="K")
        g.oval(30, 20, 33, 27, "H")
        g.dot(32, 29, "H")
    if style == "twin":
        for x0, x1 in ((1, 8), (31, 38)):
            g.oval(x0, 14, x1, 31, "h", edge="K")
            g.oval(x0 + 2, 17, x1 - 2, 28, "H")
    if style == "long":
        g.corners([(6, 14), (33, 14), (35, 37), (4, 37)], "h", edge="K")
        for x in (5, 6, 33, 34):
            g.box(x, 24, x, 35, "H")
    if style == "buns":
        for x0 in (3, 28):
            g.oval(x0, 0, x0 + 8, 8, "h", edge="K")
            g.oval(x0 + 2, 1, x0 + 6, 5, "H")
            g.box(x0 + 3, 2, x0 + 4, 2, "g")
    g.oval(7, 2, 32, 29 if style == "bob" else 26, "h", edge="K")
    for x0, y0 in {"pony": ((29, 20),), "twin": ((7, 16), (31, 16)), "buns": ((9, 7), (29, 7))}.get(style, ()):
        g.box(x0, y0, x0 + 1, y0 + 1, "t")
    return g


def body() -> Grid:
    g = Grid()
    g.oval(9, 25, 30, 44, "J", edge="K")
    g.corners([(16, 25), (23, 25), (20, 31), (19, 31)], "w")
    for i in range(5):  # the collar
        g.dot(16 + (i + 1) // 2, 26 + i, "j")
        g.dot(23 - (i + 1) // 2, 26 + i, "j")
    g.box(10, 29, 10, 33, "j")
    g.box(29, 29, 29, 33, "j")
    g.box(12, 27, 13, 27, "l")
    g.box(26, 27, 27, 27, "l")
    g.box(18, 23, 21, 25, "d")  # the neck
    return g


def head(style: str) -> Grid:
    g = Grid()
    g.oval(10, 6, 29, 24, "s", edge="K")
    for x in (10, 29):  # a little narrower at the chin
        g.dot(x, 21, "K")
    g.box(16, 24, 23, 24, "d")
    g.oval(8, 2, 31, 14, "H")
    for i, end in enumerate(FRINGE):
        g.box(10 + i, 8, 10 + i, end, "H")
        g.dot(10 + i, end, "h")
    # The locks at the sides of the face. How far down they come is most of a style.
    down = {"pony": 21, "bob": 24, "twin": 18, "long": 25, "buns": 19}[style]
    g.box(8, 9, 10, down, "H")
    g.box(29, 9, 31, down, "H")
    g.box(8, down - 1, 9, down, "h")
    g.box(30, down - 1, 31, down, "h")
    if down >= 21:
        for x in (10, 29):
            g.dot(x, down + 1, "H")
            g.dot(x, down + 2, "h")
    if style == "bob":  # it curls in under the chin
        for x in (11, 28):
            g.dot(x, 24, "H")
            g.dot(x, 25, "h")
    for x, y in ((22, 9), (22, 10), (21, 11)):  # the parting
        g.dot(x, y, "h")
    for x0, x1, y in ((12, 15, 6), (16, 19, 5), (24, 27, 5), (28, 29, 6), (11, 11, 7), (30, 30, 7)):  # the shine
        g.box(x0, y, x1, y, "g")
    g.outline("K")
    if style in ("pony", "long"):  # one loose strand on top
        for x, y in ((19, 0), (20, 0), (21, 1)):
            g.dot(x, y, "H")
        for x, y in ((18, 0), (21, 0), (22, 1)):
            g.dot(x, y, "K")
    g.box(11, 20, 12, 20, "p")
    g.box(27, 20, 28, 20, "p")
    return g


def eyes(kind: str) -> Grid:
    g = Grid()
    y = 15
    for x0 in (12, 24):
        left = x0 == 12
        lash = (x0 - (1 if left else 0), x0 + (3 if left else 4))  # a little longer outward
        if kind in ("open", "up"):
            top = y - (1 if kind == "up" else 0)
            g.box(lash[0], top, lash[1], top, "e")
            g.box(x0, top + 1, x0 + 3, top + 3, "e")
            g.box(x0 + 1, top + 3, x0 + 2, top + 3, "b")
            g.dot(x0 + 1, top + 1, "w")
        elif kind == "down":  # looking at the work: the lids half down
            g.box(lash[0], y + 1, lash[1], y + 1, "e")
            g.box(x0, y + 2, x0 + 3, y + 3, "e")
            g.box(x0 + 1, y + 3, x0 + 2, y + 3, "b")
        elif kind == "shut":
            g.box(x0, y + 2, x0 + 3, y + 2, "e")
            g.dot(x0 - 1 if left else x0 + 4, y + 1, "e")
        elif kind == "glad":  # two small arches
            g.dot(x0, y + 2, "e")
            g.box(x0 + 1, y + 1, x0 + 2, y + 1, "e")
            g.dot(x0 + 3, y + 2, "e")
    return g


def mouth(kind: str) -> Grid:
    g = Grid()
    y = 21
    if kind == "smile":
        g.box(19, y, 20, y, "m")
        g.dot(18, y - 1, "m")
        g.dot(21, y - 1, "m")
    elif kind == "open":
        g.box(19, y - 1, 20, y, "m")
        g.dot(18, y - 1, "e")
        g.dot(21, y - 1, "e")
    elif kind == "small":
        g.box(19, y, 20, y, "m")
    elif kind == "o":
        g.box(19, y - 1, 20, y, "e")
    return g


def _slab(g: Grid, x0: int, y0: int, x1: int, y1: int, face: str, edge: str, shade: str) -> None:
    """A flat thing seen from the front: its face, a lit top edge, a shaded foot, a line round it."""
    g.box(x0, y0, x1, y1, face)
    g.box(x0, y0, x1, y0, edge)
    g.box(x0, y1 - 1, x1, y1, shade)
    g.box(x0, y0 - 1, x1, y0 - 1, "K")
    g.box(x0, y1 + 1, x1, y1 + 1, "K")
    g.box(x0 - 1, y0, x0 - 1, y1, "K")
    g.box(x1 + 1, y0, x1 + 1, y1, "K")


def _hand(g: Grid, x0: int, y0: int) -> None:
    g.box(x0, y0, x0 + 3, y0 + 2, "s")
    g.box(x0, y0 - 1, x0 + 3, y0 - 1, "K")
    g.box(x0, y0 + 3, x0 + 3, y0 + 3, "K")
    g.box(x0 - 1, y0, x0 - 1, y0 + 2, "K")
    g.box(x0 + 4, y0, x0 + 4, y0 + 2, "K")


def prop(kind: str, pose: str) -> Grid:
    """What it works at, with its hands. Peeking over it is the whole character."""
    g = Grid()
    lift = 1 if kind == "box" and pose == "a" else 0  # a box is lifted, the rest are tapped at
    if kind in ("laptop", "screen", "globe"):
        _slab(g, 8, 31, 31, 38, "L", "E", "M")
        light = "E" if pose == "off" else "G"
        if kind == "globe":  # the world as a small lit ball, with the lines drawn round it
            for y, row in enumerate((".GGGG.", "G.GG.G", "GGGGGG", "G.GG.G", ".GGGG."), 32):
                for x, ink in enumerate(row, 17):
                    if ink == "G":
                        g.dot(x, y, light)
        elif kind == "laptop":  # a small cat's head, lit while the screen is on
            for x, y in ((18, 33), (21, 33), (18, 34), (19, 34), (20, 34), (21, 34), (18, 35), (19, 35), (20, 35), (21, 35), (19, 36), (20, 36)):
                g.dot(x, y, light)
        else:  # a speech bubble with three dots
            g.box(15, 33, 24, 35, light)
            g.box(16, 32, 23, 32, light)
            g.box(16, 36, 23, 36, light)
            g.dot(17, 37, light)
            for x in (17, 20, 23):
                g.dot(x, 34, "L")
    elif kind == "box":
        _slab(g, 8, 31 - lift, 31, 38 - lift, "c", "C", "q")
        g.box(19, 31 - lift, 20, 35 - lift, "T")
        g.box(23, 34 - lift, 28, 36 - lift, "W")
        g.box(24, 35 - lift, 27, 35 - lift, "n")
        g.box(10, 34 - lift, 12, 34 - lift, "q")
        g.box(10, 36 - lift, 14, 36 - lift, "q")
    elif kind == "board":  # a clipboard, its paper to us; the last line grows as it writes
        _slab(g, 9, 30, 30, 38, "c", "C", "q")
        g.box(11, 31, 28, 37, "W")
        g.box(13, 33, 26, 33, "n")
        g.box(13, 35, 26, 35, "n")
        g.box(13, 37, {"a": 16, "b": 20}.get(pose, 22), 37, "n")
        g.box(17, 28, 22, 30, "o")
        g.box(18, 27, 21, 27, "K")
        for y in (28, 29):
            g.dot(16, y, "K")
            g.dot(23, y, "K")
    elif kind == "page":  # a sheet with one line highlighted
        _slab(g, 9, 31, 30, 38, "W", "w", "n")
        g.box(12, 33, 27, 33, "n")
        g.box(11, 35, 23, 35, "y")
        g.box(12, 35, 22, 35, "q")
        g.box(11, 34, 23, 34, "y")
        g.box(11, 36, 23, 36, "y")
    elif kind == "books":
        _slab(g, 7, 35, 32, 38, "B", "B", "D")
        g.box(8, 36, 31, 36, "W")
        _slab(g, 10, 31, 29, 33, "R", "R", "S")
        g.box(11, 32, 28, 32, "W")
        g.box(24, 31, 25, 37, "t")
    g.box(4, 39, 35, 39, "K")  # the edge of the desk
    if pose in ("rest", "off"):
        if kind == "board":  # held by its sides
            _hand(g, 6, 33)
            _hand(g, 30, 33)
        else:  # fingers over its top edge
            for x0 in (10, 26):
                _hand(g, x0, 29)
                g.box(x0 + 1, 31, x0 + 2, 31, "d")
    elif kind == "box":
        for x0 in (4, 32):
            g.oval(x0, 34 - lift, x0 + 3, 36 - lift, "s", edge="K")
    elif kind == "board":  # one hand holds it, the other writes
        _hand(g, 6, 33)
        x, y = (22, 37) if pose == "a" else (26, 37)
        g.oval(x + 2, y - 2, x + 5, y, "s", edge="K")
        for i in range(4):  # the pencil, leaning
            g.dot(x + 2 - i // 2, y - 4 + i, "y")
        g.dot(x, y, "e")
    else:  # a hand at each side, one up and one down
        for x0, up in ((3, pose == "a"), (33, pose == "b")):
            y = 36 - (1 if up else 0)
            g.oval(x0, y, x0 + 3, y + 2, "s", edge="K")
            g.box(x0 + 1, y + 2, x0 + 2, y + 2, "d")
    return g


def parts() -> dict:
    """Every layer, as the page reads them."""
    return {
        "size": SIZE,
        "fixed": FIXED,
        "hairs": {name: list(inks) for name, inks in HAIRS.items()},
        "coats": {name: list(inks) for name, inks in COATS.items()},
        "styles": list(STYLES),
        "poses": {name: list(pose) for name, pose in POSES.items()},
        "back": {style: back(style).rows() for style in STYLES},
        "body": body().rows(),
        "head": {style: head(style).rows() for style in STYLES},
        "eyes": {kind: eyes(kind).rows() for kind in EYES},
        "mouth": {kind: mouth(kind).rows() for kind in MOUTHS},
        "prop": {kind: {pose: prop(kind, pose).rows() for pose in poses} for kind, poses in PROPS.items()},
    }


def compose(drawn: dict, style: str, at: str, pose: str) -> list[str]:
    """One character in one pose, put together the way the page does it."""
    look, lips, drop, hands = drawn["poses"][pose]
    g = Grid()
    layers = [(drawn["back"][style], drop), (drawn["body"], 0), (drawn["head"][style], drop), (drawn["eyes"][look], drop),
              (drawn["mouth"][lips], drop), (drawn["prop"][at].get(hands) or drawn["prop"][at]["rest"], 0)]
    for rows, down in layers:
        layer = Grid()
        layer.cells = [list(row) for row in rows]
        g.paste(layer, down)
    return g.rows()


def inks(hair: str, coat: str) -> dict[str, str]:
    dark, mid, light, eye = HAIRS[hair]
    return {**FIXED, "h": dark, "H": mid, "g": light, "b": eye, **dict(zip("jJl", COATS[coat]))}


def as_script(drawn: dict) -> str:
    """The layers as a script the page loads: a row of the drawing on each line, so it
    reads as a picture and a change shows as the rows that changed."""

    def text(value, depth: int = 1) -> str:
        pad = "  " * depth
        if isinstance(value, dict):
            return "{\n" + ",\n".join(f"{pad}{json.dumps(key)}: {text(item, depth + 1)}" for key, item in value.items()) + f"\n{pad[2:]}}}"
        if isinstance(value, list) and value and all(isinstance(item, str) and len(item) == SIZE for item in value):
            return "[\n" + ",\n".join(f"{pad}{json.dumps(item)}" for item in value) + f"\n{pad[2:]}]"
        return json.dumps(value)

    return ("// The cast's drawings, written by concierge/ui/workspace/cast.py: change them there and\n"
            "// run it again. Rows of one-letter inks; a full stop is see-through.\n"
            f"window.castParts = {text(drawn)};\n")


def sheet(path: Path, scale: int = 4) -> Path:
    """Every pose of a few characters on the window's own dark, for looking at."""
    from PIL import Image

    drawn = parts()
    shown = [("pony", "brown", "noir", "laptop"), ("bob", "teal", "mint", "box"), ("twin", "blonde", "sage", "board"),
             ("long", "pink", "pink", "page"), ("buns", "silver", "lilac", "screen"), ("bob", "black", "sky", "books"),
             ("bob", "blonde", "lilac", "board"), ("long", "black", "sky", "books"), ("buns", "teal", "mint", "globe")]
    gap = 12
    sheet_ = Image.new("RGB", (gap + len(POSES) * (SIZE * scale + gap), gap + len(shown) * (SIZE * scale + gap)), (18, 16, 20))
    for row, (style, hair, coat, at) in enumerate(shown):
        colours = {ink: tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) for ink, value in inks(hair, coat).items()}
        for column, pose in enumerate(POSES):
            small = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
            dots = small.load()
            for y, line in enumerate(compose(drawn, style, at, pose)):
                for x, ink in enumerate(line):
                    if ink != ".":
                        dots[x, y] = colours[ink] + (255,)
            big = small.resize((SIZE * scale, SIZE * scale), Image.NEAREST)
            sheet_.paste(big, (gap + column * (SIZE * scale + gap), gap + row * (SIZE * scale + gap)), big)
    sheet_.save(path)
    return path


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    PARTS_FILE.write_text(as_script(parts()), encoding="utf-8", newline="\n")
    print(f"Wrote {PARTS_FILE.name}.")
    if argv:
        print(f"Drew {sheet(Path(argv[0]))}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
