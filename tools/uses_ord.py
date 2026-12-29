"""용도지역별 '건축할 수 있는(없는) 건축물' 별표나 조문을 [용도 분류 번호, 조항 원문] 목록으로 나눈다. 가부 판정은 사이트(permit.js)가 한다."""
import re
from parse_ord import ZONES as Z21, articles
ZONES = Z21 + ["자연취락지구", "보호취락지구"]
# 건축법 시행령 별표 1의 호 번호와 이름
CATS = {1:"단독주택",2:"공동주택",3:"제1종근린생활시설",4:"제2종근린생활시설",5:"문화및집회시설",6:"종교시설",7:"판매시설",8:"운수시설",9:"의료시설",10:"교육연구시설",11:"노유자시설",12:"수련시설",13:"운동시설",14:"업무시설",15:"숙박시설",16:"위락시설",17:"공장",18:"창고시설",19:"위험물저장및처리시설",20:"자동차관련시설",21:"동물및식물관련시설",22:"자원순환관련시설",23:"교정시설",24:"방송통신시설",25:"발전시설",26:"묘지관련시설",27:"관광휴게시설",28:"장례시설",29:"야영장시설",30:"국방군사시설"}
ALIAS = {"제1종근린":3,"제2종근린":4,"일종근린":3,"문화·집회":5,"교육연구및복지":10,"노유자":11,"위험물저장":19,"위험물처리":19,"자동차관련":20,"동물및식물":21,"동·식물":21,"동식물":21,"분뇨":22,"쓰레기":22,"자원순환":22,"고물상":22,"교정및군사":23,"교정":23,"국방":30,"군사시설":30,"방송통신":24,"통신시설":24,"발전":25,"묘지관련":26,"관광휴게":27,"장례식장":28,"야영장":29,"판매및영업":7,"근린생활시설":None}
sp = lambda s: r"\s*".join(map(re.escape, s))
ZRE = "|".join(sp(z) for z in ZONES)
HEAD = re.compile(rf"({ZRE})\s*(?:\([^)]*\))?\s*(?:안|내)?\s*에\s*(?:서)?\s*(?:의)?\s*(?:지을|건\s*축\s*(?:할|하여서는|을)?)\s*(?:수)?\s*(있|없|아니|안)(?=\s*(?:는\s*건|다|된|한|됨|음))")
MARK = re.compile(r"^\s*(?:[가-하]\s*[.．)]|\d{1,2}(?:의\d)?\s*[.．]|[가-힣]?\(\d+\)|\d+\)|[①-⑳]|[-ㆍ○●◦□※])")
REF = re.compile(r"별\s*표\s*1?\s*(?:\([^)]*\))?\s*(?:의|에\s*따른|,)?\s*제\s*(\d+)\s*(?:호\s*(?:의\s*(\d))?|조?(?=\s*의\s*[가-힣]))")
REFZ = re.compile(rf"\n\s*[가-하\d]+\s*\.\s*({'|'.join(sp(z) for z in Z21)})\s*(?:안)?\s*에서\s*건축할\s*수\s*있는\s*(?=건축물)")
def refs(t):
    """'제2종일반주거지역에서 건축할 수 있는 건축물'처럼 다른 용도지역의 목록을 그대로 쓰는 항목 → 그 용도지역 이름들"""
    return [re.sub(r"\s", "", m[1]) for m in REFZ.finditer(t)]
def sections(t):
    t = REFZ.sub(lambda m: "\n" + m[1] + "에서 허용되는 ", t); out = []
    for m in HEAD.finditer(t):
        z = re.sub(r"\s", "", m[1])
        if out and out[-1][0] == z: continue
        out.append((z, m[2] == "있", m.start()))
    return [(z, ok, t[s:out[n+1][2] if n+1 < len(out) else len(t)]) for n, (z, ok, s) in enumerate(out)]
def body_sections(md):
    """별표가 아니라 조문에 적은 조례. 한 조문이 여러 용도지역을 다루면 sections로 나눈다."""
    out = []
    for no, title, body in articles(md):
        if len(body) < 60: continue
        zs = [z for z in ZONES if re.search(sp(z), title)]
        if len(zs) == 1 and re.search(r"건축|행위", title) and not re.search("건폐율|용적률|가설|층수", title):
            paras = [q for q in re.split(r"(?m)^(?=[①-⑳])", body) if q.strip()]
            if len(paras) > 1 and (best := max(paras, key=lambda q: len(REF.findall(q)))) and re.search(r"건축할\s*수\s*(?:있|없)", best): body = best
            head = re.split(r"\n\s*(?:1\.|가\.)", body, maxsplit=1)[0]
            bad = re.search(r"수\s*없|아니\s*(?:된|한)|안\s*된", title + head)
            out.append((zs[0], not bad, body, no))
        else:
            out += [(z, k, x, no) for z, k, x in sections(body) if len(x) > 60 and REF.search(x)]
    return out
