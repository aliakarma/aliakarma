"""Self-check for render.py: python scripts/test_render.py"""
import datetime as dt
import xml.dom.minidom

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

# Every card must be well-formed XML, or GitHub shows a broken image.
today = D(2026, 12, 8)
research = {"papers": 1, "published": 1, "accepted": 0, "under_review": 0, "citations": 0,
            "h_index": 0, "i10_index": 0, "updated": "x", "venues": ["A & B"]}
for t in render.THEMES.values():
    for doc in (render.hero(t), render.research_card(t, research), render.github_card(t, render.demo_days(today), today)):
        xml.dom.minidom.parseString(doc)
print("ok")
