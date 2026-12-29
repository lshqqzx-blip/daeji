"""조례 본문에서 검토에 쓰는 값을 읽는다. 읽지 못하면 비워 두고 이유를 남긴다."""
import re
ZONES = ["제1종전용주거지역","제2종전용주거지역","제1종일반주거지역","제2종일반주거지역","제3종일반주거지역","준주거지역","중심상업지역","일반상업지역","근린상업지역","유통상업지역","전용공업지역","일반공업지역","준공업지역","보전녹지지역","생산녹지지역","자연녹지지역","보전관리지역","생산관리지역","계획관리지역","농림지역","자연환경보전지역"]
# 국토계획법 시행령 제84조·제85조의 상한과 용적률 하한. 읽은 값이 이 범위를 벗어나면 잘못 읽은 것으로 보고 버린다.
BCR = [50,50,60,60,50,70,90,80,70,80,70,70,70,20,20,20,20,20,40,20,20]
FAR = [(50,100),(50,150),(100,200),(100,250),(100,300),(200,500),(200,1500),(200,1300),(200,900),(200,1100),(150,300),(150,350),(150,400),(50,80),(50,100),(50,100),(50,80),(50,80),(50,100),(50,80),(50,80)]
def meta(t, k):
    m = re.search(rf"^{k}: *'?([^'\n]*)'?", t, re.M); return m[1].strip() if m else ""
def articles(t):
    """[(조번호, 제목, 본문)]. 부칙은 뺀다."""
    body = t.split("\n---", 1)[-1]
    out, cut = [], re.search(r"^#+ *부칙", body, re.M)
    if cut: body = body[:cut.start()]
    if len(re.findall(r"^#+ 제\d+조", body, re.M)) < 5: body = re.sub(r"^(제\d+조(?:의\d+)?) *\(([^)\n]*)\)", r"##### \1 (\2)\n", re.sub(r"^```.*$", "", body, flags=re.M), flags=re.M)
    parts = re.split(r"^#+ (제\d+조(?:의\d+)?) *(?:\((.*)\))? *$", body, flags=re.M)
    for i in range(1, len(parts), 3):
        out.append((parts[i], (parts[i+1] or "").strip(), re.sub(r"^#+ .*$", "", parts[i+2], flags=re.M).strip()))
    return out
def clean(s):
    s = re.sub(r"[<〈《\[(（][^<>〈〉()\[\]]*(개정|신설|삭제|이동|종전|단서)[^<>〈〉()\[\]]*[>〉》\])）]", "", s)
    return re.sub(r"[ \t]+", " ", s)
bare = lambda s: re.sub(r"[\s·ㆍ․,]", "", s)
def number(s):
    s = re.sub(r"[\s,]", "", s)
    m = re.fullmatch(r"(?:(\d*)천)?(\d*)(?:백)?", s)
    if not m: return None
    if "백" in s: return (int(m[1] or 1) * 1000 if "천" in s else 0) + int(m[2] or 1) * 100
    return (int(m[1] or 1) * 1000 if "천" in s else 0) + int(m[2] or 0)
PCT = r"(?:100분의\s*([\d,천백]+)|([\d,천백]+(?: \d+)?)\s*(?:퍼센트|%|％|프로))"
def pcts(s): return [v for v in (number(a or b) for a, b in re.findall(PCT, s)) if v]
def ratio(text, i, kind):
    """용도지역 i 줄의 비율과 단서. 여러 값이면 첫 값을 기준으로 하고 나머지는 단서로 남긴다."""
    z, pat = ZONES[i], None
    name = z[:-2].replace("제1종", r"제?\s*1\s*종\s*").replace("제2종", r"제?\s*2\s*종\s*").replace("제3종", r"제?\s*3\s*종\s*")
    name = name
    name = name.replace("보전", "보[전존]")
    name = re.sub(r"(전용|일반|중심|근린|유통|보\[전존\]|생산|자연|계획)(?=(주거|상업|공업|녹지|관리))", r"\1\\s*", name) + r"\s*지(?:역)?"
    if z == "일반공업지역" or z == "일반상업지역" or z == "농림지역": name = r"(?<!종)(?<!종 )" + name
    for m in re.finditer(rf"^\s*(?:[①-⑳]\s*)?(?:\d+(?:의\d+)?\s*[.)]|[가-하]\s*[.)]|-)?\s*(?:법 제36조[^:\n]{{0,60}})?{name}\s*(?:안에서는?|에서는?|의 경우)?\s*(?:\([^)\n]*\))?\s*[:：;은는]?\s*(.*(?:\n(?!\s*(?:\d+(?:의\d+)?\s*[.)]|[①-⑳]|#)).*)*)", text, re.M):
        vals = pcts(m[1])
        if vals: return vals[0], re.sub(r"\s+", " ", m[1]).strip(), vals
    return None
