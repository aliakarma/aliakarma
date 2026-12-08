"""Render the profile README's SVG cards in the portfolio palette.

    python scripts/render.py OUT_DIR            # all cards (CI, needs GITHUB_TOKEN)
    python scripts/render.py OUT_DIR --demo     # same, with synthetic GitHub data (local preview)
    python scripts/render.py assets --hero      # hero banner only (committed, rarely changes)

Content and Scholar numbers come from data/profile.json (edited by hand).
Fonts are subset per card when fontTools + brotli are installed, else embedded whole.
"""
import base64
import calendar
import datetime as dt
import io
import json
import math
import os
import random
import re
import sys
import urllib.request
from collections import defaultdict
from functools import lru_cache
from html import escape, unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGIN = os.environ.get("PROFILE_LOGIN", "aliakarma")
W = 900

# Colours from the portfolio (styles/globals.css): noir / parchment / gold.
THEMES = {
    "dark": dict(card="#12121F", tile="#1A1A2E", line="#2A2A44", ink="#F7F2E8",
                 muted="#BFB09A", faint="#8A8399", gold="#E8A900", accent="#F4C040", on_gold="#08080F",
                 shimmer=["#E8A900", "#F4C040", "#FDEEBF", "#F4C040", "#E8A900"],
                 heat=["#1A1A2E", "#4A3806", "#8A6500", "#C98A00", "#F4C040"]),
    "light": dict(card="#FFFFFF", tile="#FAF7F0", line="#E2DAC6", ink="#181422",
                  muted="#4A4256", faint="#6B6275", gold="#966800", accent="#E8A900", on_gold="#181422",
                  shimmer=["#7A5400", "#966800", "#C98A00", "#966800", "#7A5400"],
                  heat=["#ECE5D6", "#F9D77E", "#F4C040", "#E8A900", "#B07D00"]),
}

# class -> (family, file, weight range, CSS stack, fallback advance in em)
FONTS = {
    "d": ("Cormorant", "CormorantGaramond-latin.woff2", "300 700", "'Cormorant',Georgia,serif", 0.46),
    "m": ("JBMono", "JetBrainsMono-latin.woff2", "100 800", "'JBMono',Consolas,monospace", 0.6),
    "i": ("Inter", "Inter-latin.woff2", "100 900", "'Inter','Segoe UI',Helvetica,Arial,sans-serif", 0.54),
}

ICONS = {  # 24x24 stroke icons
    "briefcase": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>',
    "flame": '<path d="M12 3c.8 3.6 5 5.2 5 10a5 5 0 0 1-10 0c0-2.6 1.4-4.2 2.6-5.2.3 1.9 1.3 3 2.4 3.2-.2-2.8-.8-5.2 0-8z"/>',
    "shield": '<path d="M12 3l7 3v5.5c0 4.3-2.9 8-7 9.5-4.1-1.5-7-5.2-7-9.5V6z"/><path d="M9 12l2 2 4-4"/>',
    "doc": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
    "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3M9 21h6"/>',
    "bank": '<path d="M3 10l9-6 9 6M5 10v8M10 10v8M14 10v8M19 10v8M3 21h18M4 18h16"/>',
    "award": '<circle cx="12" cy="9" r="5.5"/><path d="M8.8 13.6L7.5 21l4.5-2.5 4.5 2.5-1.3-7.4"/>',
    "eye": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "check": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 9l1.6 1.6L13 7.2M8 15.5l1.6 1.6 3.4-3.4"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3M12 15v2"/>',
    "users": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.4"/><path d="M16.5 14.1c2.6.3 4.5 2.8 4.5 5.9"/>',
    "city": '<path d="M3 21h18M5 21V9l5-3v15M10 21V11h9v10M13 14h3M13 17h3M7 11h1M7 14h1M7 17h1"/>',
    "network": '<circle cx="12" cy="5" r="2.2"/><circle cx="5" cy="18" r="2.2"/><circle cx="19" cy="18" r="2.2"/><circle cx="12" cy="13" r="2.2"/><path d="M12 7.2v3.6M10.2 14.3l-3.6 2.4M13.8 14.3l3.6 2.4"/>',
    "arrow": '<path d="M7 17L17 7M8 7h9v9"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5l8.5 6 8.5-6"/>',
    "hourglass": '<path d="M6 3h12M6 21h12M7 3c0 4 5 5.5 5 9s-5 5-5 9M17 3c0 4-5 5.5-5 9s5 5 5 9"/>',
    "quote": '<path d="M5 18c2.5-1 4-3 4-6V7H5v5h4M15 18c2.5-1 4-3 4-6V7h-4v5h4"/>',
    "chart": '<path d="M3 21h18M6 18v-6M11 18V8M16 18v-4M20 18V5"/>',
    "commit": '<circle cx="12" cy="12" r="3.5"/><path d="M2 12h6.5M15.5 12H22"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "code": '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>',
    "key": '<circle cx="8" cy="15" r="4.5"/><path d="M11.2 11.8L20 3M16.5 6.5l2.5 2.5M14 9l2 2"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/>',
    "scholar": '<path d="M2 9.5L12 4l10 5.5L12 15z"/><path d="M6 12v4.5c0 1.6 2.7 3 6 3s6-1.4 6-3V12M22 9.5V15"/>',
    "linkedin": '<rect x="3" y="3" width="18" height="18" rx="3.5"/><path d="M8 10.5V17M8 7.3v.1M12 17v-6.5M12 13.6c0-1.9 1.2-3.1 2.6-3.1 1.5 0 2.4 1 2.4 2.7V17"/>',
    "orcid": '<circle cx="12" cy="12" r="9.5"/><path d="M8.3 10.6v5.9M8.3 7.7v.1M11.6 7.9v8.6h2a4.3 4.3 0 0 0 0-8.6z"/>',
    "cv": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M12 11v6M9.5 14.5L12 17l2.5-2.5"/>',
}


