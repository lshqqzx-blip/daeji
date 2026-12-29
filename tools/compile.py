"""받아 둔 조례 원문과 별표를 지역별 자료로 묶는다.
사용법: compile.py 목록(all.txt) 원문폴더 별표글자.json 별표목록(want.json) 출력폴더
출력: regions/<시도>_<시군구>.json(값), regions/<시도>_<시군구>.t.json(조항 원문·용도 별표), list.json, 점검.json"""
import sys, re, json, pathlib, collections, datetime
import parse_ord as P, uses_ord as U, select_ord as S
LABEL = {"plan":"도시계획","arch":"건축","park":"주차장","parkcost":"주차장 설치비용","landscape":"경관","manage":"건축물관리·해체","green":"녹색건축","openspace":"공원·녹지","road":"도로","sign":"옥외광고물","renewal":"정비사업","hanok":"한옥","housing":"주택","sewer":"하수도","livestock":"가축사육 제한","heritage":"국가유산","cpted":"범죄예방 설계","access":"편의시설","underground":"지하안전","water":"물 재이용","light":"빛공해","traffic":"교통영향평가","environment":"환경영향평가","ev":"전기차 충전시설","village":"취락지구","devact":"산지전용"}
# 어느 조례에서든 건축 검토에 쓰지 않는 조문 (위원회 운영, 수당, 포상, 회계 등)
DROP = re.compile(r"^(?:목적|시행규칙|시행세칙|운영세칙|책무|기본원칙|준용|구성|기능|설치|회의|간사|수당|임기|교육|홍보|포상|삭제|협조)|책무|위원(?!회)|위원회의?(?:설치|구성|기능|운영|회의)|분과위원회|소위원회|전문위원회|수당|여비|회의|간사|서기|단장|임용|복무|포상|시상|건축상|문화상|홍보|교육|협력체계|협의체|비밀|자료제출|자료의?제출|자료설명|기금|회계|채권|시행규칙|운영세칙|권한의위임|사무의위탁|업무의?위탁|건축지도원|수탁|위탁관리|재정지원|보조금|융자|보조(?:의|대상|방법|신청)|운영회|협정운영|공청회|주민의견|열람|기본계획|기본방향|위상|추진기구|요금|가산금|사용료|점용료|변상금|과오납|소멸시효|이의신청|독촉|체납|제안서|수립제안|실태조사|구매|표지|주차카드|운영규정|규제의재검토|운영지침|건축안전센터|공동구|관리수탁|반환|환수|양도|비용청구|감정평가|서면심의|안건처리|제척|설명회|청문|민간활동|시범사업|통계|정보체계|대장$|발급수수료")
KEEP = {
 "plan": r"건폐율|용적률|건축제한|용도제한|높이|층수|규모|형태|행위|공지|조경|개발행위|형질|토석|쌓아|이행보증|토지분할|분할|가설|지구단위|기존|도로등이|도로.*미설치|매수청구|용도지[역구]|경관지구|취락|보호지구|방화지구|방재지구|성장관리|집단화|농지법|공장|완화|특례|적용범위|정의|공원등에인접|기반시설|자연녹지|수산자원|주차장",
 "arch": r"적용범위|완화|특례|기존|가설|신고|허가|수수료|사용승인|예치|감리|설계도서|조경|식재|공개공지|도로|분할|걸치는|맞벽|일조|높이|공지|건축협정|결합건축|공작물|옹벽|이행강제금|리모델링|실내건축|심의대상|심의사항|위원회의심의|건축위원회의기능|다중생활|다중주택|용도변경|지하|굴착|구조|담장|부속|바닥면적|면적|용적|건폐|건축선|착공|현장조사|유지관리|발코니|주거|녹화|층수|특별건축|정의|열요금|소방관|방화",
 "park": r"부설주차장|설치기준|설치대상|설치의?무|면제|비용|기계식|장애인|배려|구획|주차전용|노외주차장|단지조성|규모|인근설치|추가설치|완화|제한|용도변경|주차환경개선|심의|적용범위|정의|자전거|차로|전기자동차|환경친화적",
 "parkcost": r".", "landscape": r"심의|자문대상|대상|경관지구|중점|지침|가이드|색채|적용범위|정의|경관계획의내용|규모", "manage": r"해체|점검|감리|빈건축물|소규모|안전진단|예치|정의|적용범위",
 "green": r"인증|에너지|완화|기준|적용대상|적용범위|정의|대상|그린리모델링", "openspace": r"점용허가|행위|건폐율|용적률|건축|도시자연공원|조성계획|기준|규모|적용범위|정의|제한|공원시설",
 "road": r"점용허가|굴착|연결|변속|가속|감속|금지|접도|완화|부가차로|구조|배수시설|분리대|길어깨|포장|적용범위|정의|기준|대상", "sign": r"허가|신고|표시|금지|제한|설치|간판|정비시범|특정구역|기준|규격|정의|적용범위|안전점검",
 "renewal": r"노후|정비계획|정비구역|요건|대상|동의|경미|용적률|건폐율|완화|높이|층수|주차|건축심의|사업시행계획|분양|기준|관리지역|빈집|정의|적용범위|특례|규모|임대주택|해제", "hanok": r"정의|적용|기준|대상|완화|특례|건폐|행위|등록|심의|전매|보존구역|진흥구역|건축자산",
 "housing": r"주차|건폐|용적|완화|주민공동|기준|규모|세대|설비|배치|도로|높이|정의|적용범위|리모델링|품질점검|시설|계획|층", "sewer": r"배수설비|개인하수|원인자|부담금|신고|처리구역|하수배출량|정화조|설치|정의|적용범위|기준|제외",
 "livestock": r"제한|구역|지역|거리|범위|기준|정의|예외|대상|축사|지형도면", "heritage": r"보존지역|현상변경|허용기준|허가|건설공사|신고|영향|행위|보호구역|기준|정의|지표조사|제한", "cpted": r"기준|대상|적용|정의|심의|범위|사업",
 "access": r"설치|대상|기준|점검|검사|범위|정의|적용|완화|인증|구역", "underground": r"평가|굴착|개발|신고|협의|현장조사|점검|적용|정의|예방|대상", "water": r"대상|빗물|중수도|설치|기준|신고|감면|적용|정의|저류|인센티브",
 "light": r"구역|기준|대상|범위|평가|심의|신고|적용|정의|조명", "traffic": r"대상|범위|지역|기준|심의|절차", "environment": r"대상|범위|협의|평가서|면제|재협의|절차|정의|적용|규모", "ev": r"충전|대상|기준|의무|비율|수량|설치|구역|정의|적용", "village": r".", "devact": r"."}