def pick_article(arts, want, drop=r"(?<!및 )완화|강화|기타|그\s*밖|특례|농지|경관|취락|방화|지구단위|공장|방재|개발진흥|보호|녹지지역|가설|적용기준"):
    c = [a for a in arts if re.search(want, bare(a[1])) and not re.search(drop, a[1])]
    hits = lambda a: sum(bare(z) in bare(a[2]) for z in ZONES)
    c = sorted(c or [a for a in arts if want.strip("의") in bare(a[1])], key=hits, reverse=True)
    return c[0] if c and hits(c[0]) >= 10 else None
def ratio_tables(texts):
    """건폐율·용적률을 조문이 아니라 별표에 적은 조례 (울산, 창원). texts=[(제목, 글자)]"""
    out = {}
    for ti, x in texts:
        head = re.sub(r"\s", "", ti + x[:200])
        kinds = [k for k, w in (("bcr", "건폐율"), ("far", "용적률")) if w in head]
        if not kinds or re.search("완화|취락|공원|주상복합|주거복합", ti): continue
        for l in x.split("\n"):
            for i, z in enumerate(ZONES):
                m = re.search(r"\s*".join(z) + r"\s*[|:：]\s*(.*)", l)
                if not m or i in (11, 7, 3, 4, 2) and re.search(r"준\s*$", l[:m.start()]): continue
                cells = [c.strip() for c in m[1].split("|")]
                v = [number(re.sub(r"(?:퍼센트|%).*", "", c)) for c in cells] if len(kinds) == 2 else pcts(m[1])[:1]
                for k, n in zip(kinds, v):
                    lo, hi = (1, BCR[i]) if k == "bcr" else FAR[i]
                    if n and lo <= n <= hi and k not in out.setdefault(z, {}):
                        out[z][k] = n
                        if "다만" in m[1]: out[z][k + "Note"] = m[1].strip()[:400]
    return out if len(out) >= 10 else {}
def zones(t):
    t = re.sub(r"농[ \t]+림[ \t]+지[ \t]+역", "농림지역", t); t = re.sub(r"(\d)\s*센트", r"\1퍼센트", t)
    t = re.sub(r"[ \t](?=\d{1,2}\. ?(?:" + "|".join(ZONES) + r") ?:)", "\n", t)
    arts, out, miss = articles(clean(t)), {}, []
    b, f = pick_article(arts, "건폐율"), pick_article(arts, "용적률|용적율")
    for i, z in enumerate(ZONES):
        r = {}
        for key, art, lo, hi in (("bcr", b, 1, BCR[i]), ("far", f, FAR[i][0], FAR[i][1])):
            got = ratio(art[2], i, key) if art else None
            if art and not got:  # 용도지역 이름에 오타가 있으면 앞뒤 호 번호로 찾는다
                m = re.search(rf"^\s*{i+1}\s*\.\s*(\S[^\n]*)", art[2], re.M)
                if m and bare(z)[-4:-2] in bare(m[1])[:14] and pcts(m[1]) and not any(bare(o) in bare(m[1]) for o in ZONES): got = (pcts(m[1])[0], m[1].strip(), pcts(m[1]))
            if not got: miss.append(f"{key} {z}"); continue
            v, line, vals = got
            if not lo <= v <= hi: miss.append(f"{key} {z} 범위 밖 {v}: {line[:60]}"); continue
            r[key] = v
            if len(vals) > 1 or "다만" in line: r[key + "Note"] = line[:400]
        out[z] = r
    return out, miss, (b and b[0]), (f and f[0])
