#!/usr/bin/env python3
"""render.py — draw the 26 November 2026 "One Image" front page.

This is the offline compositor for the make.fun entry
news-image-20261126: it reads headlines.json and sets the whole day
as a single 1600x1600 newspaper front page, entry.png.

The day it has to fit on one page (wire reports filed 25-26 Nov):

  lead    Washington proposes new tariffs on 14 trading partners
          (Section 301 fallout; India at 25%, Beijing calm).
  second  A fuel tanker burns on Cairo's ring road, at least 31 dead.
  plus    six sections of three stories each (World, US & Politics,
          Business & Tech, Science & Health, Sport, Culture & Odds),
          eight one-line world briefs, a five-city dateline rail and
          a strip of the day's numbers — 28 items in all.

Layout, top to bottom, all set with Pillow and DejaVu faces:

  masthead    edition name centred between rules, date line and the
              "compiled from wire reports" credit underneath.
  rail        WASHINGTON / CAIRO / RIYADH / KYIV / BRUSSELS datelines
              on a tinted band, each city bold with its slug after it.
  lead        red kicker, big serif headline, deck, source line.
  second      the Cairo story, slightly smaller, under a rule.
  numbers     14 partners, 25% on India, 31 dead, 5 jets, EUR 45bn,
              13 miners, 4.3% GDP, 3-0 at Brugge — eight in a strip.
  sections    a 3-by-2 grid; each cell has a black name bar and its
              three stories (bold headline, then body text).
  briefs      "World Briefs": eight city briefs in two columns.
  footer      rule, the compiled-from credit, and a colophon line.

Copy is measured and word-wrapped to its column; where a story is
longer than its box it is cut with an ellipsis, the way a sub-editor
cuts to fit the page. Everything is deterministic: same JSON in,
same PNG out, no network, no randomness, no clock.

Usage:  python3 render.py     (needs Python 3 and Pillow)
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "headlines.json")
OUT_PATH = os.path.join(HERE, "entry.png")

PAGE = 1600                 # the page is square: 1600 x 1600
MARGIN = 48                 # white (well, paper) border all round
CONTENT = PAGE - 2 * MARGIN

PAPER = (247, 244, 236)
INK = (22, 22, 22)
ACCENT = (148, 28, 22)      # the red of the kickers and rules
GREY = (96, 92, 84)
HAIRLINE = (178, 172, 158)
BAND = (238, 233, 220)      # tinted strip behind the dateline rail

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
SERIF = os.path.join(FONT_DIR, "DejaVuSerif.ttf")
SERIF_BOLD = os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")
SANS = os.path.join(FONT_DIR, "DejaVuSans.ttf")
SANS_BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")

_font_cache = {}


def font(path, size):
    """Load (and cache) a TrueType face, with a safe fallback."""
    key = (path, size)
    if key not in _font_cache:
        try:
            _font_cache[key] = ImageFont.truetype(path, size)
        except (OSError, IOError):
            _font_cache[key] = ImageFont.load_default()
    return _font_cache[key]


def text_w(draw, text, fnt):
    return draw.textlength(text, font=fnt)


def wrap(draw, text, fnt, max_width):
    """Greedy word wrap: split text into lines that fit max_width."""
    lines, current = [], ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if text_w(draw, trial, fnt) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def fit(draw, text, fnt, max_width, max_lines):
    """Wrap, then truncate to max_lines with an ellipsis if needed."""
    lines = wrap(draw, text, fnt, max_width)
    if len(lines) <= max_lines:
        return lines
    lines = lines[:max_lines]
    last = lines[-1]
    while last and text_w(draw, last + " …", fnt) > max_width:
        last = last.rsplit(" ", 1)[0]
    lines[-1] = last + " …"
    return lines


def draw_block(draw, x, y, lines, fnt, leading, fill=INK):
    """Draw pre-wrapped lines downwards from (x, y); return new y."""
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def rule(draw, y, weight=2, fill=INK, x0=MARGIN, x1=PAGE - MARGIN):
    draw.line([(x0, y), (x1, y)], fill=fill, width=weight)
    return y + weight


# ---------------------------------------------------------------- page parts

def masthead(draw, data, y):
    """Edition name between rules, with the date/credit row below."""
    y = rule(draw, y, weight=5)
    y += 10
    title_fnt = font(SERIF_BOLD, 48)
    title = data["edition"]
    tw = text_w(draw, title, title_fnt)
    draw.text(((PAGE - tw) / 2, y), title, font=title_fnt, fill=INK)
    y += 62
    small = font(SANS, 17)
    draw.text((MARGIN, y), data["date_line"], font=small, fill=INK)
    credit = data["compiled"]
    draw.text((PAGE - MARGIN - text_w(draw, credit, small), y),
              credit, font=small, fill=GREY)
    y += 25
    y = rule(draw, y, weight=2)
    return y + 10


def dateline_rail(draw, data, y):
    """The five datelines on a tinted band: CITY in bold, slug after."""
    draw.rectangle([MARGIN, y, PAGE - MARGIN, y + 46], fill=BAND)
    city_fnt = font(SANS_BOLD, 18)
    slug_fnt = font(SANS, 18)
    x = MARGIN + 16
    cy = y + 13
    for i, (city, slug) in enumerate(data["datelines"]):
        label = city + " "
        draw.text((x, cy), label, font=city_fnt, fill=ACCENT)
        x += text_w(draw, label, city_fnt)
        draw.text((x, cy), slug, font=slug_fnt, fill=INK)
        x += text_w(draw, slug, slug_fnt)
        if i < len(data["datelines"]) - 1:
            draw.text((x + 8, cy), "·", font=slug_fnt, fill=GREY)
            x += 30
    return y + 46 + 12


def lead_story(draw, story, y):
    """Kicker, headline, deck and source — the day's top story."""
    draw.text((MARGIN, y), story["kicker"], font=font(SANS_BOLD, 20),
              fill=ACCENT)
    y += 27
    head_fnt = font(SERIF_BOLD, 46)
    y = draw_block(draw, MARGIN, y,
                   fit(draw, story["headline"], head_fnt, CONTENT, 2),
                   head_fnt, 53)
    y += 4
    deck_fnt = font(SERIF, 21)
    y = draw_block(draw, MARGIN, y,
                   fit(draw, story["deck"], deck_fnt, CONTENT, 3),
                   deck_fnt, 26, fill=(40, 40, 40))
    y += 4
    draw.text((MARGIN, y), story["source"], font=font(SANS, 16), fill=GREY)
    return y + 16


