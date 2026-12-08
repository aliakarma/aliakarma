"""Render the profile README's SVG cards in the portfolio palette.

    python scripts/render.py OUT_DIR            # research + GitHub cards (CI, needs GITHUB_TOKEN)
    python scripts/render.py OUT_DIR --demo     # same, with synthetic GitHub data (local preview)
    python scripts/render.py assets --hero      # hero banner only (committed, rarely changes)

Standard library only. Scholar numbers come from data/profile.json (edited by hand).
"""
import base64
import calendar
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request
from collections import defaultdict
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGIN = os.environ.get("PROFILE_LOGIN", "aliakarma")
W = 900

# Colours from the portfolio (styles/globals.css): noir / parchment / gold.
THEMES = {
    "dark": dict(bg="#08080F", card="#12121F", tile="#1A1A2E", line="#2A2A44", ink="#F7F2E8",
                 muted="#BFB09A", faint="#7C7590", gold="#E8A900", accent="#F4C040", on_gold="#08080F",
                 heat=["#1A1A2E", "#4A3806", "#8A6500", "#C98A00", "#F4C040"]),
    "light": dict(bg="#FAF7F0", card="#FFFFFF", tile="#F4EFE4", line="#E2DAC6", ink="#181422",
                  muted="#4A4256", faint="#6B6275", gold="#966800", accent="#E8A900", on_gold="#181422",
                  heat=["#ECE5D6", "#F9D77E", "#F4C040", "#E8A900", "#B07D00"]),
}


def font_css():
    def face(name, file, weight):
        data = base64.b64encode((ROOT / "assets" / "fonts" / file).read_bytes()).decode()
        return (f"@font-face{{font-family:'{name}';font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2');}}")
    return (face("Cormorant", "CormorantGaramond-latin.woff2", "300 700")
            + face("JBMono", "JetBrainsMono-latin.woff2", "100 800")
            + ".d{font-family:'Cormorant',Georgia,serif}"
            + ".m{font-family:'JBMono',Consolas,monospace}")


def svg(height, t, body, title, extra_css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
            f'viewBox="0 0 {W} {height}" role="img" aria-label="{escape(title)}">'
            f"<title>{escape(title)}</title><style>{font_css()}{extra_css}</style>"
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{height - 1}" rx="18" '
            f'fill="{t["card"]}" stroke="{t["line"]}"/>{body}</svg>')


def text(x, y, s, cls, size, fill, weight=400, anchor="start", spacing=0, extra=""):
    return (f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{spacing}" {extra}>{escape(str(s))}</text>')


def header(t, note):
    return text(40, 42, note.upper(), "m", 10.5, t["faint"], 400, spacing=1.2)


def tile(t, x, y, w, h, big, label, sub, highlight=False):
    fill, ink, soft = (t["accent"], t["on_gold"], t["on_gold"]) if highlight else (t["tile"], t["ink"], t["faint"])
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{fill}"'
            + ("" if highlight else f' stroke="{t["line"]}"') + "/>"
            + text(x + 20, y + 58, big, "d", 52, ink, 600)
            + text(x + 20, y + 82, label.upper(), "m", 10.5, ink, 700, spacing=1.2)
            + text(x + 20, y + 99, sub, "m", 10.5, soft, 400, extra='opacity="0.85"'))


def tiles(t, y, items):
    gap, inner = 16, W - 80
    w = (inner - gap * (len(items) - 1)) / len(items)
    return "".join(tile(t, 40 + i * (w + gap), y, w, 116, *it, highlight=(i == 0)) for i, it in enumerate(items))


# ---------------------------------------------------------------- research card
def research_card(t, r):
    venues = "  ·  ".join(v.upper() for v in r["venues"])
    body = (header(t, f"Google Scholar · updated {r['updated']}")
            + tiles(t, 62, [
                (r["papers"], "Peer-reviewed papers", f"{r['published']} published · {r['accepted']} accepted"),
                (r["under_review"], "Under review", "manuscripts in submission"),
                (r["citations"], "Citations", "Google Scholar"),
                (r["h_index"], "h-index", f"i10-index {r['i10_index']}"),
            ])
            + text(40, 214, "SELECTED VENUES", "m", 10, t["gold"], 700, spacing=1.5)
            + text(170, 214, venues, "m", 10, t["muted"], 400, spacing=0.6))
    title = (f"Research at a glance: {r['papers']} peer-reviewed papers ({r['published']} published, "
             f"{r['accepted']} accepted), {r['under_review']} under review, {r['citations']} citations, "
             f"h-index {r['h_index']}.")
    return svg(240, t, body, title)


# ---------------------------------------------------------------- GitHub card
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch_days(token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-readme-renderer"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    weeks = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def demo_days(today):
    rng = random.Random(7)
    start = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)
    return [(start + dt.timedelta(i), rng.choice([0, 0, 1, 2, 3, 5, 8, 13, 21]) if rng.random() < 0.8 else 0)
            for i in range((today - start).days + 1)]


