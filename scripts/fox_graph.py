"""Render an animated SVG of a fox walking across a GitHub contribution graph.

Usage:
  GITHUB_TOKEN=... python scripts/fox_graph.py <username> <out_dir>
  python scripts/fox_graph.py --sample <out_dir>     # fake data, for previews

Writes fox-graph-light.svg and fox-graph-dark.svg. Pure standard library.
"""
import json
import os
import random
import sys
import urllib.request

PRIMARY, CORAL, TEAL = "#3D5AFE", "#FF7A59", "#14B8A6"
THEMES = {
    "light": dict(empty="#EBEDF0", levels=["#C7CEFF", "#8C9BFF", "#5A72FF", "#3D5AFE"], text="#5C6378"),
    "dark": dict(empty="#161B22", levels=["#1C2A6E", "#2C3C9E", "#3D5AFE", "#8C9BFF"], text="#9AA3B8"),
}
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

CELL, GAP = 11, 3
STEP = CELL + GAP
TOP = 40            # lane above the grid where the fox walks
LEFT = 8
PER_COL = 0.16      # seconds the fox takes per week column
HOLD = 3.0          # seconds the full graph stays visible
FADE = 1.0


def fetch(user, token):
    query = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{contributionLevel date}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[LEVEL[d["contributionLevel"]] for d in w["contributionDays"]] for w in cal["weeks"]]
    return weeks, cal["totalContributions"]


def sample():
    random.seed(7)
    weeks = [[random.choice([0, 0, 0, 1, 1, 2, 3, 4]) for _ in range(7)] for _ in range(53)]
    weeks[-1] = weeks[-1][:3]
    return weeks, 153


FOX = """<g id="fox">
  <path d="M2 9 L0 -2 L9 4 Z" fill="#FF7A59"/><path d="M22 9 L24 -2 L15 4 Z" fill="#FF7A59"/>
  <path d="M3 6 L2 1 L7 4 Z" fill="#3B2A2A"/><path d="M21 6 L22 1 L17 4 Z" fill="#3B2A2A"/>
  <path d="M0 10 C0 3 6 1 12 1 C18 1 24 3 24 10 C24 15 18 20 12 20 C6 20 0 15 0 10 Z" fill="#FF7A59"/>
  <path d="M12 20 C8 20 4 17 3 14 C6 15 9 13 12 11 C15 13 18 15 21 14 C20 17 16 20 12 20 Z" fill="#FFF4EC"/>
  <circle cx="8" cy="10" r="1.8" fill="#1F2433"/><circle cx="16" cy="10" r="1.8" fill="#1F2433"/>
  <ellipse cx="12" cy="15" rx="1.6" ry="1.1" fill="#1F2433"/>
  <path d="M-2 16 C-10 15 -12 8 -9 3 C-8 8 -5 11 -1 12 Z" fill="#FF7A59"/>
  <path d="M-9 3 C-11 6 -11 8 -10 10 C-9 8 -8.5 6 -9 3 Z" fill="#FFF4EC"/>
</g>"""


def render(weeks, total, mode):
    t = THEMES[mode]
    ncol = len(weeks)
    width = LEFT * 2 + ncol * STEP
    height = TOP + 7 * STEP + 22
    walk = ncol * PER_COL
    cycle = walk + HOLD + FADE + 0.6
    p = lambda s: f"{s / cycle * 100:.2f}%"

    cells, overlays = [], []
    for c, week in enumerate(weeks):
        for r, lvl in enumerate(week):
            x, y = LEFT + c * STEP, TOP + r * STEP
            cells.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{t["empty"]}"/>')
            if lvl:
                overlays.append(
                    f'<rect class="c" style="animation-delay:{c * PER_COL:.2f}s" x="{x}" y="{y}" '
                    f'width="{CELL}" height="{CELL}" rx="2.5" fill="{t["levels"][lvl - 1]}"/>')

    css = f"""
.c{{opacity:0;animation:reveal {cycle:.2f}s linear infinite}}
@keyframes reveal{{0%{{opacity:0}}1.5%{{opacity:1}}{p(cycle - FADE - 0.6)}{{opacity:1}}{p(cycle - 0.6)}{{opacity:0}}100%{{opacity:0}}}}
#walker{{animation:walk {cycle:.2f}s linear infinite}}
@keyframes walk{{0%{{transform:translate({LEFT - 40}px,4px);opacity:1}}
 {p(walk)}{{transform:translate({LEFT + ncol * STEP - 4}px,4px);opacity:1}}
 {p(walk + 0.4)}{{transform:translate({LEFT + ncol * STEP + 10}px,4px);opacity:0}}
 100%{{transform:translate({LEFT - 40}px,4px);opacity:0}}}}
#bob{{animation:bob .32s ease-in-out infinite alternate}}
@keyframes bob{{from{{transform:translateY(0)}}to{{transform:translateY(-2.5px)}}}}
@media (prefers-reduced-motion:reduce){{.c{{animation:none;opacity:1}}#walker{{animation:none;transform:translate({LEFT + ncol * STEP - 40}px,4px)}}#bob{{animation:none}}}}
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="A fox walking across my contribution graph: {total} contribution{'' if total == 1 else 's'} in the last year">
<style>{css}</style>
{''.join(cells)}
{''.join(overlays)}
<g id="walker"><g id="bob"><g transform="scale(1.3)">{FOX}</g></g></g>
<text x="{LEFT}" y="{height - 4}" font-family="'Segoe UI', Inter, Helvetica, Arial, sans-serif" font-size="11" fill="{t['text']}">{total} contribution{'' if total == 1 else 's'} in the last year</text>
</svg>"""


def main():
    if sys.argv[1] == "--sample":
        weeks, total = sample()
    else:
        weeks, total = fetch(sys.argv[1], os.environ["GITHUB_TOKEN"])
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for mode in THEMES:
        with open(os.path.join(out, f"fox-graph-{mode}.svg"), "w") as f:
            f.write(render(weeks, total, mode))
    print(f"wrote fox graph for {len(weeks)} weeks, {total} contributions")


if __name__ == "__main__":
    main()
