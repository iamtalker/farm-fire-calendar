"""무작위로 뽑은 불씨와, 불씨가 없던 가까운 농경지를 섞어 전후 위성 사진을 만든다.

쓰는 법: python analysis/photo_check.py work <달들> <시작 해>
사진에는 번호만 적고, 답은 work/photo_<달>_key.csv 에 따로 둔다.
"""
import json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, pandas as pd, rasterio
from rasterio.enums import Resampling
from rasterio.warp import transform
from rasterio.windows import Window
from events import events
from scipy.spatial import cKDTree

API = "https://earth-search.aws.element84.com/v1/search"
SIDE = 1600  # m

def search(lat, lon, a, b):
    q = {"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [lon, lat]},
         "datetime": f"{a}T00:00:00Z/{b}T23:59:59Z", "query": {"eo:cloud_cover": {"lt": 70}}, "limit": 20}
    r = urllib.request.Request(API, json.dumps(q).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=40))["features"]

def read(item, key, lat, lon, n):
    with rasterio.open("/vsicurl/" + item["assets"][key]["href"]) as s:
        x, y = transform("EPSG:4326", s.crs, [lon], [lat])
        r, c = s.index(x[0], y[0]); h = SIDE / s.res[0]
        return s.read(1, window=Window(c - h / 2, r - h / 2, h, h), out_shape=(n, n), boundless=True,
                      fill_value=0, resampling=Resampling.nearest)

def picture(lat, lon, a, b, last):
    items = sorted(search(lat, lon, a, b), key=lambda i: i["properties"]["datetime"], reverse=last)
    for it in items:
        try:
            scl = read(it, "scl", lat, lon, 80)
            if np.isin(scl, [0, 1, 3, 8, 9, 10]).mean() > 0.15:
                continue
            rgb = [read(it, k, lat, lon, 160) for k in ("swir22", "nir", "red")]
            return it["properties"]["datetime"][:10], np.dstack(rgb).astype(float)
        except Exception as e:
            err = e
    return None

def main(work, months, start, n=16):
    p = pd.read_pickle(f"{work}/points.pkl"); e = events(p)
    e = e[e.m.isin(months) & (e.y >= start)]
    rng = np.random.default_rng(20261230)
    e = e.sample(min(3 * n, len(e)), random_state=20261230)
    crop = p[(p.crop >= 0.5) & (p.sgg != "")]
    allp = cKDTree(np.c_[p.longitude * 90.06, p.latitude * 110.95])
    jobs = []
    for _, r in e.iterrows():
        jobs.append((r.lat, r.lon, r.date, 1))
        # 비교 지점: 다른 해 다른 날 불씨가 있었던 농경지 중 5~30 km 떨어지고, 그날 앞뒤 20일 동안 2 km 안에 불씨가 없던 곳
        dist = np.hypot((crop.longitude - r.lon) * 90.06, (crop.latitude - r.lat) * 110.95)
        for i in rng.permutation(np.flatnonzero((dist > 5) & (dist < 30))):
            q = crop.iloc[i]
            near = p.iloc[allp.query_ball_point([q.longitude * 90.06, q.latitude * 110.95], 2)]
            if (abs((pd.to_datetime(near.acq_date) - pd.Timestamp(r.date)).dt.days) > 20).all():
                jobs.append((q.latitude, q.longitude, r.date, 0)); break
    def work_one(j):
        t = pd.Timestamp(j[2]); f = lambda k: str((t + pd.Timedelta(days=k)).date())
        after = picture(j[0], j[1], f(1), f(8), False)
        before = after and picture(j[0], j[1], f(-15), f(-1), True)
        return j, before, after
    with ThreadPoolExecutor(8) as ex:
        out = [o for o in ex.map(work_one, jobs) if o[1] and o[2]]
    pick = [o for o in out if o[0][3]][:n] + [o for o in out if not o[0][3]][:n]
    pick = [pick[i] for i in rng.permutation(len(pick))]
    tag = months[0]
    pd.DataFrame([(i + 1, *o[0], o[1][0], o[2][0]) for i, o in enumerate(pick)],
                 columns="no lat lon date fire before after".split()).to_csv(f"{work}/photo_{tag}_key.csv", index=False)
    for part in range(0, len(pick), 16):
        fig, ax = plt.subplots(4, 8, figsize=(20, 10.6))
        for a in ax.flat: a.axis("off")
        for k, o in enumerate(pick[part:part + 16]):
            for s, (day, im) in enumerate((o[1], o[2])):
                a = ax.flat[2 * k + s]; a.imshow((im / 4500).clip(0, 1) ** 0.8); a.plot(80, 80, "c+", ms=8)
                a.set_title(f"{part + k + 1} {'before' if s == 0 else 'after'}", fontsize=11)
        fig.tight_layout(); fig.savefig(f"{work}/photo_{tag}_{part // 16}.png", dpi=75); plt.close(fig)
    print(len(jobs), "곳 중 전후가 맑은 곳", len(out), "고른 곳", len(pick))

if __name__ == "__main__":
    main(sys.argv[1], [int(x) for x in sys.argv[2].split(",")], int(sys.argv[3]))
