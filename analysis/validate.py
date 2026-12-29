"""결과가 얼마나 믿을 만한지 숫자로 본다. 결과는 data/validation.json 에 쓴다.

쓰는 법: python analysis/validate.py work
"""
import glob, json, sys
import pandas as pd
from events import events
from build import base

YEARS = range(2012, 2026)

def yearly(e, months):
    return e[e.m.isin(months)].groupby("y").size().reindex(YEARS, fill_value=0)

def change(s):
    """2017~2021 평균과 2022~2025 평균"""
    return [round(float(s.loc[2017:2021].mean()), 1), round(float(s.loc[2022:2025].mean()), 1)]

def main(work):
    p = pd.read_pickle(f"{work}/points.pkl"); p["name"] = p["name"].map(base)
    out = {}
    one = events(p); june = yearly(one, [6]); spring = yearly(one, [2, 3, 4, 5])
    out["june"], out["spring"] = change(june), change(spring)

    # 1. 다른 센서(MODIS): 서남부 평야의 6월 낮 탐지
    m = pd.concat([pd.read_csv(f) for f in glob.glob(f"{work}/modis/*.csv")])
    m = m[(m.type == 0) & (m.daynight == "D") & (m.confidence >= 30) & m.latitude.between(34.2, 36.2)
          & m.longitude.between(126, 127.1)]
    m["y"], m["m"] = m.acq_date.str[:4].astype(int), m.acq_date.str[5:7].astype(int)
    out["modis_june"] = change(yearly(m, [6]))

    # 2. 구름과 관측 조건: 같은 6월 낮에 공장 같은 고정 열원은 얼마나 잡혔나
    q = p[(p.sgg != "") & (p.sat == "snpp") & (p.daynight == "D") & (p.type == 2)]
    q = q.assign(y=q.acq_date.str[:4].astype(int), m=q.acq_date.str[5:7].astype(int))
    out["fixed_june"] = change(yearly(q, [6]))

    # 3. 보리 재배면적과 견주기
    ha = pd.read_csv("data/barley.csv", index_col=0).iloc[:, 0]
    out["barley_corr"] = round(float(june.corr(ha.loc[2012:2025], method="spearman")), 2)
    out["june_per_1000ha"] = {str(y): round(float(june[y] / ha[y] * 1000), 2) for y in YEARS}

    # 4. 앞 네 해의 지역·달로 뒤 네 해를 맞힐 수 있나
    e = events(p, sats=("snpp", "jpss1")); e = e[e.y >= 2018]; e["k"] = e.sido + " " + e["name"]
    a, b = e[e.y <= 2021], e[e.y >= 2022]
    top = a.k.value_counts().index[:20]
    out["top20_share"] = round(float(b.k.isin(top).mean()), 3)
    big = a.k.value_counts(); big = big[big >= 10].index
    bb = b[b.k.isin(big)]
    own = {k: set(a[a.k == k].m.value_counts().index[:3]) for k in big}
    nation = set(a.m.value_counts().index[:3])
    out["areas_tested"], out["later_events"] = len(big), len(bb)
    out["own_months_hit"] = round(float(sum(r.m in own[r.k] for r in bb.itertuples()) / len(bb)), 3)
    out["nation_months_hit"] = round(float(bb.m.isin(nation).mean()), 3)

    # 5. 사진 판정
    c = pd.read_csv("data/photo_check.csv")
    out["photo"] = {g: {"불씨": [int(d.loc[d["위성 불씨"] == 1, "사진에서 탄 자국"].sum()), int((d["위성 불씨"] == 1).sum())],
                        "비교": [int(d.loc[d["위성 불씨"] == 0, "사진에서 탄 자국"].sum()), int((d["위성 불씨"] == 0).sum())]}
                    for g, d in c.groupby("묶음")}

    # 6. 직접 정한 기준을 바꾸면
    out["sensitivity"] = []
    for name, kw in (("농경지 30% 이상", {"crop": .3}), ("농경지 70% 이상", {"crop": .7}),
                     ("되풀이 기준 두 달", {"max_months": 2}), ("되풀이 제외 안 함", {"max_months": 12}),
                     ("산불 제외 안 함", {"wildfire": 10 ** 6})):
        x = events(p, **kw)
        out["sensitivity"].append([name, len(x), round(float((x.m == 6).mean()), 2), *change(yearly(x, [6]))])
    out["base"] = ["지금 기준", len(one), round(float((one.m == 6).mean()), 2), *out["june"]]
    json.dump(out, open("data/validation.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))

if __name__ == "__main__":
    main(sys.argv[1])
