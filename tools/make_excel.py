"""지역별 자료를 엑셀 두 개로 정리한다. 사용법: make_excel.py regions폴더 목록(all.txt) 점검.json 출력폴더"""
import sys, json, re, pathlib, select_ord as S
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
R, LIST, ISS, OUT = pathlib.Path(sys.argv[1]), sys.argv[2], json.loads(pathlib.Path(sys.argv[3]).read_text(encoding="utf-8")), pathlib.Path(sys.argv[4])
F, H, FILL = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="2F4858")
TOP, WRAP = Alignment(vertical="top"), Alignment(vertical="top", wrap_text=True)
bad = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
def sheet(wb, name, head, widths, rows, freeze="A2", filt=True):
    ws = wb.create_sheet(name); ws.freeze_panes = freeze; n = 1
    for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
    rows = list(rows)
    if filt: ws.auto_filter.ref = f"A1:{get_column_letter(len(head))}{len(rows)+1}"
    def cell(v, i, h=False):
        if isinstance(v, str): v = bad.sub("", v); v = v[:32000] + " …(이하 원문 확인)" if len(v) > 32000 else v
        c = WriteOnlyCell(ws, value=v)
        if isinstance(v, str) and v.startswith("="): c.data_type = "s"
        c.font, c.alignment = (H, WRAP) if h else (F, WRAP if widths[i] >= 30 else TOP)
        if h: c.fill = FILL
        return c
    ws.append([cell(v, i, True) for i, v in enumerate(head)])
    for r in rows: ws.append([cell(v, i) for i, v in enumerate(r)])
    print(name, len(rows)); return len(rows)
L = lambda f: json.loads((R / f).read_text(encoding="utf-8"))
regs = L("list.json")["regions"]; V = [(s, g, L(f"{f}.json")) for s, g, f, _ in regs if (R / f"{f}.json").exists()]
Z = ["제1종전용주거지역","제2종전용주거지역","제1종일반주거지역","제2종일반주거지역","제3종일반주거지역","준주거지역","중심상업지역","일반상업지역","근린상업지역","유통상업지역","전용공업지역","일반공업지역","준공업지역","보전녹지지역","생산녹지지역","자연녹지지역","보전관리지역","생산관리지역","계획관리지역","농림지역","자연환경보전지역"]
nm = lambda d, k: d["sources"].get(k, {}).get("name", "")
_, sel = S.pick([l for l in open(LIST, encoding="utf-8").read().split("\n") if l])
KN = {k: v[0] for k, v in S.KINDS.items()}
texts = sorted(p for p in R.glob("*.t.json")); T = [(p.name[:-7], json.loads(p.read_text(encoding="utf-8"))) for p in texts]
a = Workbook(write_only=True)
gaps = [(r.replace("/_본청", " (본청)").replace("/", " "), x) for r, v in ISS["issues"].items() for x in v]
gaps = [(r, "용도 별표가 공개 자료에 없어 사이트는 국토계획법 시행령 기준과 '조례 확인'으로 표시" if x == "용도 별표 없음" else x) for r, x in gaps] + [
 ("경상북도 상주시·울진군, 충청남도 서천군·청양군", "공장 주차 기준이 조례에 따로 있어 일부만 수치로 읽음. '부설주차장' 시트의 원문을 볼 것"),
 ("전남광주통합특별시 해남군", "부설주차장 설치기준 표가 그림이라 읽지 못함"),
 ("강원특별자치도 춘천시", "상업지역 일부와 준공업지역의 용도 별표가 조례에서 삭제됨"),
 ("세종특별자치시 예정지역, 충청남도 당진시 관리지역", "주차 기준표가 따로 있음. 일반 기준만 수치로 반영"),
 ("전국", "지구단위계획 지침, 교육환경보호구역, 구청장·군수가 따로 지정하고 고시한 구역은 조례가 아니어서 이 자료에 없음")]
sheet(a, "안내", ["항목", "내용"], [22, 110], [
 ("무엇인가", "전국 시군구의 도시(군)계획, 건축, 주차장, 조경, 경관, 가축사육 제한 등 건축 관련 자치법규에서 건축행정 검토에 필요한 조항만 모은 자료입니다."),
 ("기준일", L("list.json")["updated"]), ("원문", "github.com/legalize-kr/ordinance-kr (국가법령정보센터 자치법규를 매일 옮기는 공개 저장소), 별표는 국가법령정보센터 첨부파일"),
 ("모은 양", f"조례·규칙 {sum(map(len, sel.values())):,}건, 조항 {ISS['stats']['조문']:,}개 중 {ISS['stats']['남긴 조문']:,}개를 남김"),
 ("뺀 것", "위원회 구성과 수당, 보조금과 기금, 과태료와 요금, 서식, 공영주차장 운영처럼 개별 대지의 건축 검토와 관계없는 조항"),
 ("서울", "사이트의 서울 값은 seoul.json과 별도 기준표를 씁니다. 이 파일의 서울 줄은 다른 지역과 같은 방법으로 읽은 결과입니다."),
 ("읽는 법", "숫자는 조례 본문의 기본 값입니다. 괄호나 단서로 붙은 예외는 '단서' 시트에 있습니다. 빈칸은 조례에서 해당 용도지역의 값을 찾지 못한 경우입니다."),
 ("주의", "글을 프로그램으로 읽어 정리했으므로 허가 전에는 원문 확인이 필요합니다. '수집 못 한 자료' 시트를 함께 보세요."),
 ("조항 원문", "전국_건축조례_조항원문.xlsx")], filt=False)