# ---------------------------------------------------------------- fonts and text
@lru_cache(maxsize=None)
def _metrics(cls):
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(ROOT / "assets" / "fonts" / FONTS[cls][1])
        return f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm
    except ImportError:
        return None


def measure(s, cls, size, weight=400, spacing=0):
    """Rendered width of s in px (font advances when fontTools is present, else an estimate)."""
    m = _metrics(cls)
    if m:
        cmap, hmtx, upm = m
        units = sum(hmtx.get(cmap.get(ord(c), ".notdef"), (upm // 2, 0))[0] for c in s)
        w = units / upm * size
    else:
        w = len(s) * size * FONTS[cls][4]
    return w * (1.04 if weight >= 600 else 1) + spacing * len(s)


def wrap(s, width, cls, size, weight=400):
    lines, cur = [], ""
    for word in s.split():
        cand = f"{cur} {word}".strip()
        if cur and measure(cand, cls, size, weight) > width:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    return lines + [cur] if cur else lines


def _font_bytes(cls, chars):
    path = ROOT / "assets" / "fonts" / FONTS[cls][1]
    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
        font = TTFont(path)
        sub = subset.Subsetter(subset.Options(layout_features=["*"]))
        sub.populate(text=chars)
        sub.subset(font)
        font.flavor = "woff2"
        buf = io.BytesIO()
        font.save(buf)
        return buf.getvalue()
    except ImportError:  # no fontTools/brotli: embed the whole Latin file
        return path.read_bytes()


def font_css(body):
    used = defaultdict(set)
    for cls, inner in re.findall(r'<text[^>]*class="(\w)"[^>]*>(.*?)</text>', body, re.S):
        used[cls] |= set(unescape(re.sub(r"<[^>]+>", "", inner)))
    css = ""
    for cls, chars in sorted(used.items()):
        fam, _, weight, stack, _ = FONTS[cls]
        data = base64.b64encode(_font_bytes(cls, "".join(sorted(chars)) + " ")).decode()
        css += (f"@font-face{{font-family:'{fam}';font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{data}) format('woff2');}}.{cls}{{font-family:{stack}}}")
    return css


def svg(w, h, t, body, title, css="", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
            f"<style>{font_css(body)}{css}</style>{defs}"
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="18" fill="{t["card"]}" stroke="{t["line"]}"/>'
            f"{body}</svg>")


def text(x, y, s, cls, size, fill, weight=400, anchor="start", spacing=0, extra="", raw=False):
    inner = s if raw else escape(str(s))
    return (f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{spacing}" {extra}>{inner}</text>')


def icon(name, x, y, size, color, sw=1.7):
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})" fill="none" stroke="{color}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def icon_box(t, x, y, size, name):
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size * 0.28:.1f}" fill="{t["accent"]}" '
            f'fill-opacity="0.12" stroke="{t["accent"]}" stroke-opacity="0.45"/>'
            + icon(name, x + size * 0.22, y + size * 0.22, size * 0.56, t["gold"]))