def stats(days):
    """Totals over the given days: (total, ((year, month), count), (best_day, count))."""
    months = defaultdict(int)
    for d, n in days:
        months[(d.year, d.month)] += n
    total = sum(n for _, n in days)
    best_month = max(months.items(), key=lambda kv: (kv[1], kv[0]))
    best_day = max(days, key=lambda dn: (dn[1], dn[0]))
    return total, best_month, best_day


def levels(counts):
    """Map counts to 0..4 by quartiles of the non-zero counts."""
    nz = sorted(c for c in counts if c)
    if not nz:
        return [0] * len(counts)
    q = [nz[int(len(nz) * f)] for f in (0.25, 0.5, 0.75)]
    return [0 if c == 0 else 1 + sum(c > x for x in q) for c in counts]


def github_card(t, days, today):
    total, ((by, bm), bm_n), (bd, bd_n) = stats(days)
    # Last 26 Sunday-start week columns, like GitHub's own calendar.
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 25 * 7)
    recent = [(d, n) for d, n in days if start <= d <= today]
    lv = levels([n for _, n in recent])
    cell, gap = 22, 4
    grid_w = 26 * (cell + gap) - gap
    x0 = (W - (grid_w + 40)) / 2 + 40
    y0 = 276
    out = []
    last_month = None
    for (d, n), l in zip(recent, lv):
        col, row = (d - start).days // 7, (d.weekday() + 1) % 7
        x, y = x0 + col * (cell + gap), y0 + row * (cell + gap)
        if row == 0 and d.month != last_month and col < 25:
            out.append(text(x, y0 - 12, calendar.month_abbr[d.month].upper(), "m", 10, t["faint"], 400, spacing=1))
            last_month = d.month
        out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="5" fill="{t["heat"][l]}"/>')
        if n:
            ink = t["on_gold"] if l >= 3 else t["muted"]
            out.append(text(x + cell / 2, y + 14.5, n if n < 100 else "99+", "m", 8.5 if n < 10 else 7.5,
                            ink, 600, "middle"))
    for row, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        out.append(text(x0 - 10, y0 + row * (cell + gap) + 15, name, "m", 9, t["faint"], 400, "end"))
    lx = x0 + grid_w
    ly = y0 + 7 * (cell + gap) + 18
    legend = "".join(f'<rect x="{lx - 132 + i * 16}" y="{ly - 10}" width="12" height="12" rx="3" fill="{c}"/>'
                     for i, c in enumerate(t["heat"]))
    legend += (text(lx - 140, ly, "less", "m", 10, t["faint"], 400, "end")
               + text(lx, ly, "more", "m", 10, t["faint"], 400, "end"))
    recent_total = sum(n for _, n in recent)
    body = (header(t, f"redrawn nightly · {today.day} {calendar.month_abbr[today.month]} {today.year}")
            + tiles(t, 62, [
                (f"{total:,}", "Contributions", "in the last year"),
                (f"{bm_n:,}", "Most productive month", f"{calendar.month_name[bm]} {by}"),
                (f"{bd_n:,}", "Best single day", f"{bd.day} {calendar.month_abbr[bd.month]} {bd.year}"),
            ])
            + f'<text x="{x0 - 40}" y="234" class="d" font-size="24" font-weight="600" fill="{t["ink"]}">'
            + f'<tspan fill="{t["gold"]}">{recent_total:,}</tspan> contributions in the last 6 months</text>'
            + "".join(out) + legend
            + text(x0 - 40, ly, "CONTRIBUTIONS PER DAY", "m", 10, t["faint"], 400, spacing=1))
    title = (f"On GitHub: {total:,} contributions in the last year; best month {calendar.month_name[bm]} {by} "
             f"({bm_n:,}); best day {bd.isoformat()} ({bd_n:,}).")
    return svg(int(ly + 30), t, body, title)


# ---------------------------------------------------------------- hero banner
HERO_CSS = """
.spin{transform-origin:752px 158px;animation:spin 60s linear infinite}
.orbit{transform-origin:752px 158px;animation:spin 14s linear infinite}
.pulse{animation:pulse 3.2s ease-in-out infinite}
.p2{animation-delay:1.06s}.p3{animation-delay:2.13s}
.bar{transform-origin:48px 0;animation:grow 1.4s cubic-bezier(.2,.8,.2,1) both}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes pulse{0%,100%{opacity:.55}50%{opacity:1}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@media (prefers-reduced-motion:reduce){.spin,.orbit,.pulse,.bar{animation:none}}
"""


def chip(t, x, y, label, primary):
    w = len(label) * 7.8 + 26  # mono advance 0.6em at 11px + 1.2 letter-spacing
    stroke = t["gold"] if primary else t["line"]
    ink = t["gold"] if primary else t["muted"]
    return (f'<rect x="{x}" y="{y}" width="{w}" height="26" rx="13" fill="none" stroke="{stroke}"/>'
            + text(x + 13, y + 17, label, "m", 11, ink, 500, spacing=1.2)), w


