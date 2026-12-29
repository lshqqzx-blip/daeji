# 대지분석

- 사이트: https://lshqqzx-blip.github.io/daeji/
- `index.html`: 웹 앱 (빌드 결과 한 파일)
- `seoul.json`: 서울시 검토기준. `update_seoul.py`가 매일 갱신합니다.

- `regions/`: 서울 외 전국 시군구의 건축 관련 조례 자료. `<시도>_<시군구>.json`은 수치, `.t.json`은 조항 원문과 용도 별표입니다.
- `tools/`: 조례를 모아 `regions/`를 만드는 스크립트. `.github/workflows/rules.yml`이 매일 바뀐 지역만 `update_regions.py`로 다시 만듭니다. 새 조례를 읽지 못한 지역은 앞의 자료를 유지하고 `regions/checked.json`에 적습니다.

## 화면 구성
지적도 · 토지이용계획 · 검토 · 건축선·일조 · 대지 단면 · 위치도
