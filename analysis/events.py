"""탐지점에서 농경지 불을 골라 '한 날, 한 곳'으로 묶는다.

규칙 (모두 직접 정한 값이다. 바꿨을 때의 차이는 validate.py 가 계산한다)
- NASA가 '식생 화재로 추정'(type 0)한 점 가운데 낮에 찍혔고 신뢰도가 낮음이 아닌 것
- 둘레 약 400 m의 농경지 비율이 절반 이상
- 700 m 안에서 네 가지 이상의 달에 되풀이된 곳은 공장·소각장으로 보고 뺀다
- 같은 날 3 km 안에 숲 탐지점이 5개 이상이면 산불이 번진 것으로 보고 뺀다
- 같은 날 1 km 안의 점은 한 건으로 센다
"""
import numpy as np, pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

def xy(d):
    return np.c_[d.longitude * 111.32 * np.cos(np.radians(36)), d.latitude * 110.95]

def group(d, km):
    """같은 날 km 안에서 이어지는 점들에 같은 번호를 준다."""
    if not len(d):
        return np.array([], int)
    day = pd.to_datetime(d.acq_date).astype("int64").rank(method="dense").to_numpy()
    p = cKDTree(np.c_[xy(d), day * 1000]).query_pairs(km, output_type="ndarray")
    n = len(d)
    return connected_components(coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), (n, n)))[1]

def farm_points(points, sats=("snpp",), crop=0.5, max_months=3, wildfire=5):
    d = points[(points.sgg != "") & (points.type == 0)].reset_index(drop=True)
    d["y"] = d.acq_date.str[:4].astype(int)
    d["m"] = d.acq_date.str[5:7].astype(int)
    pos, month = xy(d), d.m.to_numpy()
    use = np.flatnonzero(d.sat.isin(sats) & (d.daynight == "D") & (d.confidence != "l") & (d.crop >= crop))
    near = cKDTree(pos).query_ball_point(pos[use], 0.7)
    months = np.array([len(set(month[i])) for i in near])
    f = d.iloc[use[months <= max_months]]
    forest = d[d.tree >= 0.5]
    day = {k: cKDTree(xy(g)) for k, g in forest.groupby("acq_date")}
    keep = [k not in day or len(day[k].query_ball_point(p, 3)) < wildfire for k, p in zip(f.acq_date, xy(f))]
    return f[keep].reset_index(drop=True)

def events(points, **kw):
    f = farm_points(points, **kw)
    f["event"] = group(f, 1.0)
    return f.groupby("event").agg(date=("acq_date", "first"), y=("y", "first"), m=("m", "first"),
                                  lat=("latitude", "mean"), lon=("longitude", "mean"), sgg=("sgg", "first"),
                                  sido=("sido", "first"), name=("name", "first"), n=("y", "size"),
                                  frp=("frp", "sum"), crop=("crop", "mean")).reset_index(drop=True)
