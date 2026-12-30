"""규칙과 공개 자료를 확인한다. 실행: python -m unittest discover test"""
import csv, json, os, re, sys, unittest
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/analysis")
from build import base
from events import events


def load(f):
    with open(f"{ROOT}/data/{f}", encoding="utf-8-sig") as h:
        return list(csv.DictReader(h)) if f.endswith("csv") else json.load(h)


def points(*rows):
    """(위도, 경도, 날짜, 바꿀 값) 으로 탐지점 표를 만든다."""
    d = dict(sat="snpp", type=0, daynight="D", confidence="n", crop=.9, tree=0., sgg="1", sido="가", name="나", frp=1.)
    return pd.DataFrame([{**d, "latitude": a, "longitude": o, "acq_date": t, **k} for a, o, t, k in rows])


class Rules(unittest.TestCase):
    def test_same_day_same_place_is_one(self):
        p = points((36, 127, "2020-06-01", {}), (36.005, 127, "2020-06-01", {}),
                   (36.05, 127, "2020-06-01", {}), (36, 127, "2020-06-02", {}))
        self.assertEqual(len(events(p)), 3)

    def test_what_is_left_out(self):
        for k in ({"type": 2}, {"daynight": "N"}, {"confidence": "l"}, {"crop": .4}, {"sgg": ""}, {"sat": "jpss1"}):
            p = points((36, 127, "2020-06-01", {}), (35, 127, "2020-06-01", k))
            self.assertEqual(len(events(p)), 1, k)

    def test_places_burning_all_year_are_left_out(self):
        p = points(*[(36, 127, f"20{10 + m}-{m:02}-01", {}) for m in (1, 4, 7, 10)], (35, 127, "2020-06-01", {}))
        self.assertEqual(len(events(p)), 1)
        self.assertEqual(len(events(p.iloc[1:])), 4)   # 세 달까지는 남긴다

    def test_wildfire_is_left_out(self):
        forest = [(36 + i / 200, 127, "2020-03-01", {"crop": 0., "tree": .9}) for i in range(5)]
        self.assertEqual(len(events(points((36, 127.01, "2020-03-01", {}), (35, 127, "2020-03-01", {}), *forest))), 1)
        self.assertEqual(len(events(points((36, 127.01, "2020-03-01", {}), *forest[:4]))), 1)

    def test_city_districts(self):
        self.assertEqual([base(n) for n in ("전주시덕진구", "김제시", "광산구", "해남군")], ["전주시", "김제시", "광산구", "해남군"])


class Published(unittest.TestCase):
    def test_files_agree(self):
        cal, rows, ev = load("calendar.json"), load("calendar.csv"), load("events.csv")
        self.assertEqual(len(cal["areas"]), len(rows))
        self.assertEqual(sum(sum(a["months"]) for a in cal["areas"]), len(ev))
        for a, r in zip(cal["areas"], rows):
            self.assertEqual((a["name"], sum(a["months"])), (r["시군구"], int(r["2018-2025 합계"])))
            self.assertTrue(all(x <= y for x, y in zip(a["recent"], a["months"])))
        june = {a["name"]: a["months"][5] for a in cal["areas"]}
        self.assertEqual(june["김제시"], sum(e["시군구"] == "김제시" and e["날짜"][5:7] == "06" for e in ev))

    def test_text_matches_numbers(self):
        v = load("validation.json"); y = load("calendar.json")["years"]
        j = [y[str(k)][5] for k in range(2012, 2026)]
        self.assertEqual(v["june"], [round(sum(j[5:10]) / 5, 1), round(sum(j[10:]) / 4, 1)])
        ph = v["photo"]
        for f in ("index.html", "README.md"):
            t = open(f"{ROOT}/{f}", encoding="utf-8").read()
            for s in (f"59%", f"53%", "16곳 중 8곳", "16곳 중 5곳", "13곳 중 2곳", "16곳 중 2곳", "41%"):
                self.assertIn(s, t, f)
        self.assertEqual((round(v["top20_share"] * 100), round(v["own_months_hit"] * 100), round(v["nation_months_hit"] * 100)), (59, 59, 53))
        self.assertEqual((ph["6월"], ph["2~3월"]), ({"불씨": [8, 16], "비교": [2, 13]}, {"불씨": [5, 16], "비교": [2, 16]}))
        self.assertEqual(round((1 - v["fixed_june"][1] / v["fixed_june"][0]) * 100), 41)

    def test_clear_days(self):
        r = load("june_clear.csv"); k = list(r[0])
        rate = lambda a, b: sum(int(x[k[3]]) for x in r if a <= int(x["해"]) <= b) / sum(int(x[k[2]]) for x in r if a <= int(x["해"]) <= b)
        self.assertEqual([f"{rate(*p):.2f}" for p in ((2012, 2016), (2017, 2021), (2022, 2025))], ["0.50", "1.18", "0.40"])
        for f in ("index.html", "README.md", "docs/방법.md"):
            t = open(f"{ROOT}/{f}", encoding="utf-8").read()
            for s in ("0.50", "1.18", "0.40"):
                self.assertIn(s, t, f)

    def test_photo_table(self):
        c = load("photo_check.csv")
        for r in c:
            self.assertLess(r["앞 사진"], r["불씨 날짜"]); self.assertGreater(r["뒤 사진"], r["불씨 날짜"])


if __name__ == "__main__":
    unittest.main()
