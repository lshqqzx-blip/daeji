"""국토계획법 시행령 별표 2~23의2를 사이트용 자료로 만든다. 사용법: national_uses.py 글자.json 목록.txt 공포번호 시행일 출력.json"""
import sys, re, json, uses_ord as U
T = json.load(open(sys.argv[1], encoding="utf-8")); out = {}
for l in open(sys.argv[2], encoding="utf-8").read().split("\n"):
    no, sub, title, seq = l.split("\t"); z, ok, x = U.sections(T[seq])[0]
    a, b = (re.split(r"\s2\.\s+(?=도시|지역\s|특별)", x, maxsplit=1) + [""])[:2]
    h, must, e = U.items(a); h2, may, e2 = U.items("2. " + b) if b else ([], [], [])
    out[z] = {"no": f"별표 {int(no)}" + (f"의{int(sub)}" if int(sub) else ""), "ok": int(ok), "head": h, "must": must, "may": may, "etc": e + e2}
    print(z, no, ok, len(must), len(may), len(e), len(e2))
json.dump({"number": sys.argv[3], "effective": sys.argv[4], "zones": out}, open(sys.argv[5], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