def pill(t, x, y, label, style="outline", ico=None, right=False):
    label = label.upper()
    w = measure(label, "m", 10, 700, 1.2) + 22 + (16 if ico else 0)
    x = x - w if right else x
    fill, stroke, ink = {"solid": (t["accent"], "none", t["on_gold"]),
                         "outline": ("none", t["gold"], t["gold"]),
                         "muted": ("none", t["line"], t["muted"])}[style]
    out = f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="22" rx="11" fill="{fill}" stroke="{stroke}"/>'
    tx = x + 11
    if ico:
        out += icon(ico, tx - 2, y + 4, 14, ink, 2)
        tx += 16
    return out + text(tx, y + 15, label, "m", 10, ink, 700, spacing=1.2), w


def label(x, y, s, t):
    return text(x, y, s.upper(), "m", 10.5, t["gold"], 700, spacing=1.6)


# ---------------------------------------------------------------- stat tiles
def tile(t, x, y, w, h, big, name, sub, ico, highlight=False):
    fill, ink, soft = (t["accent"], t["on_gold"], t["on_gold"]) if highlight else (t["tile"], t["ink"], t["faint"])
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="12" fill="{fill}"'
            + ("" if highlight else f' stroke="{t["line"]}"') + "/>"
            + icon(ico, x + w - 40, y + 18, 20, t["on_gold"] if highlight else t["gold"])
            + text(x + 20, y + 58, big, "d", 52, ink, 600)
            + text(x + 20, y + 82, name.upper(), "m", 10.5, ink, 700, spacing=1.2)
            + text(x + 20, y + 99, sub, "m", 10.5, soft, 400, extra='opacity="0.85"'))


def tiles(t, y, items):
    gap, inner = 16, W - 80
    w = (inner - gap * (len(items) - 1)) / len(items)
    return "".join(tile(t, 40 + i * (w + gap), y, w, 116, *it, highlight=(i == 0)) for i, it in enumerate(items))


def research_card(t, r):
    venues = "  ·  ".join(v.upper() for v in r["venues"])
    body = (text(40, 42, f"GOOGLE SCHOLAR · UPDATED {r['updated'].upper()}", "m", 10.5, t["faint"], 400, spacing=1.2)
            + tiles(t, 62, [
                (r["papers"], "Peer-reviewed papers", f"{r['published']} published · {r['accepted']} accepted", "doc"),
                (r["under_review"], "Under review", "manuscripts in submission", "hourglass"),
                (r["citations"], "Citations", "Google Scholar", "quote"),
                (r["h_index"], "h-index", f"i10-index {r['i10_index']}", "chart"),
            ])
            + text(40, 214, "SELECTED VENUES", "m", 10, t["gold"], 700, spacing=1.5)
            + text(170, 214, venues, "m", 10, t["muted"], 400, spacing=0.3))
    title = (f"Research at a glance: {r['papers']} peer-reviewed papers ({r['published']} published, "
             f"{r['accepted']} accepted), {r['under_review']} under review, {r['citations']} citations, "
             f"h-index {r['h_index']}.")
    return svg(W, 240, t, body, title)