def cat(line):
    m = REF.search(line)
    if m and m.start() > 60: return None
    rest = re.sub(r"[\s]", "", line[m.end() if m else 0:])[:46]; rest0 = re.sub(r"[ㆍ․·,]", "", rest)
    if not m: rest0 = re.sub(r"^(?:[가-하][.．)]|\d{1,2}[.．)])", "", rest0)[:14]
    best = None
    for n, c in CATS.items():
        i = rest0.find(c)
        if i >= 0 and (best is None or i < best[0]): best = (i, n)
    for a, n in ALIAS.items():
        i = rest0.find(re.sub("·", "", a))
        if n and i >= 0 and (best is None or i < best[0]): best = (i, n)
    if best and (m or best[0] <= 2): return best[1]
    if m: n = int(m[1]); return 30 if n == 23 and m[2] == "2" else n if n in CATS else None
    return None
MULTI = re.compile("제\\s*\\d+\\s*호(?:의\\s*2)?\\s*(?:의|에\\s*따른)\\s*(" + "|".join(sp(c) for c in CATS.values()) + ")")
def cats(line):
    """한 항목에 여러 분류를 묶어 적은 경우 모두 찾는다. 괄호 안과 '다만' 뒤는 보지 않는다."""
    c = cat(line)
    if not c: return []
    plain = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "", re.split(r"다만|단,|제외", line)[0]); more = [n for m in MULTI.finditer(plain) for n, k in CATS.items() if re.sub(r"\s", "", m[1]) == k]
    return list(dict.fromkeys([c] + more))
def level(l):
    """항목 기호의 종류: 가. / 1. / (1) / 1) / ①"""
    for k, r in (("가", r"[가-하]\s*[.．]"), ("1", r"\d{1,2}(?:의\d)?\s*[.．]"), ("(1)", r"\(\d+\)"), ("(가)", r"\([가-하]\)"), ("1)", r"\d+\)"), ("가)", r"[가-하]\)"), ("①", r"[①-⑳]"), ("-", r"[-ㆍ○●◦□]")):
        if re.match(r"\s*" + r, l): return k
    return ""
def items(x):
    """→ (머리말 조건, [[분류, 원문]], [기타 단서])"""
    x = re.sub("[\ue000-\uf8ff\U000f0000-\U000fffff“”‘’]", "", x)
    x = re.sub(r"[ \t|]+(?=(?:[가-하]|\d{1,2})\s*[.．]\s*(?:「|『|<|｢|건축법|영 |별표|우리|도시|조례|건축할))", "\n", x)  # 줄바꿈 없이 이어 쓴 별표
    L = [re.sub(r"\s+", " ", l).strip() for l in x.split("\n")]; L = [l for l in L if l]
    head, out, etc, last, sub, ltype = [], [], [], None, False, ""
    for n, l in enumerate(L):
        if re.fullmatch(r"[\s|\[\]<>〈〉【】별표\d의.\-]*", l) or re.match(r"[\[【〔<［]\s*별\s*표", l): last = None; continue
        kind = level(l)
        if last is not None and kind and kind != ltype and (sub or re.search(r"[:：]$|다음|각\s*(?:목|호)", last[1][-70:])) and "건축할 수" not in l:  # "다음 각 목" 아래의 세부 항목
            sub = True; last[1] += " " + l; continue
        c = cats(l) if n else []
        if c: last = [c[0] if len(c) == 1 else c, re.sub(MARK, "", l, count=1).strip()]; out.append(last); sub = False; ltype = kind or ltype; continue
        if n == 0 or re.match(r"\s*(?:\d+\s*[.．]|※|[①-⑳]).{0,80}건축할\s*수\s*(?:있|없)는", l) or re.search(r"건축할 수 (?:있|없)|각\s*(?:목|호)의|조례(?:가|로|에|의)|해당하는 건축물", l) and not last or re.match(r"\s*\d+\.\s*(?:「?국토|영|시행령|법|도시|조례|건축할|제\d+조|군|시)", l):
            if "층" in l: head.append(l)
            last = None; continue
        if last is not None and not re.match(r"\s*(?:※|비고|\d+\.|[가-하]\.)", l): last[1] += " " + l; continue
        if last is not None and re.match(r"\s*[가-하]\.", l) and (sub or re.search(r"[:：]$|다음|각 목", last[1][-60:])): sub = True; last[1] += " " + l; continue
        if re.fullmatch(r"[^가-힣]*(?:단[,.]?\s*)?\d층\s*이하.{0,40}", l): head.append(l); continue
        if len(l) > 12: etc.append(l)
        last = None
    return head, out, etc
