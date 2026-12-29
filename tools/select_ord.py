"""전국 자치법규 목록에서 건축 행정에 쓰는 조례·시행규칙만 고른다."""
import re
from collections import defaultdict
# 갈래: [이름, 포함, 제외]
KINDS = {
 "plan": ("도시·군계획", r"((도시|군)\s*(관리)?\s*계획|^\S+[시군]\s*계획)\s*조례", r"위원회|특별회계|기금|재정|사전협상|시설|상임|일괄"),
 "arch": ("건축", r"건축\s*조례", r"특별회계|등 8개"),
 "park": ("주차장", r"주차장\s*(조례|설치\s*(조례|및\s*관리|및\s*사용료)|주차장\s*운영\s*조례)", r"요금|공유|개방|무료|임산부|청사|시장|특별회계|기금|지원|센터|공영주차장|자전거|이륜|화재|비용|판매시설|재활용|물순환|녹색|태양광|보훈"),
 "parkcost": ("부설주차장 설치비용", r"부설주차장.*(설치\s*비용|의무\s*면제)", r"특별회계"),
 "landscape": ("경관", r"경관\s*(관리\s*)?조례", r"야간경관|농업|자연경관|위원회|경관작물|조명"),
 "manage": ("건축물관리·해체", r"건축물\s*관리\s*조례|건축물\s*해체", r"기금|특별회계|제설"),
 "green": ("녹색건축물", r"녹색\s*건축", r"기금|특별회계"),
 "openspace": ("도시공원·녹지", r"도시공원\s*(및|·|ㆍ)\s*녹지", r"위원회|사용료"),
 "road": ("도로 연결·점용", r"도로와\s*다른\s*시설|도로\s*점용\s*(허가|료)", r"공사장"),
 "sign": ("옥외광고물", r"옥외광고물", r"기금|특별회계|경진"),
 "renewal": ("정비사업", r"주거환경\s*정비|소규모\s*주택\s*정비|도시재정비\s*촉진", r"기금|특별회계|위원회"),
 "hanok": ("한옥·건축자산", r"한옥|건축자산", r"마을.*(운영|관리)|체험|박물관|숙박|위원회|센터|기금"),
 "housing": ("주택", r"(시|도|군|구)\s*주택\s*조례|주택건설\s*기준", r"특별회계|기금|임대"),
 "sewer": ("하수도", r"하수도\s*(사용)?\s*조례", r"특별회계|기금|공기업"),
 "livestock": ("가축사육 제한", r"가축\s*사육", r"지원|보상"),
 "heritage": ("국가유산 보호", r"(문화재|문화유산|국가유산|유산)\s*(의\s*)?(보호|보존|관리)", r"무형|기금|위원회|지킴이|안내|국외|향토|비지정|세계|돌봄|지원|기념|매장"),
 "cpted": ("범죄예방 설계", r"범죄\s*예방.*(디자인|설계|건축)", r"위원회"),
 "access": ("편의시설·유니버설디자인", r"편의시설.*(사전|설치)|유니버설\s*디자인|무장애", r"경사로|관광|지원센터|공무원"),
 "underground": ("지하안전", r"지하\s*안전", r"위원회|기금"),
 "water": ("물 재이용", r"물(의)?\s*(의)?\s*재이용|빗물", r"기금|위원회"),
 "light": ("빛공해", r"빛\s*공해", r"위원회"),
 "traffic": ("교통영향평가", r"교통영향(평가|분석)", r"위원회"),
 "environment": ("환경영향평가", r"환경영향평가", r"위원회"),
 "ev": ("환경친화적 자동차 충전시설", r"환경친화적\s*자동차|전기자동차.*충전", r"화재|방해|구매"),
 "village": ("취락지구", r"취락지구", r"특별회계|기금"),
 "devact": ("개발행위·산지", r"개발행위|산지전용", r"위원회|기금"),
}
# 2026년 통합·개편: 옛 자치단체 이름 아래 남은 조례를 지금 이름으로 묶는다.
def region(sido, sgg):
    if sido in ("전라남도", "광주광역시"): return "전남광주통합특별시", sgg
    return sido, sgg
SKIP = {("충청광역연합", "_본청"), ("충청북도", "청원군"), ("인천광역시", "서구")}
def pick(paths):
    out = defaultdict(list)  # (시도, 시군구) -> [(갈래, 종류, 이름, 경로)]
    regions = set()
    for path in paths:
        p = path.split("/")
        if len(p) < 5 or p[1] == "_교육청": continue
        r = region(p[0], p[1])
        if (p[0], p[1]) in SKIP: continue
        regions.add(r)
        if p[2] not in ("조례", "규칙"): continue
        for k, (_, inc, exc) in KINDS.items():
            if re.search(inc, p[3]) and not re.search(exc, p[3]):
                out[r].append((k, p[2], p[3], path)); break
    return regions, out
if __name__ == "__main__":
    import sys, collections
    regions, out = pick([l.rstrip("\n") for l in open(sys.argv[1], encoding="utf-8")])
    if len(sys.argv) > 2: open(sys.argv[2], "w", encoding="utf-8").write("\n".join(x[3] for v in out.values() for x in v))
    print(len(regions), sum(map(len, out.values())))
    c = collections.Counter((k, t) for v in out.values() for k, t, *_ in v); print(c)
    for k in ("plan", "arch", "park"):
        print(k, "없음:", [f"{a} {b}" for a, b in sorted(regions) if not any(x[0] == k and x[1] == "조례" for x in out[(a, b)])])
        print(k, "여럿:", [(b, [x[3] for x in out[(a, b)] if x[0] == k and x[1] == "조례"]) for a, b in sorted(regions) if sum(x[0] == k and x[1] == "조례" for x in out[(a, b)]) > 1])