M2 = r"([\d,천백]+)\s*(?:제곱미터|㎡)"
def sunlight(t):
    """정북일조. steps=[[높이 이하, 띄울 거리]], 그 위는 높이×aboveRatio. 못 읽으면 None."""
    for a in articles(clean(t)):
        if "일조" not in a[1]: continue
        for b in re.split(r"[①-⑳]", re.sub(r"\s+", "", a[2])):
          s = []
          for m in re.finditer(r"(\d+)미터이하(?:인|의)?(?:건축물의?)?(?:각)?부분(?:의높이)?[은:：,]*(?:정북방향의?)?(?:인접)?(?:대지)?경?계?선?(?:으로)?(?:부터|에서)?([\d.]+)미터(?:이상)?", b): s.append([int(m[1]), float(m[2])])
          up = re.search(r"(\d+)미터(?:를)?(?:초과|넘)하?(?:는|인)?(?:각)?(?:건축물의?)?(?:각)?부분(?:의높이)?[은는:：,]*[^.]{0,60}?(?:2분의?1|1/2|½)|(\d+)미터(?:를)?초과하는건축물[은는:：][^.]{0,60}?(?:2분의?1|1/2)", b)
          if s and up:
              s = sorted({x[0]: x for x in s}.values()); r = {"steps": s, "aboveRatio": .5, "article": a[0]}
              if s[-1][0] != int(up[1] or up[2]): continue
              if re.search(r"아파트[는의경우]*[^.]{0,12}3분의2", b): r["apt"] = "아파트는 높이의 3분의 2 이상"
              return r
    return None
def landscape(t):
    """대지의 조경. byFloorArea=[[연면적 이상, %]], 200~300㎡ 대지의 %는 조례에 없으면 시행령 10%."""
    for a in articles(clean(t)):
        if "조경" not in a[1] or re.search(r"식재|공작물|옥상|특례|완화|지구", a[1]): continue
        rows, factory, first = [], False, a[2].split("②")[0]
        for l in first.split("\n"):
            if re.search(r"공장|물류시설|공항|역시설", l): factory = True
            l = re.sub(r"\([^()]*\)", "", l)
            if re.search(r"녹지지역|이적지|개발제한|미만인?\s*(?:의\s*)?대지|대지\s*면적\s*[\d천백]+제곱미터\s*미만|이상인\s*대지", l) and not re.search(r"연\s*면적", l): continue
            m = re.match(r"\s*(\d+|[가-하])[.)]\s*((?:건축물의\s*)?(?:건축\s*)?(?:연\s*면적|전체\s*면적|[\d,천]+\s*제곱미터)[^:：]*?)(?:[:：]|(?:은|는|에는)(?=\s*(?:그\s*|해당\s*)?대지))\s*(?:그\s*|해당\s*)?(?:대지\s*면적의?\s*)?(.*)$", l)
            if not m or not pcts(m[3]) or (factory and not m[1].isdigit()):
                if not factory and re.match(r"\s*\d+[.)]", l) and pcts(l) and "이상" in l: rows.append([-1, l.strip()[:90]])
                continue
            if "면적" not in m[2] and "연면적" not in first: continue
            c = re.sub(r"\([^)]*\)", "", m[2]); lo = re.search(M2 + r"\s*(?:이상|초과)", c)
            if not lo and not re.search(r"미만|이하|그\s*밖|기타", c): continue
            rows.append([number(lo[1]) if lo else 0, pcts(m[3])[0]])
        if any(r[0] == -1 for r in rows): return {"fail": [r[1] for r in rows if r[0] == -1]}
        rows.sort(reverse=True)
        los = [r[0] for r in rows]
        if len(rows) >= 2 and len(set(los)) == len(los) and [r[1] for r in rows] == sorted([r[1] for r in rows], reverse=True):
            b = re.sub(r"\s+", "", a[2]); m = re.search(r"(?:300|3백)제곱미터미만인?(?:의)?대지에[^.]*?(?:100분의([\d.]+)|([\d.]+)퍼센트)", b)
            v = float(m[1] or m[2]) if m else 10
            if v > 10: v, m = 10, None
            return {"minSite": 200, "smallSite": 300, "smallPercent": v, "smallBy": "조례" if m else "시행령", "byFloorArea": rows, "article": a[0]}
    return None
