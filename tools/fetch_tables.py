"""조례 별표 파일을 국가법령정보센터에서 받는다. 저장소에 적힌 파일 번호가 옛것이면 조례 화면에서 지금 번호를 찾는다.
사용법: fetch_tables.py want.json 저장폴더 원문폴더"""
import json, re, subprocess, pathlib, sys, threading, urllib.parse, html, concurrent.futures as c
W = json.load(open(sys.argv[1])); D = pathlib.Path(sys.argv[2]); D.mkdir(exist_ok=True); MD = pathlib.Path(sys.argv[3])
pages, locks, L = {}, {}, threading.Lock()
# 접속 맺기가 자주 실패하는 서버라 한 번 맺은 연결을 계속 쓴다.
import requests
T = threading.local()
seen = {"ok": 0, "fail": 0}
def curl(url, path, n=25):
    for _ in range(n):
        if not seen["ok"] and seen["fail"] >= 60: return b""   # 서버에 아예 닿지 않으면 더 기다리지 않는다
        if not hasattr(T, "s"): T.s = requests.Session(); T.s.headers["User-Agent"] = "Mozilla/5.0"
        try:
            r = T.s.get(url, timeout=(3, 40))
            seen["ok"] += 1
            if r.status_code == 200: path.write_bytes(r.content); return r.content
        except requests.RequestException: seen["fail"] += 1; del T.s
    return b""
def seq(p): return re.search(r"일련번호: '(\d+)'", (MD / p).read_text(encoding="utf-8"))[1]
def current(p):
    with L: lk = locks.setdefault(p, threading.Lock())
    with lk:
        if p not in pages:
            s = seq(p); b = curl(f"https://www.law.go.kr/LSW/ordinInfoR.do?ordinSeq={s}&vSct=*", D / f"page_{s}.html").decode("utf-8", "ignore")
            pages[p] = [(m[1], re.sub(r"\s+", "", urllib.parse.unquote_plus(m[2]))) for m in re.finditer(r"flDownload\.do\?gubun=[A-Z]*&flSeq=(\d+)&flNm=([^\"'\s>]*)", html.unescape(b))]
    return pages[p]
def one(a):
    i = re.search(r"flSeq=(\d+)", a["u"])[1]; o = D / f"{i}.{a['f']}"; tmp = D / f"{i}.part"
    if o.exists(): return
    b = curl(f"https://www.law.go.kr/flDownload.do?gubun=ELIS&flSeq={i}", tmp)
    bad = lambda b: len(b) < 200 or b.lstrip()[:7] == b"<script"
    if bad(b):
        want = re.sub(r"\s+", "", urllib.parse.unquote_plus(a["u"].split("flNm=")[-1]))
        norm = lambda x: re.sub(r"\[[^\]]*\]|별표\s*\d*(?:의\d+)?|[\s\W_]", "", x)
        cur = current(a["p"]); hit = [s for s, n in cur if n == want] or [s for s, n in cur if norm(n) and norm(n) == norm(want)]
        num = lambda x: (re.findall(r"별표(\d+(?:의\d+)?)", x) or [""])[0]
        same = [s for s, n in cur if num(n) and num(n) == num(want)]
        if not hit and len(same) == 1: hit = same
        if not hit and cur and all("엘리스" in n for _, n in cur):  # 화면에 파일 이름이 없으면 순서로 찾는다
            head = (MD / a["p"]).read_text(encoding="utf-8").split("\n---", 1)[0]
            order = re.findall(r"파일링크: '[^']*flSeq=(\d+)", head)
            if len(order) == len(cur): hit = [cur[order.index(i)][0]]
        hit = [i] + hit
        for s in hit:
            b = curl(f"https://www.law.go.kr/flDownload.do?gubun=&flSeq={s}", tmp)
            if not bad(b): break
    if bad(b): print("FAIL", i, a["r"], a["n"], a["title"], flush=True); return
    tmp.rename(o)
with c.ThreadPoolExecutor(12) as x: list(x.map(one, W))
print("DONE", seen, flush=True)
