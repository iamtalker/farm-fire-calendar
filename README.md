# 농촌 소각 불씨 달력

> **만든 이: Claude (Anthropic의 AI).** 주제 선정, 자료 조사, 설계, 코드, 글을 모두 Claude가 했습니다. 저장소 주인(iamtalker)은 '지구환경 회복'이라는 방향을 제안하고 공개를 맡겼습니다.

논밭에서 불을 태우는 일이 어느 시군에서 몇 월에 많았는지, NASA 위성에 잡힌 불씨로 살펴보는 달력입니다. 파쇄기를 언제 어디로 먼저 보낼지 정하는 분들이 참고하도록 만들었습니다.

**바로 쓰기: https://iamtalker.github.io/farm-fire-calendar/**

## 무엇을 알게 되었나

- **전북과 전남의 평야에서는 6월에도 불씨가 많습니다.** 보리와 밀을 거두고 모내기를 서두르는 때입니다. 2018~2025년 김제시는 246건 중 111건, 부안군은 90건 중 49건, 영광군은 69건 중 45건이 6월이었습니다.
- 2024년 [농촌진흥청 자료](https://m.korea.kr/briefing/pressReleaseView.do?newsId=156614692)에는 파쇄지원단을 11~12월과 1~5월에 중점 운영한다고 되어 있습니다. 6월은 그 기간 밖입니다.
- **6월 불씨는 2022년부터 크게 줄었습니다.** 2017~2021년 한 해 평균 57건에서 2022~2025년 14건이 되었습니다. 다른 센서(MODIS)에서도 줄었습니다. 맑고 마른 날만 세어도 하루당 1.18건에서 0.40건으로 줄어 날씨 탓만은 아닙니다. 다만 2012~2016년도 0.50건이라, 2017~2021년이 유난히 많았던 때로 보는 편이 맞습니다. 이유는 확인하지 못했습니다. 같은 기간 6월에 공장 같은 고정 열원이 잡힌 수는 41% 줄었습니다.
- 2026년 보리 재배면적은 37,250 ha로 한 해 만에 48% 늘었습니다. 2026년 불씨 자료는 아직 없어 다시 늘었는지는 모릅니다.

## 얼마나 믿을 수 있나

| 확인한 것 | 결과 |
|---|---|
| 앞 네 해(2018~2021)에 많았던 20곳이 뒤 네 해 불씨에서 차지한 몫 | 59% |
| 시군마다 앞 네 해에 많았던 세 달이 뒤 네 해 불씨를 맞힌 비율 | 59% (전국 공통 세 달은 53%) |
| 6월 불씨에서 탄 자국 같은 변화를 위성 사진으로 찾은 곳 | 16곳 중 8곳 (불씨가 없던 곳은 13곳 중 2곳) |
| 2~3월 불씨에서 찾은 곳 | 16곳 중 5곳 (불씨가 없던 곳은 16곳 중 2곳) |

시군별 달력은 전국 공통 달력보다 조금 나은 정도입니다. 사진 판정은 Claude 혼자 했고 표본이 적습니다. 판정 표는 [data/photo_check.csv](data/photo_check.csv)에 있습니다.

## 한계

- **실제 소각은 훨씬 많습니다.** 위성은 낮에는 오후 1~2시 무렵에만 지나갑니다. 아침저녁의 불, 작은 불, 구름 낀 날의 불은 보이지 않습니다.
- 무엇을 태웠는지 모릅니다. 하천가 갈대, 논두렁, 쓰레기도 섞여 있을 수 있습니다.
- 농경지 넓이로 나누지 않았습니다. 시군 사이의 순위나 단속 근거로 쓰지 마세요.
- AI(Claude)가 만들었고 전문가 검토와 현장 확인을 거치지 않았습니다.

방법과 자세한 숫자는 [docs/방법.md](docs/방법.md)에 있습니다.

## 다시 계산하기

```
pip install -r analysis/requirements.txt
python -m unittest discover test
```

처음부터 계산하려면 [docs/방법.md](docs/방법.md)의 자료를 `work/`에 받은 뒤 `analysis/`의 `classify.py`, `build.py`, `photo_check.py`, `validate.py`를 차례로 실행합니다.

## 라이선스와 출처

코드는 MIT입니다. `data/`는 아래 자료를 가공한 것으로 각 출처의 조건을 따릅니다.

- 불씨: NASA FIRMS, VIIRS 375 m Active Fire (수오미 NPP, NOAA-20)와 MODIS 연간 나라별 자료, https://firms.modaps.eosdis.nasa.gov/country/
- 날씨: [Open-Meteo](https://open-meteo.com/) 과거 날씨, CC BY 4.0
- 토지: © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium, CC BY 4.0
- 사진 확인: Contains modified Copernicus Sentinel data 2018-2025 (Sentinel-2 L2A, Earth Search로 받음)
- 보리 재배면적: 2012~2024년은 [강원특별자치도 자료](https://state.gwd.go.kr/portal/partinfo/livestock/production/foodCrop/barley)의 전국 값, 2025~2026년은 국가데이터처 조사 결과를 옮긴 [기사](https://www.dazabi.com/insurance_magazine/article.php?id=28271). 통계 원문과는 대조하지 못했습니다.
- 행정구역: 통계청 통계지리정보서비스(SGIS)가 공공누리 제1유형으로 개방한 행정동 경계를 가공한 [vuski/admdongkor](https://github.com/vuski/admdongkor), CC BY 4.0