# 사이트의 계획용도 목록(web-src/src/uses.js)
USES = ["단독주택","다중주택","다가구주택","공관","공동주택","아파트","연립주택","다세대주택","기숙사","제1종 근린생활시설","제2종 근린생활시설","문화 및 집회시설","종교시설","판매시설","운수시설","의료시설","교육연구시설","노유자시설","수련시설","운동시설","업무시설","오피스텔","숙박시설","위락시설","공장","창고시설","위험물 저장 및 처리시설","자동차 관련 시설","동물 및 식물 관련 시설","자원순환 관련 시설","교정시설","국방·군사시설","방송통신시설","발전시설","묘지 관련 시설","관광 휴게시설","장례시설","야영장 시설"]
PK = {"다중주택": "단독주택", "공관": "단독주택", "공동주택": "공동주택", "아파트": "공동주택", "연립주택": "공동주택", "다세대주택": "공동주택", "장례시설": "장례", "기숙사": "기숙사", "노유자시설": "노유자", "자원순환 관련 시설": "자원순환", "국방·군사시설": "국방", "위험물 저장 및 처리시설": "위험물", "관광 휴게시설": "관광휴게", "야영장 시설": "야영장"}
def parking_rows(t):
    """부설주차장 설치기준 표 → [[시설물, 기준]]"""
    rows, L = [], t.split("\n")
    for l in L[next((i for i, l in enumerate(L) if "위락" in l and " | " in l), 0):]:  # 여러 별표가 한 파일에 든 경우 이 표부터 읽는다
        if re.match(r"\s*(?:※|\[?<?\s*비\s*고)", l) and len(rows) >= 3: break
        c = [x.strip() for x in l.split(" | ") if x.strip()]
        if len(c) < 2: continue
        if re.fullmatch(r"\d+[.\-의]?\d*\.?", c[0]) and len(c) > 2: c = c[1:]
        f, s = c[0], " ".join(c[1:])
        if re.search(r"^시\s*설\s*물|설\s*치\s*기\s*준$|^구\s*분", f): continue
        rows.append([f, s])
    if len(rows) < 3 and (m := re.search(r"1\.\s*위락시설", t)):   # 표가 한 문단으로 풀린 별표
        cut = [re.split(r"\s*○|\s(?=시설면적)", x, maxsplit=1) for x in re.split(r"\s(?=\d+(?:-\d)?\.\s)", t[m.start():])]
        rows = [[c[0].strip(), c[1].strip()] for c in cut if len(c) == 2]
    return rows
PER = r"(?:시설\s*면적|전용\s*면적|연\s*면적|면적)?\s*(?:의\s*합계)?\s*([\d,.]+)\s*(?:㎡|m²|m2|M2|제곱미터|평방미터)\s*(?:당|마다)\s*(?:1|한)\s*대"
def parking(rows):
    """계획용도 → [시설면적 ㎡당 1대, 행 번호]. 면적만으로 셈하지 않는 용도는 [None, 행 번호]."""
    per, other = {}, None
    strip = lambda f: re.sub(r"\([^()]*(?:\([^()]*\)[^()]*)*\)|\[[^\]]*\]", "", re.sub(r"\(([^()]*?)포함([^()]*)\)", r" \1 ", f))
    facs = [bare(strip(f)) for f, _ in rows]
    for i, f in enumerate(facs):
        if re.search(r"그밖[에의]?(?:의)?(?:건축|시설|용도)|기타(?:의)?(?:건축|시설)", f): other = i
    for u in USES:
        k = bare(PK.get(u, u)); hit = None
        for i, f in enumerate(facs):
            if i == other or not re.search(k, f): continue
            only = re.search(k + r"중", f)
            if only and u != "방송통신시설": continue
            if u == "기숙사" and re.search(r"기숙사(?:는|를)?제외", f): continue
            hit = i; break
        if hit is None and u in ("제1종 근린생활시설", "제2종 근린생활시설"): hit = next((i for i, f in enumerate(facs) if "근린생활시설" in f and not re.search(r"근린생활시설중", f)), None)
        if hit is None and "장례" in k: hit = next((i for i, f in enumerate(facs) if "장례" in f), None)
        if hit is None: hit = other
        if hit is None: continue
        s = rows[hit][1]; n = None
        if u not in ("단독주택", "다중주택", "공관", "다가구주택", "공동주택", "아파트", "연립주택", "다세대주택", "오피스텔", "운동시설") or (u == "운동시설" and not re.search("홀당|타석", s)):
            kw = re.escape(bare(u)); sb = re.sub(r"\s+", "", s)
            m = re.search(kw + r"[^\d]{0,14}?" + PER, sb) if hit != other else None
            m = m or re.search(PER, sb)
            if m: n = float(m[1].replace(",", "")); n = int(n) if n == int(n) else n
            if n is not None and not 20 <= n <= 1000: n = None
        per[u] = [n, hit]
    return per