def second_story(draw, story, y):
    """The runner-up story (Cairo), set a size down from the lead."""
    y = rule(draw, y, weight=1, fill=HAIRLINE)
    y += 10
    draw.text((MARGIN, y), story["kicker"], font=font(SANS_BOLD, 17),
              fill=ACCENT)
    y += 23
    head_fnt = font(SERIF_BOLD, 32)
    y = draw_block(draw, MARGIN, y,
                   fit(draw, story["headline"], head_fnt, CONTENT, 2),
                   head_fnt, 38)
    y += 2
    deck_fnt = font(SERIF, 19)
    y = draw_block(draw, MARGIN, y,
                   fit(draw, story["deck"], deck_fnt, CONTENT, 2),
                   deck_fnt, 24, fill=(40, 40, 40))
    y += 4
    draw.text((MARGIN, y), story["source"], font=font(SANS, 15), fill=GREY)
    return y + 18


def numbers_band(draw, data, y):
    """'The day in numbers': the eight figures in a single strip."""
    y = rule(draw, y, weight=1, fill=HAIRLINE)
    y += 10
    head_fnt = font(SANS_BOLD, 18)
    heading = "THE DAY IN NUMBERS"
    hw = text_w(draw, heading, head_fnt)
    draw.text(((PAGE - hw) / 2, y), heading, font=head_fnt, fill=INK)
    y += 26
    col_w = CONTENT // 8
    value_fnt = font(SERIF_BOLD, 26)
    label_fnt = font(SANS, 14)
    for col, (value, label) in enumerate(data["numbers"]):
        x = MARGIN + col * col_w
        draw.text((x, y), value, font=value_fnt, fill=ACCENT)
        draw_block(draw, x, y + 32,
                   fit(draw, label, label_fnt, col_w - 10, 3),
                   label_fnt, 17, fill=GREY)
    return y + 32 + 3 * 17 + 6