def hero(t):
    cx, cy = 752, 158
    grid = (f'<defs><pattern id="g" width="24" height="24" patternUnits="userSpaceOnUse">'
            f'<path d="M24 0H0V24" fill="none" stroke="{t["line"]}" stroke-width="1"/></pattern>'
            f'<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="0.45" stop-color="#fff" stop-opacity="0.9"/><stop offset="1" stop-color="#fff" stop-opacity="1"/>'
            f'</linearGradient><mask id="m"><rect x="0" y="0" width="{W}" height="316" fill="url(#fade)"/></mask></defs>'
            f'<rect x="1" y="1" width="{W - 2}" height="314" rx="18" fill="url(#g)" mask="url(#m)" opacity="0.55"/>')
    left = (f'<circle cx="52" cy="50" r="4" fill="{t["gold"]}" class="pulse"/>'
            + text(66, 54, "RESEARCHER PROFILE  /  AI V&V LAB · KFUPM", "m", 11, t["faint"], 400, spacing=1.6)
            + text(44, 142, "Ali Akarma", "d", 84, t["ink"], 600, spacing=-1)
            + f'<rect class="bar" x="48" y="162" width="132" height="3" rx="1.5" fill="{t["gold"]}"/>'
            + text(48, 206, "Agentic AI that can be checked, secured, and held to account.", "d", 21,
                   t["muted"], 500, extra='font-style="italic"'))
    x = 48
    for i, label in enumerate(("AI V&V", "SECURE AI", "ACCOUNTABLE AUTONOMY")):
        c, w = chip(t, x, 236, label, i == 0)
        left += c
        x += w + 10
    left += text(48, 292, "MADINAH, SAUDI ARABIA  ·  ALIAKARMA.CODES", "m", 10, t["faint"], 400, spacing=1.6)

    ticks = "".join(f'<line x1="{cx}" y1="{cy - 126}" x2="{cx}" y2="{cy - (120 if i % 3 else 116)}" '
                    f'stroke="{t["faint"]}" stroke-width="1" transform="rotate({i * 10} {cx} {cy})"/>'
                    for i in range(36))
    nodes = ""
    for i, (ang, label, anchor, dx, dy) in enumerate(((-90, "VERIFY", "middle", 0, -18),
                                                       (30, "SECURE", "start", 16, 4),
                                                       (150, "GOVERN", "end", -16, 4))):
        nx, ny = cx + 80 * math.cos(math.radians(ang)), cy + 80 * math.sin(math.radians(ang))
        nodes += (f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="9" fill="{t["card"]}" stroke="{t["gold"]}" stroke-width="1.5"/>'
                  f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="4" fill="{t["gold"]}" class="pulse p{i + 1}"/>'
                  + text(f"{nx + dx:.1f}", f"{ny + dy:.1f}", label, "m", 10, t["muted"], 500, anchor, 1.6))
    right = (f'<g class="spin">{ticks}</g>'
             f'<circle cx="{cx}" cy="{cy}" r="112" fill="none" stroke="{t["line"]}" stroke-width="1"/>'
             f'<circle cx="{cx}" cy="{cy}" r="80" fill="none" stroke="{t["gold"]}" stroke-opacity="0.45" '
             f'stroke-width="1" stroke-dasharray="2 6"/>'
             f'<circle cx="{cx}" cy="{cy}" r="46" fill="none" stroke="{t["line"]}" stroke-width="1"/>'
             f'<g class="orbit"><circle cx="{cx}" cy="{cy - 112}" r="4.5" fill="{t["accent"]}"/>'
             f'<circle cx="{cx}" cy="{cy - 112}" r="10" fill="{t["accent"]}" opacity="0.18"/></g>'
             f'<circle cx="{cx}" cy="{cy}" r="30" fill="{t["accent"]}"/>'
             + text(cx, cy + 12, "A", "d", 36, t["on_gold"], 700, "middle")
             + nodes)
    return svg(316, t, grid + left + right, "Ali Akarma: AI researcher working on agentic AI that can be checked, "
                                            "secured, and held to account. AI V&V, Secure AI, Accountable Autonomy.",
               HERO_CSS)


# ---------------------------------------------------------------- main
def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    if "--hero" in argv:
        for name, t in THEMES.items():
            (out / f"hero-{name}.svg").write_text(hero(t), encoding="utf-8")
        return
    today = dt.date.today()
    if "--demo" in argv:
        days = demo_days(today)
    else:
        token = os.environ.get("GITHUB_TOKEN") or sys.exit("GITHUB_TOKEN is not set (use --demo for a preview)")
        days = fetch_days(token)
    research = json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))["research"]
    for name, t in THEMES.items():
        (out / f"research-{name}.svg").write_text(research_card(t, research), encoding="utf-8")
        (out / f"github-{name}.svg").write_text(github_card(t, days, today), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
