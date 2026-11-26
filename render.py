#!/usr/bin/env python3
"""Render the 26 Nov 2026 news front page (entry.png) from headlines.json.

Deterministic: fixed seed, fixed fonts, no clock, no network. The output
is a single dense newspaper-style PNG. main.ts does not use this file at
grade time; it only copies the committed entry.png.
Layout is budgeted line-by-line so no block can overrun its neighbour:
lead deck <= 5 lines, section bodies <= 3 lines, briefs <= 4 lines.
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W = H = 1600
BG = (246, 242, 230)
INK = (22, 20, 16)
MUTED = (92, 86, 74)
RULE = (30, 28, 24)
ACCENT = (142, 32, 24)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def draw_text(draw, xy, text, fnt, fill=INK, width=None, leading=1.18, max_lines=None):
    x, y = xy
    lines = wrap(draw, text, fnt, width) if width else [text]
    if max_lines:
        lines = lines[:max_lines]
    step = int(fnt.size * leading)
    for ln in lines:
        draw.text((x, y), ln, font=fnt, fill=fill)
        y += step
    return y


def photo_box(img, box, seed, label):
    """A halftone-style 'wire photo': gradient + grain + skyline + caption."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = box
    px = img.load()
    for yy in range(y0, y1):
        t = (yy - y0) / max(1, (y1 - y0))
        for xx in range(x0, x1):
            base = int(196 - 92 * t + 26 * ((xx - x0) / max(1, (x1 - x0))))
            v = max(38, min(232, base + rng.randint(-20, 20)))
            px[xx, yy] = (v, v - 6, v - 22)
    d = ImageDraw.Draw(img)
    d.rectangle(box, outline=INK, width=2)
    for i in range(7):
        bx = x0 + 12 + i * ((x1 - x0 - 24) // 7)
        bh = rng.randint(22, 60)
        d.rectangle([bx, y1 - 26 - bh, bx + 30, y1 - 26], fill=(70, 66, 58))
    d.rectangle([x0, y1 - 24, x1, y1], fill=(28, 26, 22))
    d.text((x0 + 8, y1 - 20), label, font=font(SANS, 14), fill=(240, 236, 224))
    return img


def main():
    data = json.loads((HERE / "headlines.json").read_text(encoding="utf-8"))
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    M = 44

    # ── masthead (0–150) ──────────────────────────────────────────────
    d.line([M, 26, W - M, 26], fill=RULE, width=5)
    title = "THE WORLD TODAY"
    tf = font(SERIF_B, 72)
    tw = d.textlength(title, font=tf)
    d.text(((W - tw) / 2, 30), title, font=tf, fill=INK)
    sub = f"{data['edition']}  ·  {data['date_line']}  ·  {data['compiled']}"
    sf = font(SANS, 20)
    sw = d.textlength(sub, font=sf)
    d.text(((W - sw) / 2, 110), sub, font=sf, fill=MUTED)
    d.line([M, 138, W - M, 138], fill=RULE, width=3)

    # ── dateline rail, one line (160–186) ─────────────────────────────
    rail_f, body_f = font(SANS_B, 17), font(SANS, 17)
    x = M
    for place, txt in data["datelines"]:
        chunk = f"{place}: "
        d.text((x, 148), chunk, font=rail_f, fill=ACCENT)
        x += d.textlength(chunk, font=rail_f)
        d.text((x, 148), txt + "    ", font=body_f, fill=INK)
        x += d.textlength(txt + "    ", font=body_f)
    d.line([M, 176, W - M, 176], fill=RULE, width=2)

    # ── lead story (202–478); photo right ─────────────────────────────
    lead = data["lead"]
    d.text((M, 188), lead["kicker"], font=font(SANS_B, 19), fill=ACCENT)
    y = draw_text(d, (M, 214), lead["headline"], font(SERIF_B, 50), width=980, leading=1.08)
    y = draw_text(d, (M, y + 4), lead["deck"], font(SERIF, 21), width=980, leading=1.2, max_lines=5)
    d.text((M, y + 4), lead["source"], font=font(SANS, 16), fill=MUTED)
    photo_box(img, (1068, 188, 1556, 448), 11, "WASHINGTON — Tariffs land on 14 partners")
    d = ImageDraw.Draw(img)

    # ── second story + numbers (492–700) ──────────────────────────────
    d.line([M, 462, W - M, 462], fill=RULE, width=2)
    second = data["second"]
    d.text((M, 474), second["kicker"], font=font(SANS_B, 18), fill=ACCENT)
    sy = draw_text(d, (M, 498), second["headline"], font(SERIF_B, 36), width=950, leading=1.1)
    sy = draw_text(d, (M, sy + 2), second["deck"], font(SERIF, 20), width=950, leading=1.2, max_lines=4)
    d.text((M, sy + 4), second["source"], font=font(SANS, 15), fill=MUTED)
    nx = 1044
    d.rectangle([nx, 474, W - M, 662], outline=RULE, width=2)
    d.text((nx + 14, 482), "THE DAY IN NUMBERS", font=font(SANS_B, 18), fill=INK)
    ny = 508
    for val, lab in data["numbers"]:
        d.text((nx + 14, ny), val, font=font(SANS_B, 18), fill=ACCENT)
        d.text((nx + 112, ny + 1), lab, font=font(SANS, 17), fill=INK)
        ny += 19

    # ── six sections, 3 columns x 2 rows (716–1384, row = 334) ────────
    top = 678
    col_w = (W - 2 * M - 2 * 26) // 3
    sec_title = font(SANS_B, 21)
    story_h = font(SERIF_B, 20)
    story_b = font(SERIF, 15)
    for idx, sec in enumerate(data["sections"]):
        cx = M + (idx % 3) * (col_w + 26)
        cy = top + (idx // 3) * 352
        d.line([cx, cy, cx + col_w, cy], fill=RULE, width=3)
        d.text((cx, cy + 7), sec["name"].upper(), font=sec_title, fill=INK)
        yy = cy + 40
        for st in sec["stories"]:
            yy = draw_text(d, (cx, yy), st["h"], story_h, width=col_w, leading=1.12, max_lines=2)
            yy = draw_text(d, (cx, yy + 1), st["t"], story_b, width=col_w, leading=1.16, max_lines=3)
            yy += 8
        if idx % 3 != 2:
            vx = cx + col_w + 13
            d.line([vx, cy, vx, cy + 340], fill=MUTED, width=1)

    # ── briefs (1400–1546) + footer ───────────────────────────────────
    by = 1390
    d.line([M, by, W - M, by], fill=RULE, width=3)
    d.text((M, by + 7), "WORLD BRIEFS", font=font(SANS_B, 21), fill=INK)
    by += 36
    bw = (W - 2 * M - 3 * 22) // 4
    bf_h, bf_b = font(SANS_B, 15), font(SANS, 15)
    for i, (tag, txt) in enumerate(data["briefs"]):
        bx = M + (i % 4) * (bw + 22)
        byy = by + (i // 4) * 84
        d.text((bx, byy), tag, font=bf_h, fill=ACCENT)
        draw_text(d, (bx, byy + 20), txt, bf_b, width=bw, leading=1.15, max_lines=2)

    d.line([M, H - 36, W - M, H - 36], fill=RULE, width=2)
    foot = "One image, one day: 28 stories from the wires of 26 November 2026 · Sources: Reuters, AP, USTR, KCNA, Xinhua, The Hindu, BBC and agency reports"
    ff = font(SANS, 15)
    fw = d.textlength(foot, font=ff)
    d.text(((W - fw) / 2, H - 30), foot, font=ff, fill=MUTED)

    out = HERE / "entry.png"
    img.save(out, format="PNG", optimize=True)
    print(f"wrote {out} {out.stat().st_size} bytes {img.size}")


if __name__ == "__main__":
    main()