KEEP = {k: re.compile(v) for k, v in KEEP.items()}
TABLE_DROP = re.compile(r"요금|표지|서식|사용증|위탁|급지|과징금|수탁|보조금|융자|포상|수당|위원|유인물|카드|공동구|점용료|과태료|마크|도면$|채권|신청서|삭제")
def tidy(s):
    s = re.sub(r"\n{2,}", "\n", re.sub(r"\r|&nbsp;", "", s)).strip()
    return re.sub(r"^(\*\*|#+ )|\*\*$", "", s, flags=re.M)
def keep(kind, title, body):
    t = re.sub(r"\s", "", P.bare(title))
    if len(re.sub(r"\s", "", body)) < 15 or re.fullmatch(r"\s*삭제.*", body, re.S) and len(body) < 40: return False
    if kind == "arch" and re.search(r"심의(?:대상|사항|등)|위원회의(?:기능|심의)", t): return True   # 심의 대상 건축물은 필요하다
    if not t: return bool(re.search(r"건축|대지|부설주차장|용적률", body[:200])) and not DROP.search(re.sub(r"\s", "", body[:40]))
    if kind in ("landscape", "arch") and re.search(r"심의대상|자문대상", t): return True
    return not DROP.search(t) and bool(KEEP[kind].search(t))