# ---------------------------------------------------------------- now
def now_card(t, n):
    body = label(32, 40, "Currently", t) + label(478, 40, "Recent milestones", t)
    # Left: current role panel.
    y = 196
    work = ""
    for item in n["work"]:
        work += icon_box(t, 48, y, 34, item["icon"]) + text(96, y + 14, item["title"], "i", 15, t["ink"], 600)
        lines = wrap(item["text"], 326, "i", 13)
        work += "".join(text(96, y + 35 + i * 18, ln, "i", 13, t["muted"]) for i, ln in enumerate(lines))
        y += 35 + len(lines) * 18 + 14
    panel_bottom = y + 6
    body += (f'<rect x="24" y="56" width="424" height="{panel_bottom - 56}" rx="14" fill="{t["tile"]}" stroke="{t["line"]}"/>'
             f'<rect x="24" y="72" width="3" height="{panel_bottom - 88}" rx="1.5" fill="{t["accent"]}"/>'
             + icon_box(t, 48, 80, 52, "briefcase")
             + text(116, 104, n["role"], "d", 30, t["ink"], 600)
             + text(116, 127, n["org"], "i", 14, t["muted"], 500)
             + f'<circle cx="52" cy="156" r="3.5" fill="{t["accent"]}" class="pulse"/>'
             + text(64, 160, n["since"].upper(), "m", 10.5, t["faint"], 500, spacing=1.2)
             + f'<line x1="48" y1="178" x2="424" y2="178" stroke="{t["line"]}"/>' + work)
    # Right: timeline; milestone titles wrap, so each row is as tall as its text.
    ms, y, lx, tl = n["milestones"], 62, 496, ""
    centres = []
    for m in ms:
        centres.append(y + 16)
        tl += (f'<circle cx="{lx}" cy="{y + 16}" r="15" fill="{t["card"]}" stroke="{t["accent"]}" stroke-opacity="0.55"/>'
               + icon(m["icon"], lx - 8, y + 8, 16, t["gold"])
               + text(524, y + 10, m["date"].upper(), "m", 10, t["gold"], 700, spacing=1.4))
        ty = y + 29
        for ln in wrap(m["title"], W - 28 - 524, "i", 14, 600):
            tl += text(524, ty, ln, "i", 14, t["ink"], 600)
            ty += 19
        if m.get("text"):
            tl += text(524, ty - 1, m["text"], "i", 12.5, t["muted"])
            ty += 18
        y = ty + 12
    body += f'<line x1="{lx}" y1="{centres[0]}" x2="{lx}" y2="{centres[-1]}" stroke="{t["line"]}" stroke-width="2"/>' + tl
    h = max(panel_bottom, y - 12) + 24
    # Stretch the role panel to the timeline's height.
    body = body.replace(f'height="{panel_bottom - 56}" rx="14"', f'height="{h - 24 - 56}" rx="14"', 1)
    body = body.replace(f'height="{panel_bottom - 88}" rx="1.5"', f'height="{h - 24 - 88}" rx="1.5"', 1)
    css = ".pulse{animation:pulse 2.4s ease-in-out infinite}@keyframes pulse{0%,100%{opacity:.35}50%{opacity:1}}"
    title = (f"Now: {n['role']}, {n['org']} ({n['since']}). " + " ".join(f"{w['title']}: {w['text']}" for w in n["work"])
             + " Recent: " + "; ".join(f"{m['date']}, {m['title']}" for m in ms) + ".")
    return svg(W, h, t, body, title, css)


# ---------------------------------------------------------------- publications
PUB_W, ME = 440, "A. Akarma"


def author_lines(s, width):
    """Wrap an author list between names, never inside one."""
    lines, cur = [], ""
    for name in s.split(", "):
        cand = f"{cur}, {name}" if cur else name
        if cur and measure(cand + ",", "i", 12.5) > width:
            lines.append(cur + ",")
            cur = name
        else:
            cur = cand
    return lines + [cur]


def pub_layout(t, p):
    """Card body above the footer, and the y where it ends."""
    tw, x = PUB_W - 48, 80
    body = icon_box(t, 24, 24, 44, p["icon"])
    for lbl, style in ((p["venue"], "solid"), (p["status"], "muted")):
        el, w = pill(t, x, 35, lbl, style)
        body += el
        x += w + 8
    y = 104
    for ln in wrap(p["title"], tw, "d", 22, 600):
        body += text(24, y, ln, "d", 22, t["ink"], 600)
        y += 26
    for ln in author_lines(p["authors"], tw):
        ln = escape(ln).replace(ME, f'<tspan font-weight="700" fill="{t["gold"]}">{ME}</tspan>')
        body += text(24, y + 2, ln, "i", 12.5, t["faint"], raw=True)
        y += 18
    y += 10
    for ln in wrap(p["why"], tw, "i", 13.5):
        body += text(24, y, ln, "i", 13.5, t["muted"])
        y += 19
    return body, y


