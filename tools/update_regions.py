"""바뀐 조례가 있는 지역만 다시 만든다. 저장소의 Actions가 매일 실행한다.
사용법: update_regions.py regions폴더 [작업폴더]
별표를 받지 못하면 조례 본문에서 읽는 값만 바꾸고 별표에서 온 값(주차, 용도)은 앞의 자료를 둔다. 읽은 값이 갑자기 줄면 전부 그대로 둔다.
두 경우 모두 checked.json에 적고 다음 날 다시 시도한다."""
import sys, json, hashlib, subprocess, pathlib, re, datetime, tempfile, urllib.request, urllib.parse, time, concurrent.futures as cf
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import select_ord as S, compile as C, attachments as A
REPO, RAW, MAX = "https://github.com/legalize-kr/ordinance-kr", "https://raw.githubusercontent.com/legalize-kr/ordinance-kr/main/", 80
fname = lambda g: f"{g[0]}_{g[1].lstrip('_')}"
is_city = lambda g: g[0] in C.METRO or g[0].startswith("전남광주")
def tree(work):
    d = work / "tree"
    if not d.exists(): subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "--depth", "1", REPO, str(d)], check=True)
    out = subprocess.run(["git", "-C", str(d), "ls-tree", "-r", "-z", "HEAD"], check=True, capture_output=True).stdout.decode("utf-8")
    return {l.split("\t", 1)[1]: l.split()[2] for l in out.split("\0") if l}
def digest(items, sha): return hashlib.sha1("\n".join(sorted(f"{p} {sha[p]}" for *_, p in items)).encode()).hexdigest()
def fetch(p, md):
    f = md / p
    for i in range(4):
        try:
            with urllib.request.urlopen(RAW + urllib.parse.quote(p), timeout=20) as r: b = r.read()
            f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b); return True
        except OSError: time.sleep(1 + i)
    return False
def same(a, b): return {k: v for k, v in a.items() if k != "updated"} == {k: v for k, v in b.items() if k != "updated"}
def keep_tables(new, old, nt, ot):
    """별표를 받지 못한 지역: 본문 값은 새 조례로, 별표 값은 앞의 자료로."""
    if new and old: new["parking"] = old["parking"]
    idx = {l["name"]: i for i, l in enumerate(nt["laws"])}; names = [l["name"] for l in ot["laws"]]
    new_names = [l["name"] for l in nt["laws"]]; at = lambda i: i if new_names[i:i+1] == [names[i]] else idx[names[i]]
    nt["tables"] = [[at(i), *r] for i, *r in ot["tables"] if names[i] in idx]; nt["uses"] = ot["uses"]
def main(regions, work):
    regions, work = pathlib.Path(regions), pathlib.Path(work); work.mkdir(parents=True, exist_ok=True)
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
    sha = tree(work); regs, sel = S.pick(list(sha)); state = json.loads((regions / "state.json").read_text(encoding="utf-8"))
    if len(regs) < 200: raise SystemExit(f"목록이 이상합니다: {len(regs)}개 지역")
    now = {fname(g): digest(sel[g], sha) for g in regs}; changed = [g for g in regs if state.get(fname(g)) != now[fname(g)]][:MAX]
    todo = set(changed)
    for g in changed:                                    # 광역시 조례가 바뀌면 그 값을 쓰는 자치구도 다시 만든다
        if g[1] == "_본청" and is_city(g): todo |= {h for h in regs if h[0] == g[0] and (g[0] in C.METRO or h[1] in C.GU5)}
    print("바뀐 지역", len(changed), "다시 만들 지역", len(todo), [fname(g) for g in changed][:20], flush=True); stale = {}
    if todo:
        need = todo | {h for h in regs if h[1] == "_본청" and any(h[0] == g[0] for g in todo)}
        paths = [o[3] for g in need for o in sel[g]]; md, att, out = work / "md", work / "att", work / "out"
        with cf.ThreadPoolExecutor(16) as x: got = dict(zip(paths, x.map(lambda p: fetch(p, md), paths)))
        lost = [p for p, ok in got.items() if not ok]
        if lost: raise SystemExit(f"조례 원문 {len(lost)}건을 받지 못해 멈춥니다: {lost[:3]}")
        W = A.collect(paths, md); want, txt, lst = work / "want.json", work / "txt.json", work / "all.txt"
        want.write_text(json.dumps(W, ensure_ascii=False), encoding="utf-8"); lst.write_text("\n".join(paths), encoding="utf-8")
        log = subprocess.run([sys.executable, str(HERE / "fetch_tables.py"), str(want), str(att), str(md)], capture_output=True, text=True, timeout=2400).stdout; print(log[-300:])
        subprocess.run([sys.executable, str(HERE / "tables_text.py"), str(att), str(txt)], check=True); C.main(lst, md, txt, want, out)
        T = json.loads(txt.read_text(encoding="utf-8")); miss = {}
        for a in W:
            if a["t"] == "조례" and re.search(r"flSeq=(\d+)", a["u"])[1] not in T: miss.setdefault(a["r"], []).append(a["n"] + " " + a["title"][:40])
        known = json.loads((HERE / "못받는별표.json").read_text(encoding="utf-8")) if (HERE / "못받는별표.json").exists() else []
        load = lambda p: json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
        for g in todo:
            f, why = fname(g), [m for m in miss.get("/".join(g), []) if m not in known]
            new, old, nt, ot = load(out / "regions" / f"{f}.json"), load(regions / f"{f}.json"), load(out / "regions" / f"{f}.t.json"), load(regions / f"{f}.t.json")
            lost = bool(why) and bool(ot and nt)
            if lost: keep_tables(new, old, nt, ot)
            less = []
            if old and new and (len(new["zones"]) < len(old["zones"]) - 2 or (old["parking"]["basis"] == "조례") > (new["parking"]["basis"] == "조례") or bool(old["sunlight"]) > bool(new["sunlight"]) or bool(old["landscape"]) > bool(new["landscape"])): less.append("읽은 값이 앞의 자료보다 적음")
            if ot and nt and (len(nt["uses"]) < len(ot["uses"]) - 2 or len(nt["clauses"]) < len(ot["clauses"]) * .5): less.append("읽은 조항이 앞의 자료보다 적음")
            if why or less or not nt: stale[f] = why + less or ["자료를 만들지 못함"]
            if less or not nt or (why and not lost): continue
            for s in (".json", ".t.json"):
                a, b = (new, old) if s == ".json" else (nt, ot)
                if a and not (b and same(a, b)): (regions / f"{f}{s}").write_text(json.dumps(a, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            if not why: state[f] = now[f]
    left = [f for f in now if state.get(f) != now[f] and f not in stale]
    (regions / "state.json").write_text(json.dumps(dict(sorted(state.items())), ensure_ascii=False, indent=0), encoding="utf-8")
    (regions / "checked.json").write_text(json.dumps({"checked": today, "stale": {**{f: ["갱신 대기"] for f in left}, **stale}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("갱신", len(todo) - len(stale), "보류", len(stale), json.dumps(stale, ensure_ascii=False)[:1500])
if __name__ == "__main__": main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp())
