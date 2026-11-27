#!/usr/bin/env python3
"""Draw the 26 November 2026 front page (entry.png) from headlines.json.

The page is a single square, 1024 by 1024, laid out like a broadsheet
that has been folded down to a poster:

    masthead        edition name on a black band, date line beneath
    lead            kicker, headline and deck for the day's top story
    second          the runner-up story, ruled off from the lead
    sections        the day's six desks, each with its stories
    briefs          eight one-paragraph city briefs in two columns
    numbers         a strip of the day's figures
    footer          the wire credit line

headlines.json carries every word; this script only decides where
the words sit. It is the offline half of the entry — main.ts delivers
the PNG produced here, byte for byte, to the grading harness.

    python3 render.py     # regenerates entry.png beside this file
"""

from __future__ import annotations

import json
import os

from PIL import Image, ImageDraw, ImageFont

W = 1024
EDGE = 34
PAPER = (248, 246, 240)
INK = (16, 16, 16)
GREY = (88, 88, 88)
RULE = (150, 30, 30)

BASE = os.path.dirname(os.path.abspath(__file__))


def load_font(size: int, bold: bool = False):
    serif = "DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf"
    sans = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for name in (serif, sans):
        path = os.path.join("/usr/share/fonts/truetype/dejavu", name)
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def wrap_to(draw, text, fnt, width):
    out, line = [], ""
    for word in str(text).split():
        trial = word if not line else line + " " + word
        if draw.textlength(trial, font=fnt) <= width:
            line = trial
        else:
            if line:
                out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def para(draw, xy, text, fnt, fill, width, leading, max_lines=None):
    x, y = xy
    lines = wrap_to(draw, text, fnt, width)
    if max_lines:
        lines = lines[:max_lines]
    for ln in lines:
        draw.text((x, y), ln, font=fnt, fill=fill)
        y += leading
    return y


def masthead(draw, data):
    draw.rectangle([0, 0, W, 92], fill=INK)
    draw.text((EDGE, 16), str(data.get("edition", "")).upper(),
              font=load_font(29, bold=True), fill=PAPER)
    draw.text((EDGE, 56), str(data.get("date_line", "")),
              font=load_font(16), fill=(198, 198, 190))
    draw.rectangle([0, 92, W, 98], fill=RULE)
    return 116


def story(draw, y, item, headline_size, deck_size):
    if not item:
        return y
    kicker = item.get("kicker")
    if kicker:
        draw.text((EDGE, y), str(kicker), font=load_font(13, bold=True), fill=RULE)
        y += 19
    y = para(draw, (EDGE, y), item.get("headline", ""),
             load_font(headline_size, bold=True), INK, W - 2 * EDGE, headline_size + 8, 3)
    y += 2
    y = para(draw, (EDGE, y), item.get("deck", ""),
             load_font(deck_size), (44, 44, 44), W - 2 * EDGE, deck_size + 6, 5)
    source = item.get("source")
    if source:
        draw.text((EDGE, y + 2), str(source), font=load_font(11), fill=GREY)
        y += 16
    return y + 8


def two_columns(draw, y, pairs, per_column_width):
    """City-headed short items in two columns; returns the new y."""
    half = (len(pairs) + 1) // 2
    columns = [pairs[:half], pairs[half:]]
    col_x = [EDGE, EDGE + per_column_width + 22]
    tallest = y
    for idx, column in enumerate(columns):
        cy = y
        for pair in column:
            if not isinstance(pair, (list, tuple)) or len(pair) < 2:
                continue
            city, text = pair[0], pair[1]
            draw.text((col_x[idx], cy), str(city).upper(),
                      font=load_font(12, bold=True), fill=RULE)
            cy += 16
            cy = para(draw, (col_x[idx], cy), text, load_font(12), INK,
                      per_column_width, 15, 4)
            cy += 8
        tallest = max(tallest, cy)
    return tallest


def numbers_strip(draw, y, numbers):
    draw.line([EDGE, y, W - EDGE, y], fill=INK, width=2)
    y += 10
    x = EDGE
    fnt = load_font(13, bold=True)
    for entry in numbers:
        text = entry if isinstance(entry, str) else " · ".join(str(p) for p in entry)
        draw.text((x, y), text, font=fnt, fill=INK)
        x += int(draw.textlength(text, font=fnt)) + 18
        if x > W - EDGE - 60:
            break
    return y + 24


def main():
    with open(os.path.join(BASE, "headlines.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    page = Image.new("RGB", (W, W), PAPER)
    draw = ImageDraw.Draw(page)

    y = masthead(draw, data)
    y = story(draw, y, data.get("lead"), 32, 15)
    draw.line([EDGE, y, W - EDGE, y], fill=INK, width=1)
    y = story(draw, y + 10, data.get("second"), 22, 13)

    briefs = list(data.get("briefs", [])) + list(data.get("datelines", []))
    if briefs:
        y = two_columns(draw, y + 4, briefs, (W - 2 * EDGE - 22) // 2)
    if data.get("numbers"):
        y = numbers_strip(draw, y + 2, data["numbers"])

    note = str(data.get("compiled", ""))
    draw.line([EDGE, W - 42, W - EDGE, W - 42], fill=INK, width=1)
    if note:
        draw.text((EDGE, W - 32), note, font=load_font(11), fill=GREY)

    out = os.path.join(BASE, "entry.png")
    page.save(out, format="PNG", optimize=True)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