def pub_card(t, p, h):
    """h is shared by every paper so cards in the two-column grid line up."""
    body, _ = pub_layout(t, p)
    fy = h - 52
    body += f'<line x1="24" y1="{fy}" x2="{PUB_W - 24}" y2="{fy}" stroke="{t["line"]}"/>'
    x = 24
    flags = ([("First author", "outline", None)] if p.get("first_author") else []) + \
            ([(p["award"], "outline", "award")] if p.get("award") else [])
    for lbl, style, ico in flags:
        el, w = pill(t, x, fy + 15, lbl, style, ico)
        body += el
        x += w + 8
    body += (text(PUB_W - 46, fy + 30, p["link_label"].upper(), "m", 10.5, t["gold"], 700, "end", 1.4)
             + icon("arrow", PUB_W - 41, fy + 18, 16, t["gold"], 2))
    return svg(PUB_W, h, t, body, f"{p['title']}. {p['authors']}. {p['venue']}, {p['status']}. {p['why']}")


# ---------------------------------------------------------------- link buttons
BUTTONS = [("website", "globe", "aliakarma.codes"), ("scholar", "scholar", "Google Scholar"),
           ("linkedin", "linkedin", "LinkedIn"), ("orcid", "orcid", "ORCID"), ("cv", "cv", "CV")]


def button(t, ico, label):
    lbl = label.upper()
    w = round(measure(lbl, "m", 11.5, 700, 1.4) + 66)
    body = (f'<rect x="4" y="4" width="{w - 8}" height="36" rx="18" fill="{t["tile"]}" stroke="{t["accent"]}" stroke-opacity="0.55"/>'
            + icon(ico, 18, 12, 20, t["gold"], 1.8)
            + text(46, 26.5, lbl, "m", 11.5, t["ink"], 700, spacing=1.4))
    doc = svg(w, 44, t, body, label)
    # A bare button: no card frame behind it.
    return re.sub(r'<rect x="0.5" y="0.5"[^>]*/>', "", doc, count=1)


# ---------------------------------------------------------------- featured systems
def project_card(t, p):
    w = 440
    tag, _ = pill(t, 84, 37, p["tag"], "outline")
    body = (icon_box(t, 24, 24, 48, p["icon"]) + tag
            + icon("arrow", w - 46, 30, 20, t["faint"], 2)
            + text(24, 116, p["name"], "d", 31, t["ink"], 600))
    for i, ln in enumerate(wrap(p["text"], w - 48, "i", 14.5)[:3]):
        body += text(24, 146 + i * 21, ln, "i", 14.5, t["muted"])
    body += (f'<line x1="24" y1="214" x2="{w - 24}" y2="214" stroke="{t["line"]}"/>'
             + text(24, 254, p["metric"], "d", 32, t["gold"], 700)
             + text(24, 277, p["caption"].upper(), "m", 9.5, t["faint"], 500, spacing=0.8)
             + text(w - 24, 252, p["venue"].upper(), "m", 10, t["muted"], 600, "end", 1.2))
    return svg(w, 300, t, body, f"{p['name']} ({p['tag']}): {p['text']} {p['metric']} {p['caption']}. {p['venue']}.")


# ---------------------------------------------------------------- toolkit
def toolkit_card(t, groups):
    x_chips, right, y = 280, W - 32, 32
    body = ""
    for gi, g in enumerate(groups):
        if gi:
            body += f'<line x1="32" y1="{y - 9}" x2="{right}" y2="{y - 9}" stroke="{t["line"]}" stroke-dasharray="2 4"/>'
        body += icon_box(t, 32, y, 34, g["icon"]) + text(80, y + 22, g["group"], "i", 15, t["ink"], 600)
        x, row_y = x_chips, y + 4
        for item in g["items"]:
            w = measure(item, "i", 13, 500) + 24
            if x + w > right:
                x, row_y = x_chips, row_y + 34
            body += (f'<rect x="{x:.1f}" y="{row_y}" width="{w:.1f}" height="26" rx="13" fill="{t["tile"]}" stroke="{t["line"]}"/>'
                     + text(x + 12, row_y + 17.5, item, "i", 13, t["muted"], 500))
            x += w + 8
        y = max(y + 34, row_y + 26) + 18
    title = "Toolkit: " + "; ".join(f"{g['group']}: {', '.join(g['items'])}" for g in groups) + "."
    return svg(W, y + 12, t, body, title)


