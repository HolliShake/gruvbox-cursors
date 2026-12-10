#!/usr/bin/env python3
"""
Gruvbox Cursors - generator
Draws every cursor as vector-ish shapes on a 32x32 design grid, renders them at
several sizes and writes real Xcursor files (no xcursorgen needed).

Usage: python3 generate.py [output_dir]
Requires: Pillow, numpy
"""
import math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------- palette
C = dict(
    bg0_h="#1d2021", bg0="#282828", bg1="#3c3836", bg2="#504945", bg3="#665c54",
    fg="#ebdbb2", fg0="#fbf1c7", fg4="#a89984", gray="#928374",
    red="#fb4934", green="#b8bb26", yellow="#fabd2f", blue="#83a598",
    purple="#d3869b", aqua="#8ec07c", orange="#fe8019",
)

VARIANTS = {
    "Gruvbox-Cream":    dict(body=C["fg"],  edge=C["bg0_h"], glyph=C["bg0"], track=C["fg4"],
                             comment="Gruvbox cursors - cream body, dark outline"),
    "Gruvbox-Charcoal": dict(body=C["bg0"], edge=C["fg"],    glyph=C["bg0"], track=C["bg3"], edge2=C["bg0_h"],
                             comment="Gruvbox cursors - charcoal body, cream outline"),
}

SIZES = [24, 32, 48, 64, 96]
SS = 6  # supersampling factor


