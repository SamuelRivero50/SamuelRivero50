#!/usr/bin/env python3
"""Regenerates assets/cards/stats.svg with live GitHub data.

Runs in GitHub Actions (see .github/workflows/update-stats.yml) using only the
Python standard library. Uses STATS_TOKEN if present (includes private
contributions), otherwise the default GITHUB_TOKEN.
"""
import json, os, sys, urllib.request, html
from pathlib import Path

USER = "SamuelRivero50"
ORG = "RiveroDeveloper"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "cards" / "stats.svg"
FONTS = json.loads((Path(__file__).parent / "fonts.json").read_text())

BG, TILE, BORDER = "#10151D", "#121923", "#3D444D"
FG, MUTED, DIM = "#E6EDF3", "#9198A1", "#656C76"
SHORT = {"JavaScript": "JS", "TypeScript": "TS", "Python": "Py", "C++": "C++", "Jupyter Notebook": "Jupyter"}

QUERY = """
query($user:String!, $org:String!) {
  user(login:$user) {
    followers { totalCount }
    following { totalCount }
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false, first:100) {
      totalCount
      nodes { languages(first:10, orderBy:{field:SIZE, direction:DESC}) { edges { size node { name color } } } }
    }
  }
  organization(login:$org) {
    repositories(privacy:PUBLIC, first:100) {
      totalCount
      nodes { isFork languages(first:10, orderBy:{field:SIZE, direction:DESC}) { edges { size node { name color } } } }
    }
  }
}"""

def fetch():
    token = os.environ.get("STATS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token: sys.exit("Missing GITHUB_TOKEN / STATS_TOKEN")
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"user": USER, "org": ORG}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": USER})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in data: sys.exit(f"GraphQL error: {data['errors']}")
    u, o = data["data"]["user"], data["data"]["organization"]
    langs = {}
    repos = u["repositories"]["nodes"] + [r for r in o["repositories"]["nodes"] if not r["isFork"]]
    for r in repos:
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]; langs.setdefault(n, [0, e["node"]["color"] or "#6E7681"]); langs[n][0] += e["size"]
    total = sum(v[0] for v in langs.values()) or 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1][0])
    top = [(SHORT.get(n, n), round(v[0] / total * 100), v[1]) for n, v in ranked[:5]]
    other = 100 - sum(p for _, p, _ in top)
    if other > 0: top.append(("Other", other, "#6E7681"))
    return {
        "contributions": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "personal": u["repositories"]["totalCount"], "org": o["repositories"]["totalCount"],
        "followers": u["followers"]["totalCount"], "following": u["following"]["totalCount"],
        "langs": [l for l in top if l[1] > 0],
    }

# ---------- drawing ----------
def measure(t, key, size): return sum(FONTS[key]["adv"].get(c, 0.55) for c in t) * size

class SVG:
    def __init__(s, w, h): s.w, s.h, s.p, s.defs = w, h, [], []
    def add(s, x): s.p.append(x)
    def text(s, x, y, t, key="BG400", size=14, fill=FG, anchor="start"):
        s.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="BG" font-weight="{FONTS[key]["weight"]}" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{html.escape(t)}</text>')
    def render(s):
        css = "".join(f"@font-face{{font-family:'BG';font-weight:{f['weight']};src:url(data:font/woff2;base64,{f['woff2']}) format('woff2')}}" for f in FONTS.values())
        return (f'<svg width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" fill="none" xmlns="http://www.w3.org/2000/svg">'
                f'<defs><style>{css}</style>{"".join(s.defs)}</defs>{"".join(s.p)}</svg>')

GH_ICON = ('<path d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.403 5.403 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4"/><path d="M9 18c-4.51 2-5-2-7-2"/>')

def chip(s, x, y, label, color):
    w = measure(label, "BG400", 11.5) + 14
    s.add(f'<rect x="{x + .5:.1f}" y="{y + .5}" width="{w - 1:.1f}" height="19" rx="3.5" stroke="{color}" stroke-opacity=".75"/>')
    s.text(x + 7, y + 14, label, "BG400", 11.5, color)
    return w

def draw(d):
    W, Hh = 417, 176
    s = SVG(W, Hh)
    s.add(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{Hh - 1}" rx="5.5" fill="{BG}" stroke="{BORDER}"/>')
    tab = "GitHub stats"; tw = measure(tab, "BG400", 13.5) + 45
    s.add(f'<path d="M6 .5H{tw:.1f}V26.5H0.5V6A5.5 5.5 0 0 1 6 .5Z" fill="{TILE}" stroke="{BORDER}"/>')
    s.add(f'<svg x="12" y="6.5" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{FG}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{GH_ICON}</svg>')
    s.text(31, 18, tab, "BG400", 13.5, FG)
    s.text(W - 14, 18, f"{d['followers']} followers | {d['following']} following", "BG400", 12.5, MUTED, "end")
    c, r = f"{d['contributions']:,}", str(d["personal"] + d["org"])
    s.text(16, 80, c, "BG600", 34, FG); s.text(16 + measure(c, "BG600", 34) + 10, 80, "contributions", "BG400", 14.5, FG)
    s.text(W - 16, 80, r, "BG600", 34, FG, "end"); s.text(W - 16 - measure(r, "BG600", 34) - 10, 80, "public repos", "BG400", 14.5, FG, "end")
    x = 16; x += chip(s, x, 94, "last 12 months", "#3FB950") + 6; chip(s, x, 94, f"@{ORG} org", "#D29922")
    xr = W - 16
    for lab, col in [(f"{d['org']} org", "#F85149"), (f"{d['personal']} personal", "#58A6FF")]:
        w = measure(lab, "BG400", 11.5) + 14; xr -= w; chip(s, xr, 94, lab, col); xr -= 6
    langs = list(d["langs"])
    while langs and sum(measure(f"{n} {p}%", "BG400", 11.5) + 22 for n, p, _ in langs) > W - 32:
        n, p, _ = langs.pop(-2) if len(langs) > 2 else langs.pop()  # merge into Other
        if langs and langs[-1][0] == "Other": langs[-1] = ("Other", langs[-1][1] + p, langs[-1][2])
    lx = 16
    for n, p, col in langs:
        lab = f"{n} {p}%"
        s.add(f'<circle cx="{lx + 4}" cy="139.5" r="3.5" fill="{col}"/>'); s.text(lx + 12, 144, lab, "BG400", 11.5, FG)
        lx += measure(lab, "BG400", 11.5) + 22
    s.defs.append(f'<clipPath id="bar"><rect x="16" y="154" width="{W - 32}" height="8" rx="4"/></clipPath>')
    g, bx, tot = '<g clip-path="url(#bar)">', 16.0, sum(p for _, p, _ in langs) or 1
    for n, p, col in langs:
        w = (W - 32) * p / tot; g += f'<rect x="{bx:.1f}" y="154" width="{w + .5:.1f}" height="8" fill="{col}"/>'; bx += w
    s.add(g + "</g>")
    return s.render()

if __name__ == "__main__":
    data = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else fetch()
    print(json.dumps(data, indent=2))
    OUT.write_text(draw(data), encoding="utf-8")
    print(f"Wrote {OUT}")