def src(o, md):
    k, typ, name, path = o; t = (md / path).read_text(encoding="utf-8"); g = lambda f: P.meta(t, f)
    return t, {"k": k, "type": typ, "name": g("자치법규명") or name, "number": g("공포번호"), "promulgated": g("공포일자"), "effective": g("시행일자"), "url": "https://www.law.go.kr/자치법규/" + re.sub(r"\s", "", g("자치법규명") or name)}
# 원문이 그림이거나 글자가 깨져 사람이 읽어 넣은 값 (공포번호가 바뀌면 쓰지 않고 '확인 필요'로 남긴다)
HAND = json.loads((pathlib.Path(__file__).parent / "직접확인.json").read_text(encoding="utf-8")) if (pathlib.Path(__file__).parent / "직접확인.json").exists() else {}
METRO = ("서울특별시", "부산광역시", "대구광역시", "인천광역시", "대전광역시", "울산광역시")
GU5 = ("동구", "서구", "남구", "북구", "광산구")
PNOTE = re.compile(r"부설주차장")
def main(listing, md, tables, wants, out):
    md, out = pathlib.Path(md), pathlib.Path(out); (out / "regions").mkdir(parents=True, exist_ok=True)
    T, W = json.load(open(tables, encoding="utf-8")), json.load(open(wants, encoding="utf-8"))
    flow = lambda a: re.search(r"flSeq=(\d+)", a["u"])[1]
    att = collections.defaultdict(list)
    for a in W: att[a["p"]].append((a["title"], T.get(flow(a), "")))
    regs, sel = S.pick([l for l in open(listing, encoding="utf-8").read().split("\n") if l])
    natl_park = json.loads((pathlib.Path(__file__).parent / "주차장법시행령_별표1.json").read_text(encoding="utf-8"))
    raw, issues, stats = {}, collections.defaultdict(list), collections.Counter()
    for g in regs:                                       # 1) 지역마다 자기 조례에서 읽히는 것
        r = {"src": {}, "clauses": [], "tables": [], "uses": {}, "laws": []}; name = "/".join(g)
        for o in sorted(sel[g], key=lambda o: (list(LABEL).index(o[0]), o[1] != "조례", o[2])):
            t, s = src(o, md); k = o[0]; C = P.clean(t); arts = P.articles(C); kept = [(a, ti, tidy(b)) for a, ti, b in arts if keep(k, ti, b)]
            gj = name.startswith("전남광주") and g[1] == "_본청"
            stats["조문"] += len(arts); stats["남긴 조문"] += len(kept)
            n = len(r["laws"]); r["laws"].append({x: s[x] for x in ("k", "name", "number", "effective", "url")})
            r["clauses"] += [[n, a, ti, b] for a, ti, b in kept]
            texts = att.get(o[3], [])
            for ti, x in texts:
                if o[1] == "조례" and k == "plan":
                    if (rf := U.refs(x)) and (zz := U.sections(x)): r.setdefault("zref", {})[zz[0][0]] = rf
                    for z, ok, y in U.sections(x):
                        if z in P.ZONES or "취락지구" in ti: put(r["uses"], z, ok, y, s["name"] + " " + (m[0] if (m := re.search(r"별\s*표\s*\d+(?:의\s*\d+)?", ti)) else "별표"))
                if len(x) > 40 and not TABLE_DROP.search(re.sub(r"\s", "", ti)) and not (k == "plan" and U.HEAD.search(x[:400])) and not re.search(r"요\s*금\s*표", x[:120]): r["tables"].append([n, ti, x[:20000]])
            if o[1] != "조례": continue
            if k == "plan" and re.search(r"계획 ?조례", s["name"]):
                z, miss, b, f = P.zones(t); z = {a: c for a, c in z.items() if c.get("bcr") or c.get("far")}
                if len(z) < 10 and att.get(o[3]): z = P.ratio_tables(att[o[3]]) or z; b = b or "별표"; f = f or "별표"
                if len(z) > len(r.get("zones", {})): r["zones"] = z; r["src"]["plan"] = s; r["za"] = [b, f]
                for zz, ok, y, no in U.body_sections(C):
                    if zz not in r["uses"]: put(r["uses"], zz, ok, y, f"{s['name']} {no}")
            if k == "arch":
                if gj and "광주" not in s["name"]: continue
                su, la = P.sunlight(t), P.landscape(t)
                if (su or la) and not ("arch" in r["src"] and s["effective"] < r["src"]["arch"]["effective"]):
                    r["src"]["arch"] = s
                    if su: r["sun"] = su
                    if la and "fail" not in la: r["land"] = la
            if k == "park":
                r["src"].setdefault("park", s)
                for ti, x in texts:
                    rows = P.parking_rows(x); per = P.parking(rows)
                    if sum(v[0] is not None for v in per.values()) < 15 or re.search(r"제한|관리지역 부설|예정지역", ti): continue
                    if len(rows) > len(r.get("park", {}).get("rows", [])): r["park"] = {"rows": rows, "per": per}; r["src"]["park"] = s
                nt = [f"{a}({ti}) {b}" for a, ti, b in arts if re.search(r"부설주차장", P.bare(ti)) and re.search(r"설치기준|설치대상|부설주차장(?:의)?설치$|부설주차장설치등?$", P.bare(ti)) and not re.search("인근|비용|제한", ti)]
                if nt and "pnote" not in r: r["pnote"] = tidy("\n".join(nt))[:3000]
        for z, ts in r.pop("zref", {}).items():
            for q in ts:
                if q != z and z in r["uses"] and q in r["uses"] and r["uses"][z][0] == r["uses"][q][0]:
                    have = {i[1] for i in r["uses"][z][2]}; r["uses"][z][2] += [i for i in r["uses"][q][2] if i[1] not in have]; print("다른 지역 목록 준용", name, z, "←", q)
        raw[g] = r
    lst, today = [], datetime.date.today().isoformat()
    for g in regs:                                       # 2) 자치구·군은 없는 값을 광역시 조례로 채운다
        r = raw[g]; name = "/".join(g)
        if g[1] == "_본청" and g[0][-1] == "도" and "제주" not in g[0]: continue
        up = raw.get((g[0], "_본청")) if g[1] != "_본청" and (g[0] in METRO or g[0].startswith("전남광주") and g[1] in GU5) else None
        prov = raw.get((g[0], "_본청")) if g[1] != "_본청" and not up else None
        get = lambda k: (r.get(k) or (up or {}).get(k), bool(not r.get(k) and up and up.get(k)))
        hand = {k: v["value"] for k, v in HAND.get(name, {}).items() if v.get("number") in (None, (r["src"].get(v["src"]) or {}).get("number"))}
        for k, v in HAND.get(name, {}).items():
            if k not in hand: issues[name].append(f"{v['src']} 조례가 바뀌어 직접 확인한 {k} 값을 다시 확인해야 합니다")
        V = {"region": " ".join(x for x in g if x != "_본청"), "updated": today, "sources": {}, "notes": []}
        z, zu = get("zones"); z = {k: dict(v) for k, v in (z or {}).items()}
        for k, v in hand.get("zones", {}).items(): z.setdefault(k, {}).update(v)
        V["zones"] = {k: v for k, v in z.items() if v.get("bcr") or v.get("far")}
        V["za"] = r.get("za") or (up or {}).get("za")
        V["sunlight"] = hand.get("sunlight") or get("sun")[0]; V["landscape"] = hand.get("landscape") or get("land")[0]
        pk, pu = get("park"); own = bool(pk)
        if not pk: pk = natl_park
        rows = pk["rows"] + (hand.get("parkRows", [])); per = pk["per"]
        if hand.get("parkPer"): per = {**per, **{u: v for u, v in hand["parkPer"].items()}}
        note, basis = r.get("pnote") or (up or {}).get("pnote", ""), "조례" if own else "주차장법 시행령 별표 1"
        if not own:                                      # 시행령을 따르면서 공장만 달리 정한 조례, 별표를 받지 못한 조례
            m = re.search(r"공장(?:\([^)]*\))?[^.]{0,30}?시설면적\s*([\d,]+)\s*(?:제곱미터|㎡)\s*당\s*1대|공장부설주차장의 설치기준은 ([\d,]+)㎡당 1대", note)
            if m and "만제곱미터 이상" not in m[0]: per = {**per, "공장": [int((m[1] or m[2]).replace(",", "")), -1]}
            if re.search(r"(?<!영 )(?<!영」 )별표\s*(?!1(?!\d))\d+[와과] 같다", note) and not any(re.search(r"부설주차장.*설치|별표 ?9", t) and "공장" in x for a in sel[g] for t, x in att.get(a[3], [])): basis += "(조례 별표를 받지 못함)"; issues[name].append("부설주차장 설치기준 별표가 공개 자료에 없음(시행령 값으로 표시)")
        V["parking"] = {"rows": rows, "per": per, "basis": basis, "note": note}
        for k in ("plan", "arch", "park"):
            s = r["src"].get(k); use_up = {"plan": zu, "arch": not r.get("sun") and up, "park": pu}[k]
            if (use_up or not s) and up: s = up["src"].get(k) or s
            if s: V["sources"][k] = {x: s[x] for x in ("name", "number", "promulgated", "effective", "url")}
        uses, uu = get("uses")
        for what, ok in (("건폐율·용적률", len(V["zones"]) >= 10), ("일조", V["sunlight"]), ("조경", V["landscape"]), ("용도 별표", len(uses or {}) >= 10), ("도시계획 조례", "plan" in V["sources"]), ("건축 조례", "arch" in V["sources"]), ("주차장 조례", "park" in V["sources"])):
            if not ok: issues[name].append(what + " 없음")
        empty = [t for a in [x for x in sel[g]] for t, x in att.get(a[3], []) if len(x) < 30 and "삭제" not in t + x]
        if empty: issues[name].append("별표 파일을 읽지 못함: " + ", ".join(empty[:8]) + (f" 등 {len(empty)}개" if len(empty) > 8 else ""))
        laws, cl, tb = list(r["laws"]), list(r["clauses"]), list(r["tables"])
        for extra in (up, prov):                         # 상위 지자체 조례 원문도 함께 보인다
            if extra:
                n = len(laws); laws += extra["laws"]; cl += [[a + n, *b] for a, *b in extra["clauses"]]; tb += [[a + n, *b] for a, *b in extra["tables"]]
        fn = f"{g[0]}_{g[1].lstrip(chr(95))}"
        (out / "regions" / f"{fn}.json").write_text(json.dumps(V, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        own_only = {"region": V["region"], "laws": r["laws"], "clauses": r["clauses"], "tables": r["tables"], "uses": {k: v[:4] + [v[4]] for k, v in (r["uses"] or {}).items()}}
        (out / "regions" / f"{fn}.t.json").write_text(json.dumps(own_only, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        lst.append([g[0], "" if g[1] == "_본청" else g[1], fn, (f"{g[0]}_본청" if (up or prov) else "")])
    for g in regs:                                       # 3) 도 본청의 조항 원문
        if g[1] == "_본청" and g[0][-1] == "도" and "제주" not in g[0]:
            r = raw[g]; (out / "regions" / f"{g[0]}_본청.t.json").write_text(json.dumps({"region": g[0], "laws": r["laws"], "clauses": r["clauses"], "tables": r["tables"], "uses": {}}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "regions" / "list.json").write_text(json.dumps({"updated": today, "regions": sorted(lst)}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (out / "점검.json").write_text(json.dumps({"stats": stats, "issues": issues}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(dict(stats), len(lst)); return issues
def put(uses, z, ok, x, where):
    h, o, e = U.items(x); c = uses.get(z)
    if c is None or len(o) > len(c[2]): uses[z] = [int(ok), h, o, [t for t in e if len(t) < 400 and "관련)" not in t and "공포한 날" not in t][:12], where]
if __name__ == "__main__":
    for k, v in sorted(main(*sys.argv[1:6]).items()): print(k, "|", "; ".join(v))
