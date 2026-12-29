"""원문 머리말의 첨부파일 가운데 검토에 쓰는 별표만 고른다. 사용법: attachments.py 목록(all.txt) 원문폴더 출력(want.json)"""
import re, sys, json, pathlib, select_ord as S
PAT = re.compile(r"별표번호: '(\d+)'\n\s+별표가지번호: '(\d*)'\n\s+별표구분: '([^']*)'\n\s+제목: '(.*?)'\n\s+파일형식: '([^']*)'\n\s+파일링크: '([^']+)'", re.S)
def wanted(a):
    t = a["title"]
    if a["k"] not in ("plan", "arch", "park", "livestock", "landscape") or a["f"] not in ("hwp", "hwpx", "pdf", "txt"): return False
    if re.search(r"별지|삭제|신청서|대장|요금|표지|영수|수수료|서약|청구서|의견서|증명|무상사용|과징금|과태료|이행강제금|관리카드|반환|안내판|통지|동의서|명부|위임", t): return False
    b = re.sub(r"\(.*|\[.*?\]|<.*?>|「.*?」|별표|\d+|\s", "", t)
    if a["k"] == "arch" and b and not re.search("공지|가설|이격|거리|조경|높이|일조|^~$", b): return False
    if a["k"] == "park" and b and (not re.search("부설|설치대상|설치기준|시설물|기계식|^~$", b) or re.search("배치기준|주차구획|주차선|노외|노상", b)): return False
    return a["k"] not in ("livestock", "landscape") or bool(re.search("제한|구역|거리|대상|심의", b))
def collect(listing, md):
    _, sel = S.pick([l for l in listing if l]); out = []
    for r, v in sel.items():
        for k, t, n, p in v:
            for m in PAT.finditer((pathlib.Path(md) / p).read_text(encoding="utf-8").split("\n---", 1)[0]):
                a = dict(r="/".join(r), k=k, t=t, n=n, p=p, title=re.sub(r"\s+", " ", m[4]), f=m[5], u=m[6])
                if wanted(a): out.append(a)
    # 저장소에 적힌 파일 번호로는 받아지지 않아 사람이 찾은 별표
    extra = [a for a in json.loads((pathlib.Path(__file__).parent / "추가별표.json").read_text(encoding="utf-8")) if any(x["p"] == a["p"] for x in out) or any(a["p"] == q[3] for v in sel.values() for q in v)]
    drop = {"150829463", "170359971", "142178541"}
    return [a for a in out if re.search(r"flSeq=(\d+)", a["u"])[1] not in drop] + extra
if __name__ == "__main__":
    L = open(sys.argv[1], encoding="utf-8").read().split("\n"); W = collect(L, sys.argv[2])
    json.dump(W, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False); print("별표", len(W))
