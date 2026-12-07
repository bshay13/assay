#!/usr/bin/env python3
"""Render demo/assay.gif by replaying the real output of demo/gate-demo.sh.

Needs only Pillow (`pip install pillow`), so it runs anywhere; no vhs, ttyd or
ffmpeg. The text in the GIF is whatever the gate printed, captured fresh, not a
mock-up. Run from the repo root:  python3 demo/render_gif.py
"""

from __future__ import annotations

import pathlib
import re
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "demo" / "assay.gif"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
COLS, ROWS, SIZE, PAD = 84, 20, 17, 24
BG, FG, DIM, RED, GREEN, CMD = "#1e1f29", "#e6e6e6", "#8b8fa3", "#ff6b6b", "#5af78e", "#8be9fd"


def capture() -> list[str]:
    raw = subprocess.run(
        ["bash", str(ROOT / "demo" / "gate-demo.sh")],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # one stream, so lines keep the order a terminal shows
        text=True,
        check=False,
    )
    text = re.sub(r"\x1b\[[0-9;]*m", "", raw.stdout)
    lines: list[str] = []
    for ln in text.splitlines():
        lines.extend(textwrap.wrap(ln, COLS, subsequent_indent="  ") or [""])
    return lines


def colour(line: str) -> str:
    if line.startswith("$"):
        return CMD
    if line.startswith("BLOCKED"):
        return RED
    if line.startswith("committed"):
        return GREEN
    if line.startswith("#"):
        return DIM
    return FG


def main() -> int:
    font = ImageFont.truetype(FONT, SIZE)
    cw = int(font.getlength("M"))
    ch = SIZE + 6
    w, h = cw * COLS + PAD * 2, ch * ROWS + PAD * 2
    frames: list[Image.Image] = []
    durations: list[int] = []

    def snap(shown: list[tuple[str, str]], ms: int) -> None:
        im = Image.new("RGB", (w, h), BG)
        d = ImageDraw.Draw(im)
        for i, (txt, col) in enumerate(shown[-ROWS:]):
            d.text((PAD, PAD + i * ch), txt, font=font, fill=col)
        frames.append(im)
        durations.append(ms)

    shown: list[tuple[str, str]] = []
    for line in capture():
        col = colour(line)
        if line.startswith("$"):
            for i in range(2, len(line) + 1, 2):  # typed
                snap([*shown, (line[:i], col)], 35)
            shown.append((line, col))
            snap(shown, 700)
        else:
            shown.append((line, col))
            snap(shown, 140 if line.strip() else 60)
    durations[-1] = 4000
    frames[0].save(
        OUT, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True
    )
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB, {len(frames)} frames)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
