#!/usr/bin/env python3
"""Writes assets/light/ from the dark SVGs, so the README reads well in both themes.

Edit the dark files only, then run this script. The daily stats job runs it too.
"""
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
LIGHT = ASSETS / "light"

COLORS = {
    # surfaces and lines
    "#10151D": "#FFFFFF", "#121923": "#F6F8FA", "#293340": "#D8DEE4", "#3D444D": "#D1D9E0",
    # text
    "#E6EDF3": "#1F2328", "#9198A1": "#59636E", "#656C76": "#6A737D",
    # accents
    "#56D364": "#1A7F37", "#3FB950": "#1A7F37", "#3FB9A8": "#0F766E", "#F778BA": "#BF3989",
    "#D29922": "#9A6700", "#F85149": "#CF222E", "#58A6FF": "#0969DA",
    # logos that fade on white
    "#FFFFFF": "#252F3E", "#61DAFB": "#149ECA", "#A8B9CC": "#5C7A99", "#F7DF1E": "#D9B600",
}
# Leaves embedded fonts and images untouched
TOKEN = re.compile(r"base64,[A-Za-z0-9+/=]+|#[0-9A-Fa-f]{6}\b")

def light(svg):
    return TOKEN.sub(lambda m: COLORS.get(m[0].upper(), m[0]) if m[0][0] == "#" else m[0], svg)

if __name__ == "__main__":
    for src in sorted(ASSETS.rglob("*.svg")):
        if LIGHT in src.parents or src.name == "sp.svg":
            continue
        out = LIGHT / src.relative_to(ASSETS)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(light(src.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
