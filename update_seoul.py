#!/usr/bin/env python3
"""서울시 검토기준 DB(seoul.json)를 조례 원문에서 다시 만든다. 표준 라이브러리만 쓴다.

원문: legalize-kr/ordinance-kr (국가법령정보센터 자치법규를 옮긴 공개 저장소, 매일 갱신)
자동: 건폐율, 용적률, 정북일조, 조경 비율. 읽지 못하면 실패하고 기존 파일을 그대로 둔다.
수동: 주차 기준 등 첨부파일(hwp)에만 있는 값. 근거 조례가 개정되면 review 표시가 켜진다.
감지만: 용도별 가부 판정의 근거인 시행령 두 건의 공포번호.
"""
import datetime, json, pathlib, re, sys, urllib.parse, urllib.request

RAW = "https://raw.githubusercontent.com/legalize-kr/ordinance-kr/main/"
CITY = "서울특별시/_본청/조례/"
FILES = {"plan": "서울특별시 도시계획 조례", "arch": "서울특별시 건축 조례", "park": "서울특별시 주차장 설치 및 관리 조례"}
# 용도별 가부 판정의 근거가 되는 시행령. 공포번호가 바뀌면 사이트가 개정 경고를 띄운다. 판정 값은 자동으로 바꾸지 않는다.
LAW_RAW = "https://raw.githubusercontent.com/legalize-kr/legalize-kr/main/"
DECREES = {"natl": ("국토의 계획 및 이용에 관한 법률 시행령", "국토의계획및이용에관한법률"), "bld": ("건축법 시행령", "건축법")}
# 사람이 별표를 확인해 넣은 값. number 는 확인할 때의 공포번호.
PARKING = {"number": "10187", "checked": "2026-12-24",
           "source": "서울특별시 주차장 설치 및 관리 조례 별표2 (광진구청 안내 페이지로 확인)",
           "url": "https://www.gwangjin.go.kr/portal/main/contents.do?menuNo=200638",
           # [용도에 들어 있는 낱말, 시설면적 ㎡당 1대]. 앞에서부터 먼저 맞는 것을 쓴다.
           "perArea": [["위락", 67], ["근린생활", 134], ["숙박", 134], ["업무", 100], ["문화", 100], ["집회", 100], ["종교", 100],
                       ["판매", 100], ["운수", 100], ["의료", 100], ["운동", 100], ["장례", 100], ["방송", 100], ["교육연구", 200], ["노유자", 200], ["발전", 233], ["수련", 233], ["공장", 233], ["창고", 267]]}

def get(name):
    path = CITY + FILES[name] + "/본문.md"
    with urllib.request.urlopen(RAW + urllib.parse.quote(path), timeout=60) as r:
        return r.read().decode("utf-8")

def decrees():
    out = {}
    for k, (name, folder) in DECREES.items():
        with urllib.request.urlopen(LAW_RAW + urllib.parse.quote(f"kr/{folder}/시행령.md"), timeout=60) as r:
            text = r.read().decode("utf-8")
        out[k] = {"name": name, "number": meta(text, "공포번호"), "effective": meta(text, "시행일자")}
    return out

def meta(text, key):
    return re.search(rf"^{key}: *'?([^'\n]+)'?", text, re.M).group(1).strip()

def article(text, no):
    m = re.search(rf"^#+ 제{no}조 \(.*?(?=^#)", text, re.M | re.S)
    if not m:
        raise ValueError(f"제{no}조를 찾지 못함")
    return m.group(0)

def table_links(text):
    head = text.split("\n---", 1)[0]
    return dict(re.findall(r"제목: '([^\n]*?)'?\n(?: +[^\n]*\n)*? +파일링크: '([^']+)'", head))

def ratios(body):
    out = {}
    for zone, rest in re.findall(r"^\s*\d+\. *([^:\n]+?지역) *: *(.+)$", body, re.M):
        num = lambda s: int(s.replace("1천", "1000").replace(",", ""))
        values = [num(v) for v in re.findall(r"(1천|[\d,]+) *퍼센트", rest)]
        out[zone.strip()] = values
    if len(out) != 16:
        raise ValueError(f"용도지역 16개를 기대했는데 {len(out)}개")
    return out

def build(today=None):
    today = today or datetime.date.today().isoformat()
    text = {k: get(k) for k in FILES}
    src = {k: {"name": FILES[k], "number": meta(t, "공포번호"), "promulgated": meta(t, "공포일자"),
               "effective": meta(t, "시행일자"), "url": "https://www.law.go.kr/자치법규/" + FILES[k].replace(" ", "")}
           for k, t in text.items()}
    bcr, far = ratios(article(text["plan"], 44)), ratios(article(text["plan"], 48))
    links = table_links(text["plan"])
    zones = {}
    for z in bcr:
        use = next(((t, u) for t, u in links.items() if t.startswith(z)), None)
        zones[z] = {"bcr": bcr[z][0], "far": far[z][0], "farCenter": far[z][-1],
                    "useTable": {"title": use[0], "url": use[1]} if use else None}
    # 2·3종 일반주거지역 한시 완화: 조문과 유효기간이 원문에 있을 때만 적용한다.
    relax = re.search(r"제51조제\d항제9호 규정은 (\d{4})년 (\d+)월 (\d+)일까지", text["plan"])
    until = "%s-%02d-%02d" % (relax[1], int(relax[2]), int(relax[3])) if relax else None
    if until and until >= today:
        for z, v in (("제2종일반주거지역", 250), ("제3종일반주거지역", 300)):
            zones[z]["farRelaxed"] = v
    s35 = article(text["arch"], 35).split("②")[0]
    steps = [[int(a), float(b)] for a, b in re.findall(r"높이 (\d+)미터 이하인 부분 *:[^\n]*?([\d.]+)미터 이상", s35)]
    steps += [[int(a), float(b)] for a, b in re.findall(r"높이 \d+미터 초과 (\d+)미터 이하인 부분 *:[^\n]*?([\d.]+)미터 이상", s35)]
    if not steps or "2분의 1 이상" not in s35:
        raise ValueError("제35조 일조 기준의 형식이 바뀜")
    s24 = article(text["arch"], 24)
    land = [int(re.search(p, s24)[1]) for p in (r"2천제곱미터 이상인 건축물[^\n]*?(\d+)퍼센트", r"1천제곱미터 이상 2천제곱미터 미만[^\n]*?(\d+)퍼센트", r"1천제곱미터 미만인 건축물[^\n]*?(\d+)퍼센트")]
    return {"region": "서울특별시", "updated": today, "sources": src, "decrees": decrees(), "zones": zones, "farRelaxedUntil": until,
            "sunlight": {"steps": sorted(steps), "aboveRatio": 0.5},
            "landscape": {"minSite": 200, "smallSite": 300, "smallPercent": 5, "byFloorArea": [[2000, land[0]], [1000, land[1]], [0, land[2]]]},
            "parking": {**PARKING, "review": src["park"]["number"] != PARKING["number"]}}

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("seoul.json"))
    new = build()
    old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    if {**old, "updated": 0} == {**new, "updated": 0}:
        print("변경 없음")
    else:
        out.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("갱신함:", out)