# ---------------------------------------------------------------- contact
def contact_card(t, c):
    btn_w = measure(c["email"], "m", 13, 700) + 66
    bx = W - 32 - btn_w
    body = (icon_box(t, 32, 36, 56, "mail")
            + text(108, 68, c["title"], "d", 30, t["ink"], 600))
    for i, ln in enumerate(wrap(c["text"], bx - 140, "i", 14)):
        body += text(108, 94 + i * 20, ln, "i", 14, t["muted"])
    body += (f'<rect x="{bx:.1f}" y="52" width="{btn_w:.1f}" height="44" rx="22" fill="{t["accent"]}"/>'
             + icon("mail", bx + 20, 64, 20, t["on_gold"], 2)
             + text(bx + 48, 79, c["email"], "m", 13, t["on_gold"], 700))
    return svg(W, 150, t, body, f"{c['title']}. {c['text']} Email {c['email']}.")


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
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{cell}" height="{cell}" rx="5" fill="{t["heat"][l]}"/>')
        if n:
            ink = t["on_gold"] if l >= 3 else t["muted"]
            out.append(text(x + cell / 2, y + 14.5, n if n < 100 else "99+", "m", 8.5 if n < 10 else 7.5,
                            ink, 600, "middle"))
    for row, name in ((1, "MON"), (3, "WED"), (5, "FRI")):
        out.append(text(x0 - 10, y0 + row * (cell + gap) + 15, name, "m", 9, t["faint"], 400, "end"))
    lx = x0 + grid_w
    ly = y0 + 7 * (cell + gap) + 18
    legend = "".join(f'<rect x="{lx - 132 + i * 16:.1f}" y="{ly - 10:.1f}" width="12" height="12" rx="3" fill="{c}"/>'
                     for i, c in enumerate(t["heat"]))
    legend += (text(lx - 140, ly, "less", "m", 10, t["faint"], 400, "end")
               + text(lx, ly, "more", "m", 10, t["faint"], 400, "end"))
    recent_total = sum(n for _, n in recent)
    stamp = f"{today.day} {calendar.month_abbr[today.month]} {today.year}"
    body = (text(40, 42, f"REDRAWN NIGHTLY · {stamp.upper()}", "m", 10.5, t["faint"], 400, spacing=1.2)
            + tiles(t, 62, [
                (f"{total:,}", "Contributions", "in the last year", "commit"),
                (f"{bm_n:,}", "Most productive month", f"{calendar.month_name[bm]} {by}", "calendar"),
                (f"{bd_n:,}", "Best single day", f"{bd.day} {calendar.month_abbr[bd.month]} {bd.year}", "bolt"),
            ])
            + text(x0 - 40, 234, f'<tspan fill="{t["gold"]}">{recent_total:,}</tspan> contributions in the last 6 months',
                   "d", 24, t["ink"], 600, raw=True)
            + "".join(out) + legend
            + text(x0 - 40, ly, "CONTRIBUTIONS PER DAY", "m", 10, t["faint"], 400, spacing=1))
    title = (f"On GitHub: {total:,} contributions in the last year; best month {calendar.month_name[bm]} {by} "
             f"({bm_n:,}); best day {bd.isoformat()} ({bd_n:,}).")
    return svg(W, int(ly + 30), t, body, title)


# ---------------------------------------------------------------- hero banner
HERO_LINES = [  # the rotating hero lines from the portfolio (data/profile.js heroLines)
    "Verifying agentic AI systems.",
    "Securing autonomous AI pipelines.",
    "Building accountable multi-agent systems.",
    "Testing AI against its requirements.",
]
CX, CY = 752, 158
HERO_CSS = f"""
.spin{{transform-origin:{CX}px {CY}px;animation:spin 60s linear infinite}}
.orbit{{transform-origin:{CX}px {CY}px;animation:spin 14s linear infinite}}
.pulse{{animation:pulse 3.2s ease-in-out infinite}}
.p2{{animation-delay:1.06s}}.p3{{animation-delay:2.13s}}
.blink{{animation:blink 1s steps(1) infinite}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
@keyframes pulse{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.spin,.orbit,.pulse,.blink{{animation:none}}}}
"""