def section_cell(draw, section, x, y, width):
    """One section: black name bar, then its three stories stacked."""
    bar_fnt = font(SANS_BOLD, 19)
    draw.rectangle([x, y, x + width, y + 30], fill=INK)
    draw.text((x + 10, y + 5), section["name"].upper(),
              font=bar_fnt, fill=PAPER)
    y += 40
    head_fnt = font(SERIF_BOLD, 18)
    body_fnt = font(SERIF, 14)
    for story in section["stories"]:
        y = draw_block(draw, x, y,
                       fit(draw, story["h"], head_fnt, width, 2),
                       head_fnt, 21)
        y = draw_block(draw, x, y,
                       fit(draw, story["t"], body_fnt, width, 3),
                       body_fnt, 17, fill=(40, 40, 40))
        y += 7
    return y


def sections_grid(draw, data, y):
    """Six sections in a 3-by-2 grid, row height set by the tallest."""
    y = rule(draw, y, weight=2)
    y += 12
    gutter = 26
    col_w = (CONTENT - 2 * gutter) // 3
    for row in range(2):
        row_bottom = y
        for col in range(3):
            section = data["sections"][row * 3 + col]
            x = MARGIN + col * (col_w + gutter)
            bottom = section_cell(draw, section, x, y, col_w)
            row_bottom = max(row_bottom, bottom)
        y = row_bottom + 6
    return y


def briefs_block(draw, data, y):
    """Eight one-line world briefs under their own bar, two columns."""
    bar_fnt = font(SANS_BOLD, 19)
    draw.rectangle([MARGIN, y, PAGE - MARGIN, y + 30], fill=INK)
    draw.text((MARGIN + 10, y + 5), "WORLD BRIEFS", font=bar_fnt, fill=PAPER)
    y += 40
    gutter = 36
    col_w = (CONTENT - gutter) // 2
    city_fnt = font(SANS_BOLD, 16)
    body_fnt = font(SERIF, 15)
    bottoms = []
    for col in range(2):
        cy = y
        x = MARGIN + col * (col_w + gutter)
        for city, text in data["briefs"][col * 4:(col + 1) * 4]:
            label = city + " — "
            draw.text((x, cy), label, font=city_fnt, fill=ACCENT)
            first_x = x + text_w(draw, label, city_fnt)
            lines = fit(draw, text, body_fnt, col_w, 3)
            # First line starts beside the city name if it fits there.
            if lines and text_w(draw, lines[0], body_fnt) <= col_w - (first_x - x):
                draw.text((first_x, cy), lines[0], font=body_fnt, fill=INK)
                cy += 19
                lines = lines[1:]
            cy = draw_block(draw, x, cy, lines, body_fnt, 19)
            cy += 8
        bottoms.append(cy)
    return max(bottoms) + 4


def footer(draw, data):
    """Fixed at the foot of the page: rule, credit, colophon."""
    y = PAGE - MARGIN - 44
    rule(draw, y, weight=2)
    small = font(SANS, 16)
    credit = data["compiled"] + "."
    cw = text_w(draw, credit, small)
    draw.text(((PAGE - cw) / 2, y + 10), credit, font=small, fill=GREY)
    colo = "28 stories · one image · set from headlines.json by render.py"
    kw = text_w(draw, colo, small)
    draw.text(((PAGE - kw) / 2, y + 30), colo, font=small, fill=GREY)


def main():
    with open(DATA_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    page = Image.new("RGB", (PAGE, PAGE), PAPER)
    draw = ImageDraw.Draw(page)

    y = masthead(draw, data, MARGIN)
    y = dateline_rail(draw, data, y)
    y = lead_story(draw, data["lead"], y)
    y = second_story(draw, data["second"], y)
    y = numbers_band(draw, data, y)
    y = sections_grid(draw, data, y)
    y = briefs_block(draw, data, y)
    footer(draw, data)

    page.save(OUT_PATH, format="PNG")
    items = 2 + sum(len(s["stories"]) for s in data["sections"]) \
        + len(data["briefs"])
    print(f"rendered {OUT_PATH}: {os.path.getsize(OUT_PATH)} bytes, "
          f"{items} news items, body flowed to y={y}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