# ---------------------------------------------------------------- drawing
class Canvas:
    def __init__(self, size, edge2=None):
        self.edge2 = edge2
        self.size = size
        self.k = size * SS / 32.0
        self.img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def _p(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def _circle(self, x, y, r, fill):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def prim(self, pr, fill, grow):
        k = self.k
        kind = pr[0]
        if kind == "poly":
            pts = self._p(pr[1])
            self.d.polygon(pts, fill=fill)
            if grow > 0:
                w = 2 * grow * k
                self.d.line(pts + [pts[0]], fill=fill, width=max(1, int(round(w))))
                for x, y in pts:
                    self._circle(x, y, grow * k, fill)
        elif kind == "line":
            pts = self._p(pr[1])
            w = (pr[2] + 2 * grow) * k
            for a, b in zip(pts, pts[1:]):
                self.d.line([a, b], fill=fill, width=max(1, int(round(w))))
            for x, y in pts:
                self._circle(x, y, w / 2, fill)
        elif kind == "ell":
            _, cx, cy, rx, ry = pr
            rx += grow
            ry += grow
            self.d.ellipse([(cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k], fill=fill)

    def group(self, items, edge=None, grow=1.0):
        """items: [(prim, color)]. Outlines of all items first, then fills."""
        if edge:
            if self.edge2:
                for pr, _ in items:
                    self.prim(pr, self.edge2, grow + 0.85)
            for pr, _ in items:
                self.prim(pr, edge, grow)
        for pr, col in items:
            self.prim(pr, col, 0)

    def result(self):
        im = self.img.convert("RGBa").resize((self.size, self.size), Image.BOX)
        return im


def rect(x0, y0, x1, y1):
    return ("poly", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def rot_pt(p, deg, c=(16, 16)):
    a = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


def rot_prim(pr, deg):
    if pr[0] == "poly":
        return ("poly", [rot_pt(p, deg) for p in pr[1]])
    if pr[0] == "line":
        return ("line", [rot_pt(p, deg) for p in pr[1]], pr[2])
    if pr[0] == "ell":
        x, y = rot_pt((pr[1], pr[2]), deg)
        return ("ell", x, y, pr[3], pr[4])
    return pr


def rot_items(items, deg):
    return [(rot_prim(p, deg), c) for p, c in items]


def arc_pts(cx, cy, r, a0, a1, step=8):
    n = max(2, int(abs(a1 - a0) / step) + 1)
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


# ---------------------------------------------------------------- shapes
ARROW = [(4, 3), (4, 24), (9.5, 19.5), (13, 27.5), (16.5, 26), (13, 18.5), (20, 18.5)]


def arrow_pts(scale=1.0, dx=0.0, dy=0.0):
    return [((x - 4) * scale + 4 + dx, (y - 3) * scale + 3 + dy) for x, y in ARROW]


def draw_arrow(cv, P, scale=1.0, dx=0.0, dy=0.0):
    cv.group([(("poly", arrow_pts(scale, dx, dy)), P["body"])], P["edge"])


def badge(cv, P, cx, cy, r, color):
    cv.group([(("ell", cx, cy, r, r), color)], P["edge"], grow=0.9)


# ---- cursor functions: fn(cv, P, t) -> hotspot in grid units. t = frame index
def c_arrow(cv, P, t=0):
    draw_arrow(cv, P)
    return (4, 3)


def c_right_ptr(cv, P, t=0):
    pts = [(32 - x, y) for x, y in ARROW]
    cv.group([(("poly", pts), P["body"])], P["edge"])
    return (28, 3)


def c_center_ptr(cv, P, t=0):
    pts = [(16, 3), (7, 14), (13, 14), (13, 28), (19, 28), (19, 14), (25, 14)]
    cv.group([(("poly", pts), P["body"])], P["edge"])
    return (16, 3)


def c_text(cv, P, t=0):
    items = [(rect(15, 6, 17, 26), P["body"]), (rect(11, 5, 21, 7.2), P["body"]),
             (rect(11, 24.8, 21, 27), P["body"])]
    cv.group(items, P["edge"], grow=0.9)
    return (16, 16)


def c_vtext(cv, P, t=0):
    items = rot_items([(rect(15, 6, 17, 26), P["body"]), (rect(11, 5, 21, 7.2), P["body"]),
                       (rect(11, 24.8, 21, 27), P["body"])], 90)
    cv.group(items, P["edge"], grow=0.9)
    return (16, 16)


def c_crosshair(cv, P, t=0):
    items = [(("line", [(16, 3.5), (16, 12)], 2.2), P["body"]),
             (("line", [(16, 20), (16, 28.5)], 2.2), P["body"]),
             (("line", [(3.5, 16), (12, 16)], 2.2), P["body"]),
             (("line", [(20, 16), (28.5, 16)], 2.2), P["body"])]
    cv.group(items, P["edge"], grow=0.9)
    cv.group([(("ell", 16, 16, 1.6, 1.6), C["orange"])], P["edge"], grow=0.8)
    return (16, 16)


def c_cell(cv, P, t=0):
    items = [(rect(13, 6, 19, 26), P["body"]), (rect(6, 13, 26, 19), P["body"])]
    cv.group(items, P["edge"])
    return (16, 16)


def c_pointer(cv, P, t=0):
    b = P["body"]
    items = [
        (("line", [(12.25, 5), (12.25, 18)], 4.5), b),
        (("line", [(16.75, 12), (16.75, 18)], 4.2), b),
        (("line", [(21, 13.5), (21, 18)], 4.0), b),
        (("line", [(25, 15.5), (25, 18)], 3.6), b),
        (("line", [(11, 23), (7, 17)], 4.0), b),
        (("poly", [(10, 16), (27, 16), (27, 22), (23.5, 27), (14, 27), (10, 23.5)]), b),
    ]
    cv.group(items, P["edge"], grow=0.9)
    cv.group([(("poly", [(14, 27), (23.5, 27), (23, 30.5), (14.5, 30.5)]), C["orange"])], P["edge"], grow=0.9)
    for x, y0, y1 in ((14.6, 12.5, 19), (18.9, 14, 20), (23, 15.5, 20.5)):
        cv.group([(("line", [(x, y0), (x, y1)], 0.6), P["edge"])])
    return (12.25, 3)


def c_grab(cv, P, t=0):
    b = P["body"]
    items = [
        (("line", [(11, 9), (11, 18)], 3.8), b),
        (("line", [(15, 6), (15, 18)], 3.8), b),
        (("line", [(19, 6.5), (19, 18)], 3.8), b),
        (("line", [(23, 9.5), (23, 18)], 3.6), b),
        (("line", [(9, 21), (5.5, 15)], 3.8), b),
        (("poly", [(9, 16), (25, 16), (25, 23), (21, 28), (13, 28), (9, 23)]), b),
    ]
    cv.group(items, P["edge"], grow=0.9)
    for x, y0, y1 in ((13, 9, 18), (17, 8, 18), (21, 9, 18)):
        cv.group([(("line", [(x, y0), (x, y1)], 0.6), P["edge"])])
    return (16, 16)


def c_grabbing(cv, P, t=0):
    b = P["body"]
    items = [
        (("line", [(10.5, 13), (10.5, 18)], 4), b),
        (("line", [(14.8, 11.5), (14.8, 18)], 4), b),
        (("line", [(19.2, 11.5), (19.2, 18)], 4), b),
        (("line", [(23.5, 13), (23.5, 18)], 3.6), b),
        (("line", [(9, 21), (12, 17)], 4), b),
        (("poly", [(8.5, 15), (25.5, 15), (25.5, 23), (21, 28), (13, 28), (8.5, 23)]), b),
    ]
    cv.group(items, P["edge"], grow=0.9)
    for x, y0, y1 in ((12.7, 11, 16), (17, 11, 16), (21.3, 11.5, 16)):
        cv.group([(("line", [(x, y0), (x, y1)], 0.6), P["edge"])])
    return (16, 16)


def _q_glyph(cv, P, cx, cy, s=1.0):
    g = P["glyph"]
    pts = arc_pts(cx, cy - 2.2 * s, 2.7 * s, 180, 450)
    pts += [(cx, cy + 1.4 * s)]
    cv.group([(("line", pts, 1.7 * s), g), (("ell", cx, cy + 4.2 * s, 1.0 * s, 1.0 * s), g)])


def c_help(cv, P, t=0):
    draw_arrow(cv, P, 0.85)
    badge(cv, P, 22.5, 22.5, 7.2, C["blue"])
    _q_glyph(cv, P, 22.5, 21.2, 0.95)
    return (4, 3)


def _spinner(cv, P, cx, cy, r, w, t, n=12):
    ring = arc_pts(cx, cy, r, 0, 360, step=10)
    start = 360.0 * t / n
    sweep = arc_pts(cx, cy, r, start, start + 110, step=8)
    cv.group([(("line", ring, w), P["track"]), (("line", sweep, w), C["yellow"])], P["edge"], grow=0.9)


def c_wait(cv, P, t=0):
    _spinner(cv, P, 16, 16, 9.5, 4.0, t)
    return (16, 16)


def c_progress(cv, P, t=0):
    draw_arrow(cv, P, 0.85)
    _spinner(cv, P, 23, 23, 5.2, 2.6, t)
    return (4, 3)


def c_not_allowed(cv, P, t=0):
    ring = arc_pts(16, 16, 10, 0, 360, step=10)
    items = [(("line", ring, 3.6), C["red"]), (("line", [(9, 9), (23, 23)], 3.6), C["red"])]
    cv.group(items, P["edge"], grow=1.0)
    return (16, 16)


def c_no_drop(cv, P, t=0):
    draw_arrow(cv, P, 0.85)
    badge(cv, P, 22.5, 22.5, 7.2, C["red"])
    g = P["glyph"]
    cv.group([(("line", [(19.3, 19.3), (25.7, 25.7)], 2.0), g), (("line", [(25.7, 19.3), (19.3, 25.7)], 2.0), g)])
    return (4, 3)


def c_copy(cv, P, t=0):
    draw_arrow(cv, P, 0.85)
    badge(cv, P, 22.5, 22.5, 7.2, C["green"])
    g = P["glyph"]
    cv.group([(("line", [(22.5, 18.7), (22.5, 26.3)], 2.0), g), (("line", [(18.7, 22.5), (26.3, 22.5)], 2.0), g)])
    return (4, 3)


def c_alias(cv, P, t=0):
    draw_arrow(cv, P, 0.85)
    badge(cv, P, 22.5, 22.5, 7.2, C["purple"])
    g = P["glyph"]
    cv.group([(("line", [(19.5, 25.5), (25, 20)], 2.0), g),
              (("poly", [(26.6, 18.4), (21.6, 19.4), (25.6, 23.4)]), g)])
    return (4, 3)


def c_context(cv, P, t=0):
    draw_arrow(cv, P, 0.85)
    cv.group([(rect(15.5, 15.5, 29.5, 29.5), C["yellow"])], P["edge"], grow=0.9)
    g = P["glyph"]
    for y in (19, 22.5, 26):
        cv.group([(("line", [(18.5, y), (26.5, y)], 1.4), g)])
    return (4, 3)


def c_dnd_move(cv, P, t=0):
    draw_arrow(cv, P, 0.85)
    badge(cv, P, 22.5, 22.5, 7.2, C["orange"])
    g = P["glyph"]
    cv.group([(("line", [(19, 22.5), (26, 22.5)], 1.8), g), (("line", [(22.5, 19), (22.5, 26)], 1.8), g),
              (("poly", [(22.5, 17.8), (24.3, 20), (20.7, 20)]), g),
              (("poly", [(22.5, 27.2), (24.3, 25), (20.7, 25)]), g),
              (("poly", [(17.8, 22.5), (20, 20.7), (20, 24.3)]), g),
              (("poly", [(27.2, 22.5), (25, 20.7), (25, 24.3)]), g)])
    return (4, 3)


def c_dnd_ask(cv, P, t=0):
    draw_arrow(cv, P, 0.85)
    badge(cv, P, 22.5, 22.5, 7.2, C["aqua"])
    _q_glyph(cv, P, 22.5, 21.2, 0.95)
    return (4, 3)


def c_move(cv, P, t=0):
    o = C["orange"]
    items = [(("line", [(16, 7), (16, 25)], 2.6), o), (("line", [(7, 16), (25, 16)], 2.6), o),
             (("poly", [(16, 2), (21.5, 8.5), (10.5, 8.5)]), o),
             (("poly", [(16, 30), (21.5, 23.5), (10.5, 23.5)]), o),
             (("poly", [(2, 16), (8.5, 10.5), (8.5, 21.5)]), o),
             (("poly", [(30, 16), (23.5, 10.5), (23.5, 21.5)]), o)]
    cv.group(items, P["edge"], grow=0.9)
    return (16, 16)


_DBL = [(("line", [(7, 16), (25, 16)], 3.0), C["aqua"]),
        (("poly", [(2, 16), (9.5, 9.5), (9.5, 22.5)]), C["aqua"]),
        (("poly", [(30, 16), (22.5, 9.5), (22.5, 22.5)]), C["aqua"])]


def _dbl(deg):
    def f(cv, P, t=0):
        cv.group(rot_items(_DBL, deg), P["edge"], grow=0.9)
        return (16, 16)
    return f


def _split(deg):
    def f(cv, P, t=0):
        items = [(rect(14.4, 4, 17.6, 28), P["body"]),
                 (("line", [(10, 16), (14.4, 16)], 3.0), C["aqua"]),
                 (("line", [(17.6, 16), (22, 16)], 3.0), C["aqua"]),
                 (("poly", [(2.5, 16), (11, 9.5), (11, 22.5)]), C["aqua"]),
                 (("poly", [(29.5, 16), (21, 9.5), (21, 22.5)]), C["aqua"])]
        cv.group(rot_items(items, deg), P["edge"], grow=0.9)
        return (16, 16)
    return f


def _edge(deg):
    def f(cv, P, t=0):
        items = [(("line", [(16, 14), (16, 28)], 3.0), C["aqua"]),
                 (("poly", [(16, 8), (22.5, 15.5), (9.5, 15.5)]), C["aqua"]),
                 (rect(9, 3.5, 23, 6.5), P["body"])]
        cv.group(rot_items(items, deg), P["edge"], grow=0.9)
        return (16, 16)
    return f


def _lens(cv, P, sign):
    cv.group([(("line", [(19.5, 19.5), (27.5, 27.5)], 4.2), C["orange"]),
              (("ell", 14, 14, 9.5, 9.5), C["blue"])], P["edge"], grow=0.9)
    cv.group([(("ell", 14, 14, 6.0, 6.0), P["edge"])])
    items = [(("line", [(10.8, 14), (17.2, 14)], 1.9), C["fg"])]
    if sign > 0:
        items.append((("line", [(14, 10.8), (14, 17.2)], 1.9), C["fg"]))
    cv.group(items)
    return (14, 14)


def c_zoom_in(cv, P, t=0):
    return _lens(cv, P, +1)


def c_zoom_out(cv, P, t=0):
    return _lens(cv, P, -1)


def c_pencil(cv, P, t=0):
    items = [
        (("line", [(22, 10), (25.5, 6.5)], 6.2), C["purple"]),
        (("line", [(11.5, 20.5), (21.5, 10.5)], 6.2), C["yellow"]),
        (("poly", [(4, 28), (8.2, 19.2), (12.8, 23.8)]), C["fg"]),
    ]
    cv.group(items, P["edge"], grow=0.9)
    cv.group([(("poly", [(4, 28), (5.8, 24.2), (7.8, 26.2)]), C["bg0"])])
    return (4, 28)


def c_color_picker(cv, P, t=0):
    items = [
        (("line", [(10.5, 21.5), (19, 13)], 5.0), C["aqua"]),
        (("line", [(19.5, 12.5), (24, 8)], 6.4), C["purple"]),
        (("poly", [(3.5, 28.5), (8.2, 20.4), (11.6, 23.8)]), C["fg"]),
    ]
    cv.group(items, P["edge"], grow=0.9)
    return (4, 28)


def c_x_cursor(cv, P, t=0):
    r = C["red"]
    cv.group([(("line", [(6, 6), (26, 26)], 3.8), r), (("line", [(26, 6), (6, 26)], 3.8), r)], P["edge"])
    return (16, 16)


def c_left_ptr_inv(cv, P, t=0):
    return c_arrow(cv, P, t)


# ---------------------------------------------------------------- registry
# name -> (function, frames, delay_ms)
CURSORS = {
    "left_ptr": (c_arrow, 1, 0),
    "right_ptr": (c_right_ptr, 1, 0),
    "center_ptr": (c_center_ptr, 1, 0),
    "text": (c_text, 1, 0),
    "vertical-text": (c_vtext, 1, 0),
    "crosshair": (c_crosshair, 1, 0),
    "cell": (c_cell, 1, 0),
    "pointer": (c_pointer, 1, 0),
    "grab": (c_grab, 1, 0),
    "grabbing": (c_grabbing, 1, 0),
    "help": (c_help, 1, 0),
    "wait": (c_wait, 12, 80),
    "progress": (c_progress, 12, 80),
    "not-allowed": (c_not_allowed, 1, 0),
    "no-drop": (c_no_drop, 1, 0),
    "copy": (c_copy, 1, 0),
    "alias": (c_alias, 1, 0),
    "context-menu": (c_context, 1, 0),
    "dnd-move": (c_dnd_move, 1, 0),
    "dnd-ask": (c_dnd_ask, 1, 0),
    "move": (c_move, 1, 0),
    "ew-resize": (_dbl(0), 1, 0),
    "ns-resize": (_dbl(90), 1, 0),
    "nesw-resize": (_dbl(-45), 1, 0),
    "nwse-resize": (_dbl(45), 1, 0),
    "col-resize": (_split(0), 1, 0),
    "row-resize": (_split(90), 1, 0),
    "n-resize": (_edge(0), 1, 0),
    "ne-resize": (_edge(45), 1, 0),
    "e-resize": (_edge(90), 1, 0),
    "se-resize": (_edge(135), 1, 0),
    "s-resize": (_edge(180), 1, 0),
    "sw-resize": (_edge(225), 1, 0),
    "w-resize": (_edge(270), 1, 0),
    "nw-resize": (_edge(315), 1, 0),
    "zoom-in": (c_zoom_in, 1, 0),
    "zoom-out": (c_zoom_out, 1, 0),
    "pencil": (c_pencil, 1, 0),
    "color-picker": (c_color_picker, 1, 0),
    "X_cursor": (c_x_cursor, 1, 0),
}

# alias -> real cursor (symlinks)
ALIASES = {
    # core X11 / legacy names
    "default": "left_ptr", "arrow": "left_ptr", "top_left_arrow": "left_ptr", "left_arrow": "left_ptr",
    "draft_large": "right_ptr", "draft_small": "right_ptr",
    "xterm": "text", "ibeam": "text",
    "cross": "crosshair", "tcross": "crosshair", "cross_reverse": "crosshair", "diamond_cross": "crosshair",
    "target": "crosshair", "plus": "cell",
    "hand1": "pointer", "hand2": "pointer", "pointing_hand": "pointer", "link": "alias",
    "openhand": "grab", "closedhand": "grabbing", "dnd-none": "grabbing", "hand": "pointer",
    "question_arrow": "help", "whats_this": "help", "left_ptr_help": "help",
    "watch": "wait", "left_ptr_watch": "progress", "half-busy": "progress",
    "circle": "not-allowed", "crossed_circle": "not-allowed", "forbidden": "not-allowed",
    "dnd-no-drop": "no-drop", "dnd-copy": "copy", "dnd-link": "alias", "dnd-ask-cursor": "dnd-ask",
    "fleur": "move", "all-scroll": "move", "size_all": "move",
    "sb_h_double_arrow": "ew-resize", "h_double_arrow": "ew-resize", "size_hor": "ew-resize",
    "double_arrow": "ew-resize",
    "sb_v_double_arrow": "ns-resize", "v_double_arrow": "ns-resize", "size_ver": "ns-resize",
    "fd_double_arrow": "nwse-resize", "size_fdiag": "nwse-resize",
    "bd_double_arrow": "nesw-resize", "size_bdiag": "nesw-resize",
    "split_h": "col-resize", "split_v": "row-resize",
    "sb_left_arrow": "w-resize", "sb_right_arrow": "e-resize",
    "sb_up_arrow": "n-resize", "sb_down_arrow": "s-resize",
    "top_side": "n-resize", "top_right_corner": "ne-resize", "right_side": "e-resize",
    "bottom_right_corner": "se-resize", "bottom_side": "s-resize", "bottom_left_corner": "sw-resize",
    "left_side": "w-resize", "top_left_corner": "nw-resize",
    "zoom_in": "zoom-in", "zoom_out": "zoom-out",
    "color_picker": "color-picker", "draft": "pencil", "dnd-move-cursor": "dnd-move",
    "context_menu": "context-menu", "vertical_text": "vertical-text", "not_allowed": "not-allowed",
    "no_drop": "no-drop", "all_scroll": "move", "col_resize": "col-resize", "row_resize": "row-resize",
    "ew_resize": "ew-resize", "ns_resize": "ns-resize", "nesw_resize": "nesw-resize",
    "nwse_resize": "nwse-resize",
    # hashed names used by old Firefox / Chromium / GTK / Qt builds
    "08e8e1c95fe2fc01f976f1e063a24ccd": "progress",
    "3ecb610c1bf2410f44200f48c40d3599": "progress",
    "9d800788f1b08800ae810202380a0822": "pointer",
    "e29285e634086352946a0e7090d73106": "pointer",
    "4498f0e0c1937ffe01fd06f973665830": "move",
    "9081237383d90e509aa00f00170e968f": "dnd-move",
    "6407b0e94181790501fd1e167b474872": "copy",
    "1081e37283d90000800003c07f3ef6bf": "copy",
    "640fb0e74195791501fd1ed57b41487f": "alias",
    "03b6e0fcb3499374a867c041f52298f0": "not-allowed",
    "d9ce0ab605698f320427677b458ad60b": "help",
    "5c6cd98b3f3ebcb1f9c7f1c204630408": "help",
    "00008160000006810000408080010102": "ns-resize",
    "2870a09082c103050810ffdffffe0204": "ns-resize",
    "028006030e0e7ebffc7f7070c0600140": "ew-resize",
    "14fef782d02440884392942c11205230": "ew-resize",
    "5aca4d189052212118709018842178c0": "grabbing",
    "208530c400c041818281048008011002": "grabbing",
}


# ---------------------------------------------------------------- xcursor
def write_xcursor(path, images):
    """images: list of (nominal, w, h, xhot, yhot, delay, argb_bytes)"""
    n = len(images)
    head = struct.pack("<4sIII", b"Xcur", 16, 0x10000, n)
    pos = 16 + n * 12
    toc, body = b"", b""
    for nominal, w, h, xh, yh, delay, data in images:
        toc += struct.pack("<III", 0xFFFD0002, nominal, pos + len(body))
        body += struct.pack("<IIIIIIIII", 36, 0xFFFD0002, nominal, 1, w, h, xh, yh, delay) + data
    with open(path, "wb") as f:
        f.write(head + toc + body)


def to_argb(im):
    a = np.asarray(im, dtype=np.uint8)  # premultiplied RGBA
    return a[..., [2, 1, 0, 3]].tobytes()


def render(fn, P, size, t):
    cv = Canvas(size, P.get("edge2"))
    hot = fn(cv, P, t)
    return cv.result(), hot


def build_variant(name, P, outdir):
    cdir = os.path.join(outdir, name, "cursors")
    os.makedirs(cdir, exist_ok=True)
    for cname, (fn, frames, delay) in CURSORS.items():
        images = []
        for size in SIZES:
            for t in range(frames):
                im, (hx, hy) = render(fn, P, size, t)
                xh = min(size - 1, max(0, int(round(hx * size / 32.0))))
                yh = min(size - 1, max(0, int(round(hy * size / 32.0))))
                images.append((size, size, size, xh, yh, delay, to_argb(im)))
        write_xcursor(os.path.join(cdir, cname), images)
    for alias, target in ALIASES.items():
        assert target in CURSORS, (alias, target)
        p = os.path.join(cdir, alias)
        if os.path.lexists(p):
            os.remove(p)
        os.symlink(target, p)
    with open(os.path.join(outdir, name, "index.theme"), "w") as f:
        f.write(f"[Icon Theme]\nName={name}\nComment={P['comment']}\n")
    with open(os.path.join(outdir, name, "cursor.theme"), "w") as f:
        f.write(f"[Icon Theme]\nName={name}\nInherits={name}\n")


def preview(outdir):
    """Contact sheet of all cursors for both variants on dark and light backgrounds."""
    from PIL import ImageFont
    names = list(CURSORS)
    cell, cols = 84, 10
    rows = math.ceil(len(names) / cols)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 10)
    except Exception:
        font = ImageFont.load_default()
    panels = []
    for vname, P in VARIANTS.items():
        for bgname, bg in (("dark", C["bg0"]), ("light", C["fg0"])):
            sheet = Image.new("RGBA", (cols * cell, rows * cell), bg)
            d = ImageDraw.Draw(sheet)
            for i, n in enumerate(names):
                fn, frames, _ = CURSORS[n]
                im, _ = render(fn, P, 48, 2 if frames > 1 else 0)
                im = im.convert("RGBA")
                x, y = (i % cols) * cell, (i // cols) * cell
                sheet.alpha_composite(im, (x + (cell - 48) // 2, y + 6))
                col = C["fg4"] if bgname == "dark" else C["bg3"]
                w = d.textlength(n, font=font)
                d.text((x + (cell - w) / 2, y + 60), n, fill=col, font=font)
            panels.append((vname, bgname, sheet))
    pw, ph = panels[0][2].size
    out = Image.new("RGBA", (pw * 2, (ph + 24) * 2), C["bg0_h"])
    d = ImageDraw.Draw(out)
    for i, (v, b, s) in enumerate(panels):
        x, y = (i % 2) * pw, (i // 2) * (ph + 24)
        d.text((x + 8, y + 6), f"{v} on {b}", fill=C["yellow"], font=font)
        out.paste(s, (x, y + 24))
    out.convert("RGB").save(os.path.join(outdir, "preview.png"))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "dist"
    os.makedirs(out, exist_ok=True)
    for vname, P in VARIANTS.items():
        build_variant(vname, P, out)
        print("built", vname)
    preview(out)
    print("preview written")