def typed_lines(t, x, y, size):
    """Each line types in left to right, holds, then gives way to the next (SMIL, loops)."""
    period, n = 3.6 * len(HERO_LINES), len(HERO_LINES)
    defs, body = "", ""
    for i, ln in enumerate(HERO_LINES):
        s = i / n
        keys = [0, s, s + 0.11, s + 0.235, s + 0.24, 1]
        if i == 0:
            keys = keys[1:]
        kt = ";".join(f"{k:.4f}" for k in keys)
        full = measure(ln, "d", size, 700) + 4

        def vals(a, b):
            v = [a, a, b, b, a, a]
            return ";".join(f"{x:.1f}" for x in (v[1:] if i == 0 else v))
        defs += (f'<clipPath id="type{i}"><rect x="{x}" y="{y - size}" height="{size * 1.5}" width="0">'
                 f'<animate attributeName="width" values="{vals(0, full)}" keyTimes="{kt}" dur="{period}s" '
                 f'repeatCount="indefinite"/></rect></clipPath>')
        body += (f'<g clip-path="url(#type{i})">' + text(x, y, ln, "d", size, t["ink"], 700) + "</g>"
                 f'<rect y="{y - size * 0.78:.1f}" width="2.5" height="{size * 0.95:.1f}" fill="{t["accent"]}" x="{x}">'
                 # shortcut: 0.975 corrects the bold estimate in measure(); refit if the hero font changes
                 f'<animate attributeName="x" values="{vals(x, x + full * 0.975)}" keyTimes="{kt}" dur="{period}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="{vals(0, 1)}" keyTimes="{kt}" dur="{period}s" '
                 f'repeatCount="indefinite" calcMode="discrete"/></rect>')
    return defs, body


def hero(t):
    stops = "".join(f'<stop offset="{i / 4}" stop-color="{c}"/>' for i, c in enumerate(t["shimmer"]))
    grid = (f'<pattern id="g" width="24" height="24" patternUnits="userSpaceOnUse">'
            f'<path d="M24 0H0V24" fill="none" stroke="{t["line"]}" stroke-width="1"/></pattern>'
            f'<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="0.45" stop-color="#fff" stop-opacity="0.9"/><stop offset="1" stop-color="#fff" stop-opacity="1"/>'
            f'</linearGradient><mask id="m"><rect x="0" y="0" width="{W}" height="316" fill="url(#fade)"/></mask>'
            # Portfolio .gold-shimmer: a repeating gold gradient sliding left to right every 3 s.
            f'<linearGradient id="shimmer" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="520" y2="0" spreadMethod="repeat">'
            f'{stops}<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="520 0" '
            f'dur="3s" repeatCount="indefinite"/></linearGradient>')
    tdefs, typed = typed_lines(t, 48, 208, 24)
    defs = f"<defs>{grid}{tdefs}</defs>"
    body = f'<rect x="1" y="1" width="{W - 2}" height="314" rx="18" fill="url(#g)" mask="url(#m)" opacity="0.55"/>'
    body += (f'<circle cx="52" cy="50" r="4" fill="{t["gold"]}" class="pulse"/>'
             + text(66, 54, "RESEARCHER PROFILE  /  AI V&V LAB · KFUPM", "m", 11, t["faint"], 400, spacing=1.6)
             + text(44, 142, 'Ali <tspan fill="url(#shimmer)">Akarma</tspan>', "d", 84, t["ink"], 600, spacing=-1, raw=True)
             + f'<rect x="48" y="162" width="132" height="3" rx="1.5" fill="url(#shimmer)"/>'
             + typed)
    x = 48
    for i, lbl in enumerate(("AI V&V", "SECURE AI", "ACCOUNTABLE AUTONOMY")):
        el, w = pill(t, x, 236, lbl, "outline" if i == 0 else "muted")
        body += el
        x += w + 10
    body += text(48, 292, "MADINAH, SAUDI ARABIA  ·  ALIAKARMA.CODES", "m", 10, t["faint"], 400, spacing=1.6)

    ticks = "".join(f'<line x1="{CX}" y1="{CY - 126}" x2="{CX}" y2="{CY - (120 if i % 3 else 116)}" '
                    f'stroke="{t["faint"]}" stroke-width="1" transform="rotate({i * 10} {CX} {CY})"/>'
                    for i in range(36))
    nodes = ""
    for i, (ang, lbl, anchor, dx, dy) in enumerate(((-90, "VERIFY", "middle", 0, -18),
                                                     (30, "SECURE", "start", 16, 4),
                                                     (150, "GOVERN", "end", -16, 4))):
        nx, ny = CX + 80 * math.cos(math.radians(ang)), CY + 80 * math.sin(math.radians(ang))
        nodes += (f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="9" fill="{t["card"]}" stroke="{t["gold"]}" stroke-width="1.5"/>'
                  f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="4" fill="{t["gold"]}" class="pulse p{i + 1}"/>'
                  + text(nx + dx, ny + dy, lbl, "m", 10, t["muted"], 500, anchor, 1.6))
    body += (f'<g class="spin">{ticks}</g>'
             f'<circle cx="{CX}" cy="{CY}" r="112" fill="none" stroke="{t["line"]}" stroke-width="1"/>'
             f'<circle cx="{CX}" cy="{CY}" r="80" fill="none" stroke="{t["gold"]}" stroke-opacity="0.45" '
             f'stroke-width="1" stroke-dasharray="2 6"/>'
             f'<circle cx="{CX}" cy="{CY}" r="46" fill="none" stroke="{t["line"]}" stroke-width="1"/>'
             f'<g class="orbit"><circle cx="{CX}" cy="{CY - 112}" r="4.5" fill="{t["accent"]}"/>'
             f'<circle cx="{CX}" cy="{CY - 112}" r="10" fill="{t["accent"]}" opacity="0.18"/></g>'
             f'<circle cx="{CX}" cy="{CY}" r="30" fill="{t["accent"]}"/>'
             + text(CX, CY + 12, "A", "d", 36, t["on_gold"], 700, "middle")
             + nodes)
    return svg(W, 316, t, body, "Ali Akarma: AI researcher. " + " ".join(HERO_LINES)
               + " AI V&V, Secure AI, Accountable Autonomy.", HERO_CSS, defs)


