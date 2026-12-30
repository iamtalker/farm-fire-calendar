"""6월 불씨가 준 것이 구름과 비 탓인지 본다. 서남부 평야의 맑고 마른 날만 골라 하루당 불씨를 세어 data/june_clear.csv에 적는다.
날씨는 Open-Meteo 과거 날씨(ERA5 계열, 가입 없음)의 시간별 구름양과 비다. work/ev.pkl(수오미 NPP로 센 불씨)이 있어야 한다."""
import csv
import datetime as dt
import json
import os
import urllib.request

import pandas as pd

SPOTS = {'김제': (35.80, 126.88), '영광': (35.28, 126.51), '해남': (34.57, 126.60)}
YEARS = range(2012, 2026)


def weather():
    if not os.path.exists('work/weather.json'):
        out = {}
        for n, (a, o) in SPOTS.items():
            u = f'https://archive-api.open-meteo.com/v1/archive?latitude={a}&longitude={o}&start_date=2012-06-01&end_date=2025-06-30&hourly=cloud_cover,precipitation&timezone=Asia%2FSeoul'
            h = json.load(urllib.request.urlopen(u, timeout=60))['hourly']
            out[n] = {t: v for t, *v in zip(h['time'], h['cloud_cover'], h['precipitation'])}
        json.dump(out, open('work/weather.json', 'w'))
    return json.load(open('work/weather.json'))


def clear(w, day, cloud=50, rain=1):
    """위성이 지나는 오후 1~2시의 구름이 50% 미만이고 앞 24시간 비가 1 mm 미만인 날"""
    at = lambda h: w[(day + dt.timedelta(hours=13 + h)).strftime('%Y-%m-%dT%H:%M')]
    return (at(0)[0] + at(1)[0]) / 2 < cloud and sum(at(h)[1] for h in range(-23 if day.day > 1 else -12, 1)) < rain


if __name__ == '__main__':
    w = weather()
    e = pd.read_pickle('work/ev.pkl')
    e = e[(e.m == 6) & e.lat.between(34.2, 36.2) & e.lon.between(126, 127.2)]
    near = [min(SPOTS, key=lambda n: (a - SPOTS[n][0]) ** 2 + (o - SPOTS[n][1]) ** 2) for a, o in zip(e.lat, e.lon)]
    fires = pd.Series(1, index=[near, e.date.astype(str).str[:10]]).groupby(level=[0, 1]).sum()
    with open('data/june_clear.csv', 'w', encoding='utf-8-sig', newline='') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['해', '6월 불씨', '맑고 마른 날(세 곳의 합, 90일 중)', '그런 날의 불씨'])
        for y in YEARS:
            days = [(n, dt.datetime(y, 6, d)) for n in SPOTS for d in range(1, 31)]
            good = [(n, d) for n, d in days if clear(w[n], d)]
            count = lambda s: int(sum(fires.get((n, f'{d:%Y-%m-%d}'), 0) for n, d in s))
            out.writerow([y, count(days), len(good), count(good)])