for key, ko in (("bcr", "건폐율"), ("far", "용적률")):
    sheet(a, f"{ko}(%)", ["시도", "시군구"] + Z + ["근거 조례", "조항"], [18, 12] + [11] * 21 + [34, 12], ([s, g or "(전체)"] + [d["zones"].get(z, {}).get(key) for z in Z] + [nm(d, "plan"), (d.get("za") or ["", ""])[key == "far"]] for s, g, d in V), "C2")
sheet(a, "단서", ["시도", "시군구", "용도지역", "구분", "단서 원문"], [18, 12, 18, 9, 110], ((s, g or "(전체)", z, ko, v[n]) for s, g, d in V for z, v in d["zones"].items() for n, ko in (("bcrNote", "건폐율"), ("farNote", "용적률")) if v.get(n)))
def sun(d):
    s = d["sunlight"]; return [", ".join(f"{m}m 이하 {x}m" for m, x in s["steps"]), s["aboveRatio"], s.get("article", ""), "있음" if s.get("apt") else ""] if s else [None] * 4
def land(d):
    l = d["landscape"]
    if not l: return [None] * 5
    return [l["minSite"], ", ".join(f"연면적 {m:,}㎡ 이상 {p}%" if m else f"그 미만 {p}%" for m, p in l["byFloorArea"]), f"{l['smallSite']}㎡ 미만 {l['smallPercent']}%", l.get("smallBy", ""), l.get("article", "")]
sheet(a, "정북일조·조경", ["시도", "시군구", "정북일조 구간", "초과 높이 비율", "일조 조항", "공동주택 별도 기준", "조경 대상 대지(㎡ 이상)", "연면적별 조경 비율", "작은 대지 조경", "작은 대지 근거", "조경 조항", "건축 조례"], [18, 12, 26, 12, 11, 12, 14, 60, 20, 12, 11, 34], ([s, g or "(전체)"] + sun(d) + land(d) + [nm(d, "arch")] for s, g, d in V))
sheet(a, "부설주차장", ["시도", "시군구", "시설물", "설치기준", "근거", "주차장 조례"], [18, 12, 60, 70, 16, 34], ((s, g or "(전체)", r[0], r[1], d["parking"]["basis"], nm(d, "park")) for s, g, d in V for r in d["parking"]["rows"]))
def item(x): return x[1] if isinstance(x, list) else str(x)
def usesrows():
    for f, t in T:
        for z, u in t["uses"].items():
            ok, head, items, etc, src = u; yield (f.split("_", 1)[0], f.split("_", 1)[1], z, "건축할 수 있는 용도" if ok else "건축할 수 없는 용도", " ".join(head) if isinstance(head, list) else head or "", "\n".join(item(i) for i in items), src if isinstance(src, str) else json.dumps(src, ensure_ascii=False))
sheet(a, "용도지역별 허용용도", ["시도", "시군구", "용도지역", "적힌 방식", "공통 조건", "용도 목록 (조례 원문)", "근거"], [18, 12, 18, 18, 30, 110, 30], usesrows())
links = {}
for f, t in T:
    for l in t["laws"]: links[(f, l["name"])] = l
def lawrows():
    for (s, g), v in sorted(sel.items()):
        for k, t, n, p in sorted(v):
            l = links.get((f"{s}_{g.lstrip('_')}", n), {}); yield (s, g.lstrip("_"), KN[k], t, n, l.get("number", ""), l.get("effective", ""), l.get("url") or f"https://www.law.go.kr/자치법규/{re.sub(chr(32), '', n)}")
sheet(a, "조례 목록", ["시도", "시군구", "갈래", "종류", "이름", "공포번호", "시행일", "국가법령정보센터"], [18, 12, 20, 8, 50, 10, 12, 60], lawrows())
sheet(a, "수집 못 한 자료", ["지역", "내용"], [30, 110], gaps)
a.save(OUT / "전국_건축조례_기준표.xlsx")
b = Workbook(write_only=True)
sheet(b, "조항", ["시도", "시군구", "조례", "조", "제목", "본문"], [18, 12, 34, 10, 30, 110], ((f.split("_", 1)[0], f.split("_", 1)[1], t["laws"][i]["name"], n, h, x) for f, t in T for i, n, h, x in t["clauses"]))
sheet(b, "별표", ["시도", "시군구", "조례", "별표", "내용"], [18, 12, 34, 40, 110], ((f.split("_", 1)[0], f.split("_", 1)[1], t["laws"][i]["name"], h, x) for f, t in T for i, h, x in t["tables"]))
b.save(OUT / "전국_건축조례_조항원문.xlsx")