# ---------------------------------------------------------------- one file, both themes
def themed(light, dark):
    """Merge a card's two renders into one SVG that switches theme itself, so it can sit inside a
    plain <a><img> (GitHub breaks <a><picture>). The image follows the page's color-scheme where the
    browser passes it to SVG images, else the OS setting. Cards with <defs> ids (the hero) can't merge."""
    head, rest = light.split("<style>", 1)
    style, l_body = rest.split("</style>", 1)
    d_body = dark.split("</style>", 1)[1]
    css = ".th-d{display:none}@media (prefers-color-scheme:dark){.th-l{display:none}.th-d{display:inline}}"
    return (f"{head}<style>{style}{css}</style>"
            f'<g class="th-l">{l_body[:-6]}</g><g class="th-d">{d_body[:-6]}</g></svg>')


# ---------------------------------------------------------------- main
def render_all(out, days, today):
    data = json.loads((ROOT / "data" / "profile.json").read_text(encoding="utf-8"))
    docs = {name: _render_theme(out, data, name, t, days, today) for name, t in THEMES.items()}
    for key, light in docs["light"].items():
        (out / f"{key}.svg").write_text(themed(light, docs["dark"][key]), encoding="utf-8")


def _render_theme(out, data, name, t, days, today):
    cards = {"research": research_card(t, data["research"]), "now": now_card(t, data["now"]),
             "github": github_card(t, days, today), "contact": contact_card(t, data["contact"]),
             "toolkit": toolkit_card(t, data["toolkit"])}
    pub_h = max(pub_layout(t, p)[1] for p in data["publications"]) + 66
    cards.update({f"pub-{p['id']}": pub_card(t, p, pub_h) for p in data["publications"]})
    cards.update({f"project-{p['id']}": project_card(t, p) for p in data["projects"]})
    for key, doc in cards.items():
        (out / f"{key}-{name}.svg").write_text(doc, encoding="utf-8")
    return cards


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    out = Path(argv[0])
    out.mkdir(parents=True, exist_ok=True)
    if "--hero" in argv:
        for name, t in THEMES.items():
            (out / f"hero-{name}.svg").write_text(hero(t), encoding="utf-8")
        for key, ico, lbl in BUTTONS:
            (out / f"btn-{key}.svg").write_text(
                themed(button(THEMES["light"], ico, lbl), button(THEMES["dark"], ico, lbl)), encoding="utf-8")
        return
    today = dt.date.today()
    if "--demo" in argv:
        days = demo_days(today)
    else:
        token = os.environ.get("GITHUB_TOKEN") or sys.exit("GITHUB_TOKEN is not set (use --demo for a preview)")
        days = fetch_days(token)
    render_all(out, days, today)


if __name__ == "__main__":
    main(sys.argv[1:])
