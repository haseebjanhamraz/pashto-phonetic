#!/usr/bin/env python3
"""Generate the README keyboard diagram from mapping.tsv."""

import argparse
import csv
import unicodedata
from html import escape
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT / "docs" / "keyboard-layout.svg"
ROWS = (
    (18, ("TLDE", *(f"AE{i:02d}" for i in range(1, 13))), "`1234567890-="),
    (49, (*(f"AD{i:02d}" for i in range(1, 13)), "BKSL"), "qwertyuiop[]\\"),
    (68, tuple(f"AC{i:02d}" for i in range(1, 12)), "asdfghjkl;'"),
    (93, tuple(f"AB{i:02d}" for i in range(1, 11)), "zxcvbnm,./"),
)


def glyph(value):
    code = value.split()[0]
    if code == "VoidSymbol":
        return "—", "empty"
    character = chr(int(code[1:], 16))
    category = unicodedata.category(character)
    if category == "Cf":
        return "U+" + code[1:], "code"
    if category.startswith("M"):
        return "◌" + character, "glyph"
    return escape(character), "glyph"


def draw(mapping):
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1010 512" role="img" aria-labelledby="title description">
  <title id="title">Pashto (Phonetic) keyboard layout</title>
  <desc id="description">Four keyboard rows. Each key shows its US QWERTY label above the normal, Shift, and AltGr outputs. The README links to a text reference.</desc>
  <style>
    text { font-family: system-ui, sans-serif; fill: #152a33; }
    .title { font-size: 24px; font-weight: 700; }
    .legend { font-size: 14px; }
    .label { font-size: 12px; font-weight: 700; }
    .key { fill: #fff; stroke: #afc3c8; }
    .glyph { font-family: "Noto Sans Arabic", "DejaVu Sans", sans-serif; font-size: 23px; }
    .code, .empty { font-size: 10px; fill: #48626a; }
    .normal { fill: #16343f; }
    .shift { fill: #6e3257; }
    .altgr { fill: #235747; }
  </style>
  <rect width="1010" height="512" rx="12" fill="#edf4f4"/>
  <text x="18" y="33" class="title">Pashto (Phonetic) keyboard layout</text>
  <text x="18" y="57" class="legend"><tspan class="normal">Top: Normal</tspan><tspan class="shift" dx="16">Middle: Shift</tspan><tspan class="altgr" dx="16">Bottom: AltGr</tspan><tspan dx="16">AltGr is Right Alt</tspan></text>''']
    for index, (offset, keys, labels) in enumerate(ROWS):
        y = 71 + index * 101
        for column, (key, label) in enumerate(zip(keys, labels, strict=True)):
            x = offset + column * 72
            values = mapping[key]
            svg.append(f'  <g transform="translate({x} {y})">')
            details = ", ".join(f"{layer}: {values[layer]}" for layer in ("Normal", "Shift", "AltGr"))
            svg.append(f'    <title>{escape(label)} ({key}) — {escape(details)}</title>')
            svg.append('    <rect class="key" width="68" height="95" rx="6"/>')
            svg.append(f'    <text class="label" x="7" y="15">{escape(label)}</text>')
            for layer, baseline in zip(("Normal", "Shift", "AltGr"), (28, 55, 82), strict=True):
                character, style = glyph(values[layer])
                layer_class = layer.lower() if style == "glyph" else ""
                svg.append(
                    f'    <text class="{style} {layer_class}" x="40" y="{baseline}" '
                    f'text-anchor="middle">{character}</text>'
                )
            svg.append("  </g>")
    svg.extend([
        '  <text x="18" y="495" class="legend">— means no character. Invisible characters use Unicode codes. Shift+AltGr matches AltGr.</text>',
        "</svg>",
    ])
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the saved diagram differs")
    args = parser.parse_args()
    with (PROJECT / "mapping.tsv").open(encoding="utf-8", newline="") as table:
        mapping = {row["Key"]: row for row in csv.DictReader(table, delimiter="\t")}
    if set(mapping) != {key for _, keys, _ in ROWS for key in keys}:
        raise SystemExit("The diagram rows must cover all mapped keys.")
    diagram = draw(mapping)
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != diagram:
            raise SystemExit("Regenerate the diagram with python3 scripts/draw-layout.py.")
    else:
        OUTPUT.write_text(diagram, encoding="utf-8")
