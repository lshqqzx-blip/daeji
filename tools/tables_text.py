"""받은 별표(hwp, hwpx, pdf)를 글자로 바꾼다. 표는 한 줄에 칸을 ' | '로 잇는다. 사용법: tables_text.py 받은폴더 결과.json"""
import olefile, zlib, struct, sys, re, zipfile, pathlib, json, subprocess
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
def hwp(path):
    o = olefile.OleFileIO(path); comp = o.openstream("FileHeader").read()[36] & 1
    secs = sorted([e for e in o.listdir() if e[0] == "BodyText"], key=lambda e: int(e[1][7:])); lines = []
    for s in secs:
        d = o.openstream(s).read()
        if comp: d = zlib.decompress(d, -15)
        i, cell, tlev, rows, cur = 0, None, None, {}, []
        def flush():
            nonlocal rows, cell, tlev
            for r in sorted(rows): lines.append(" | ".join(re.sub(r"\s+", " ", " ".join(rows[r][c])).strip() for c in sorted(rows[r])))
            rows, cell, tlev = {}, None, None
        while i + 4 <= len(d):
            h = struct.unpack_from("<I", d, i)[0]; i += 4; tag, lev, n = h & 1023, (h >> 10) & 1023, h >> 20
            if n == 4095: n = struct.unpack_from("<I", d, i)[0]; i += 4
            b = d[i:i+n]; i += n
            if tag == 77 and tlev is None: tlev = lev          # 표 시작 (겹친 표는 바깥 표의 칸으로 합친다)
            elif tlev is not None and tag == 72 and lev == tlev and n >= 16:
                c, r = struct.unpack_from("<HH", b, 8); cell = (r, c); rows.setdefault(r, {}).setdefault(c, [])
            elif tlev is not None and lev < tlev and tag == 66: flush()
            if tag == 67:
                j, t = 0, ""
                while j + 1 < len(b):
                    c = struct.unpack_from("<H", b, j)[0]
                    if c >= 32: t += chr(c); j += 2
                    elif c in (0, 10, 13, 24, 25, 26, 27, 28, 29, 30, 31): t += "\n" if c == 10 else " " if c in (30, 31) else ""; j += 2
                    else: j += 16; t += " " if c == 9 else ""
                t = t.rstrip()
                if t.strip():
                    if cell is not None: rows[cell[0]][cell[1]].append(t)
                    else: lines.append(t)
        flush()
    return "\n".join(lines)
def hwpx(path):
    z = zipfile.ZipFile(path); lines = []; tag = lambda e: e.tag.split("}")[-1]
    text = lambda e: "".join("".join(x.itertext()) for x in e.iter() if tag(x) == "t")
    def walk(e):
        for c in e:
            if tag(c) == "tbl":
                rows = {}
                for tc in c.iter():
                    if tag(tc) != "tc": continue
                    ad = next((x for x in tc if tag(x) == "cellAddr"), None)
                    if ad is not None: rows.setdefault(int(ad.get("rowAddr")), {})[int(ad.get("colAddr"))] = re.sub(r"\s+", " ", " ".join(text(p) for p in tc.iter() if tag(p) == "p")).strip()
                lines.extend(" | ".join(rows[r][k] for k in sorted(rows[r])) for r in sorted(rows))
            elif tag(c) == "p":
                if any(tag(x) == "tbl" for x in c.iter()):
                    walk(c)
                else: lines.append(text(c))
            else: walk(c)
    for n in sorted(x for x in z.namelist() if re.match(r"Contents/section\d+\.xml", x)): walk(ET.fromstring(z.read(n)))
    return "\n".join(l for l in lines if l.strip())
def one(p):
    try:
        b = open(p, "rb").read(8)
        if b[:4] == b"\xd0\xcf\x11\xe0": t = hwp(p)
        elif b[:2] == b"PK": t = hwpx(p)
        elif b[:4] == b"%PDF": t = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout
        else:
            raw = open(p, "rb").read()
            if b"HWP Document File V" in raw[:40]: t = "ERR 옛 한글 형식(3.x)"
            else: t = next((raw.decode(e) for e in ("utf-8", "cp949") if not _bad(raw, e)), "ERR 알 수 없는 형식")
    except Exception as e: t = f"ERR {type(e).__name__} {e}"
    return pathlib.Path(p).stem, t.strip().encode("utf-16", "surrogatepass").decode("utf-16", "replace")
def _bad(raw, e):
    try: raw.decode(e); return False
    except UnicodeDecodeError: return True
if __name__ == "__main__":
    fs = [str(f) for f in pathlib.Path(sys.argv[1]).iterdir() if f.suffix in (".hwp", ".hwpx", ".pdf", ".txt")]
    with ProcessPoolExecutor() as x: out = dict(x.map(one, fs, chunksize=20))
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
    print(len(out), "오류", sum(t.startswith("ERR") for t in out.values()), "빈 글", sum(not t for t in out.values()))
