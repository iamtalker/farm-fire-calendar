"""시군별 불씨 달력과 해마다의 수, 지도 모양을 만든다.

쓰는 법: python analysis/build.py work   (classify.py 다음에 실행)
"""
import json, re, sys
import pandas as pd, shapely
from events import events

FIRST = 2018  # 두 위성이 모두 있는 첫 해

def base(name):
    """'전주시덕진구'처럼 시 안의 구는 시 이름으로 묶는다."""
    m = re.match(r"(.+시)(.+구)$", name)
    return m.group(1) if m else name

def main(work):
    p = pd.read_pickle(f"{work}/points.pkl")
    p["name"] = p["name"].map(base)
    both = events(p, sats=("snpp", "jpss1"))
    both = both[both.y >= FIRST]
    one = events(p, sats=("snpp",))

    feats = json.load(open(f"{work}/adm.geojson", encoding="utf-8"))["features"]
    area = {}
    for f in feats:
        q = f["properties"]
        area.setdefault((q["sidonm"], base(q["sggnm"])), []).append(json.dumps(f["geometry"]))
    shapes = {}
    for k, g in area.items():
        u = shapely.union_all(shapely.make_valid(shapely.from_geojson(g)))
        u = u.simplify(0.008)
        parts = [a for a in getattr(u, "geoms", [u]) if a.geom_type == "Polygon"]
        big = max(a.area for a in parts)
        shapes[k] = [[[round(x, 3), round(y, 3)] for x, y in a.exterior.coords]
                     for a in parts if a.area >= big * 0.03]
    rows = []
    for k in sorted(shapes):
        e = both[(both.sido == k[0]) & (both.name == k[1])]
        m = [int((e.m == i).sum()) for i in range(1, 13)]
        late = [int(((e.m == i) & (e.y >= 2022)).sum()) for i in range(1, 13)]
        rows.append({"sido": k[0], "name": k[1], "months": m, "recent": late, "shape": shapes[k]})
    years = {str(y): [int(((one.y == y) & (one.m == i)).sum()) for i in range(1, 13)] for y in range(2012, 2026)}
    json.dump({"first": FIRST, "last": 2025, "areas": rows, "years": years},
              open("data/calendar.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    t = pd.DataFrame([[r["sido"], r["name"], *r["months"], sum(r["months"]), sum(r["recent"])] for r in rows],
                     columns=["시도", "시군구", *[f"{i}월" for i in range(1, 13)], "2018-2025 합계", "2022-2025 합계"])
    t.to_csv("data/calendar.csv", index=False, encoding="utf-8-sig")
    both[["date", "sido", "name"]].rename(
        columns={"date": "날짜", "sido": "시도", "name": "시군구"}).sort_values("날짜").to_csv(
        "data/events.csv", index=False, encoding="utf-8-sig")
    print(len(both), "건,", len(rows), "시군구,", (t["2018-2025 합계"] >= 10).sum(), "곳이 10건 이상")
    print(t.sort_values("2018-2025 합계", ascending=False).head(15).to_string(index=False))

if __name__ == "__main__":
    main(sys.argv[1])
