"""Self-check for render.py: python scripts/test_render.py"""
import datetime as dt
import tempfile
import xml.dom.minidom
from pathlib import Path

import render

D = dt.date
days = [(D(2026, 10, 31), 5), (D(2026, 11, 1), 3), (D(2026, 11, 2), 9), (D(2026, 11, 3), 0)]
total, ((y, m), month_n), (best_day, best_n) = render.stats(days)
assert total == 17
assert (y, m, month_n) == (2026, 11, 12)
assert (best_day, best_n) == (D(2026, 11, 2), 9)

assert render.levels([0, 0]) == [0, 0]
lv = render.levels([0, 1, 2, 3, 4, 50])
assert lv[0] == 0 and lv[-1] == 4 and all(0 <= l <= 4 for l in lv) and lv == sorted(lv)

lines = render.wrap("one two three four five six seven", 60, "i", 14)
assert len(lines) > 1 and " ".join(lines) == "one two three four five six seven"
assert all(render.measure(ln, "i", 14) <= 60 or " " not in ln for ln in lines)

# Every card must be well-formed XML, or GitHub shows a broken image.
today = D(2026, 12, 8)
with tempfile.TemporaryDirectory() as tmp:
    render.render_all(Path(tmp), render.demo_days(today), today)
    files = list(Path(tmp).glob("*.svg"))
    assert len(files) == 3 * (5 + 6 + 6), len(files)  # light, dark, and both in one
    for f in files:
        xml.dom.minidom.parse(str(f))
for t in render.THEMES.values():
    xml.dom.minidom.parseString(render.hero(t))
    for _, ico, lbl in render.BUTTONS:
        xml.dom.minidom.parseString(render.button(t, ico, lbl))
both = render.themed(render.button(render.THEMES["light"], "cv", "CV"), render.button(render.THEMES["dark"], "cv", "CV"))
xml.dom.minidom.parseString(both)
assert both.count("<style>") == 1 and 'class="th-l"' in both and 'class="th-d"' in both

# Author lists break between names, so the gold highlight never splits.
al = render.author_lines("A. Ahmad, A. Akarma, M. Arief, T. A. Syed, S. Jan, Q. Mastoi", 120)
assert len(al) > 1 and all(render.ME not in ln or ln.count(render.ME) == 1 for ln in al)
assert " ".join(al) == "A. Ahmad, A. Akarma, M. Arief, T. A. Syed, S. Jan, Q. Mastoi"
print("ok")
