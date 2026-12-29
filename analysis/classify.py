"""위성 화재 탐지점마다 시군구, 주변 토지, 되풀이 여부를 붙인다.

쓰는 법: python analysis/classify.py work
work/firms/*.csv (NASA FIRMS 나라별 연간 자료)와 work/adm.geojson 이 있어야 한다.
토지피복은 ESA WorldCover 2021을 인터넷에서 읽어 work/lc_*.npy 에 둔다.
"""
import glob, json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, rasterio, shapely
from rasterio.enums import Resampling

URL = ("/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
       "ESA_WorldCover_10m_2021_v200_{}_Map.tif")
TILES = {"N33E123": (33, 123), "N33E126": (33, 126), "N33E129": (33, 129),
         "N36E123": (36, 123), "N36E126": (36, 126), "N36E129": (36, 129)}
SIZE = 9000          # 3도를 9000칸으로 줄여 읽는다 (한 칸 약 30~37 m)
HALF = 6             # 탐지점 둘레 13x13칸 (약 400 m), VIIRS 한 칸과 비슷한 크기

def tile(work, name):
    path = f"{work}/lc_{name}.npy"
    if not os.path.exists(path):
        with rasterio.open(URL.format(name)) as src:
            a = src.read(1, out_shape=(SIZE, SIZE), resampling=Resampling.nearest)
        np.save(path, a)
    return np.load(path)

def main(work):
    frames = []
    for f in sorted(glob.glob(f"{work}/firms/*.csv")):
        d = pd.read_csv(f, dtype={"acq_time": str, "confidence": str})
        d["sat"] = "snpp" if "snpp" in os.path.basename(f) else "jpss1"
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    lat, lon = d.latitude.to_numpy(), d.longitude.to_numpy()

    feats = json.load(open(f"{work}/adm.geojson", encoding="utf-8"))["features"]
    geoms = shapely.make_valid(shapely.from_geojson([json.dumps(f["geometry"]) for f in feats]))
    pt, poly = shapely.STRtree(geoms).query(shapely.points(lon, lat), predicate="intersects")
    owner = np.full(len(d), -1); owner[pt] = poly
    d["sgg"] = ["" if i < 0 else feats[i]["properties"]["sgg"] for i in owner]
    d["sido"] = ["" if i < 0 else feats[i]["properties"]["sidonm"] for i in owner]
    d["name"] = ["" if i < 0 else feats[i]["properties"]["sggnm"] for i in owner]

    for k in ("crop", "tree", "built", "grass", "water"):
        d[k] = np.nan
    codes = {"crop": 40, "tree": 10, "built": 50, "grass": 30, "water": 80}
    with ThreadPoolExecutor(3) as ex:
        grids = dict(zip(TILES, ex.map(lambda n: tile(work, n), TILES)))
    off = np.arange(-HALF, HALF + 1)
    for n, (la, lo) in TILES.items():
        at = np.flatnonzero((lat >= la) & (lat < la + 3) & (lon >= lo) & (lon < lo + 3))
        if not len(at):
            continue
        r = ((la + 3 - lat[at]) / 3 * SIZE).astype(int)[:, None, None] + off[None, :, None]
        c = ((lon[at] - lo) / 3 * SIZE).astype(int)[:, None, None] + off[None, None, :]
        box = grids[n][r.clip(0, SIZE - 1), c.clip(0, SIZE - 1)]
        for k, v in codes.items():
            d.loc[at, k] = (box == v).mean(axis=(1, 2)).round(3)
    d.to_pickle(f"{work}/points.pkl")
    print(len(d), "점, 시군구 밖", int((owner < 0).sum()))

if __name__ == "__main__":
    main(sys.argv[1])
