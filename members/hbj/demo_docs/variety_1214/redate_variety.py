"""variety_1214 PDF 43건의 날짜를 기준일(기본 발표일 2026-12-17) 기준으로 옮긴 사본 만들기.
문서 안의 모든 날짜를 같은 일수만큼 옮겨 날짜 사이 간격(Net 30 등)은 그대로 둔다.
주 기한(송장 결제 기한·발주서 납기)이 오늘 기준으로 여러 상태(지남·오늘·임박·여유)가 되게 고른다.
사용: python redate_variety.py <원본폴더> <meta_1214.json> <출력폴더> [기준일 YYYY-MM-DD] [기한 목록 쉼표]"""
import sys, re, json, os, random, datetime as dt
from pathlib import Path
import pymupdf, matplotlib

SRC, META, OUT = Path(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8")), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
TODAY = dt.date.fromisoformat(sys.argv[4]) if len(sys.argv) > 4 else dt.date(2026, 12, 17)  # 12-14에 처음 만들 때는 12-14
MPL = Path(matplotlib.__file__).parent / "mpl-data/fonts/ttf"
WIN = Path("C:/Windows/Fonts")
FONTS = {  # 문서 글꼴 → 같은(DejaVu) 또는 폭이 같은(Liberation Sans ≈ Arial) 글꼴
    "Liberation-Sans": WIN / "arial.ttf", "Liberation-Sans-Bold": WIN / "arialbd.ttf", "Liberation-Sans-Italic": WIN / "ariali.ttf",
    "DejaVu-Sans": MPL / "DejaVuSans.ttf", "DejaVu-Sans-Bold": MPL / "DejaVuSans-Bold.ttf", "DejaVu-Sans-Oblique": MPL / "DejaVuSans-Oblique.ttf",
    "DejaVu-Sans-Mono": MPL / "DejaVuSansMono.ttf", "DejaVu-Sans-Mono-Bold": MPL / "DejaVuSansMono-Bold.ttf",
    "DejaVu-Sans-Mono-Oblique": MPL / "DejaVuSansMono-Oblique.ttf", "DejaVu-Serif-Bold": MPL / "DejaVuSerif-Bold.ttf",
}
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MRX = "|".join(sorted([m for m in MON] + [m[:3] for m in MON], key=len, reverse=True))
RX = re.compile(rf"\b(?:(\d{{1,2}})([/.])(\d{{1,2}})\2(\d{{4}})|(\d{{4}})-(\d{{2}})-(\d{{2}})|(\d{{1,2}}) ({MRX}) (\d{{4}})|({MRX}) (\d{{1,2}}), (\d{{4}}))\b")


def mi(name):
    return [m.lower() for m in MON].index(name.lower()) if len(name) > 3 else [m[:3].lower() for m in MON].index(name.lower())


def style_of(m):
    """일치한 날짜 글자의 형식 단서: full(달 이름 전체?) pad(앞자리 0?) — 모르면 None"""
    g = m.groups()
    if g[0]:
        return {"pad": True if (g[0].startswith("0") or g[2].startswith("0")) else (False if min(len(g[0]), len(g[2])) == 1 else None)}
    name, day = (g[8], g[7]) if g[7] else ((g[10], g[11]) if g[10] else (None, None))
    if name is None:
        return {}
    return {"full": None if name.lower() == "may" else len(name) > 3,
            "pad": True if day.startswith("0") else (False if len(day) == 1 else None)}


def parse(m, mdy, doc_style):
    """정규식 일치 → (날짜, 다시 쓰는 함수). 모르는 형식 단서는 같은 문서의 다른 날짜에서 가져온다"""
    g, st = m.groups(), style_of(m)
    pad = st.get("pad") if st.get("pad") is not None else doc_style.get("pad", False)
    full = st.get("full") if st.get("full") is not None else doc_style.get("full", bool(g[10]))
    if g[0]:
        a, sep, b, y = g[0], g[1], g[2], int(g[3])
        mo, d = (int(a), int(b)) if mdy else (int(b), int(a))
        def fmt(x):
            p, q = (x.month, x.day) if mdy else (x.day, x.month)
            return f"{p:02d}{sep}{q:02d}{sep}{x.year}" if pad else f"{p}{sep}{q}{sep}{x.year}"
        return dt.date(y, mo, d), fmt
    if g[4]:
        return dt.date(int(g[4]), int(g[5]), int(g[6])), lambda x: x.isoformat()
    mon = lambda x: MON[x.month - 1] if full else MON[x.month - 1][:3]  # noqa: E731
    if g[7]:
        return dt.date(int(g[9]), mi(g[8]) + 1, int(g[7])), lambda x: (f"{x.day:02d}" if pad else f"{x.day}") + f" {mon(x)} {x.year}"
    return dt.date(int(g[12]), mi(g[10]) + 1, int(g[11])), lambda x: f"{mon(x)} " + (f"{x.day:02d}" if pad else f"{x.day}") + f", {x.year}"


# 주 기한이 오늘 기준 며칠 뒤가 될지 (음수 = 지남). 골고루 돌린다
TARGETS = [int(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else [-6, 0, 2, 4, 7, 10, 14, 21, 30, -2, 1, 5, 45, 3, 9, -12, 18, 6, 12, 25, -1]
random.seed(20261214)
rows, ti = [], 0
for pdf in sorted(SRC.glob("*.pdf")):
    did = pdf.stem.split("_")[-1]
    key = next(k for k in META if k.startswith(did))
    gold = META[key]["extracted_data"]
    issue = dt.date.fromisoformat(gold["issue_date"])
    mdy = None
    doc = pymupdf.open(pdf)
    page = doc[0]
    # 1) 날짜 글자 찾기 (줄 단위, 글꼴·크기·색 기억)
    found, allspans = [], []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                if s["text"].strip():
                    allspans.append(pymupdf.Rect(s["bbox"]))
                for m in RX.finditer(s["text"]):
                    found.append((m, s))
    # 날/월 순서: 발행일 글자가 정답 발행일과 맞는 쪽
    for m, s in found:
        if m.group(1):
            a, b2 = int(m.group(1)), int(m.group(3))
            if (a, b2) == (issue.month, issue.day) and int(m.group(4)) == issue.year: mdy = True
            elif (b2, a) == (issue.month, issue.day) and int(m.group(4)) == issue.year: mdy = False
    mdy = True if mdy is None else mdy
    dates = gold.get("dates") or {}
    dl_key = "due_date" if "due_date" in dates else ("delivery_date" if "delivery_date" in dates else None)
    deadline = dt.date.fromisoformat(dates[dl_key]) if dl_key else None
    if deadline:
        tgt = TARGETS[ti % len(TARGETS)]; ti += 1
        new_dl = TODAY + dt.timedelta(days=tgt)
        new_issue = issue + (new_dl - deadline)
        if new_issue > TODAY:  # 발행일이 미래가 되면 안 됨 → 발행일을 오늘 가까이로
            new_issue = TODAY - dt.timedelta(days=random.randint(0, 3))
    else:
        new_issue = TODAY - dt.timedelta(days=random.randint(0, 20))
    delta = new_issue - issue
    # 2) 지우고 새로 쓰기
    edits = []
    doc_style = {}
    for m, _ in found:
        for k, v in style_of(m).items():
            if v is not None:
                doc_style.setdefault(k, v)
    for m, s in found:
        old_date, fmt = parse(m, mdy, doc_style)
        new_txt = fmt(old_date + delta)
        rects = page.search_for(m.group(0), clip=pymupdf.Rect(s["bbox"]) + (-1, -1, 1, 1))
        if not rects:
            continue
        r = rects[0]
        edits.append((r, m.group(0), new_txt, s))
        page.add_redact_annot(r, fill=False)
    # 문서 번호 안의 옛 네 자리 연도(INV-2023-…, 2017/10718 …) → 새 발행 연도
    num = gold.get("number") or ""
    ym = re.search(r"(?<!\d)(20[0-2]\d)(?!\d)", num)
    new_num = None
    if ym and int(ym.group(1)) != new_issue.year:
        new_num = num[:ym.start()] + str(new_issue.year) + num[ym.end():]
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                for sp in l["spans"]:
                    if num in sp["text"]:
                        for r in page.search_for(num, clip=pymupdf.Rect(sp["bbox"]) + (-1, -1, 1, 1))[:1]:
                            edits.append((r, num, new_num, sp))
                            page.add_redact_annot(r, fill=False)
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    for r, old, new, s in edits:
        ff = FONTS.get(s["font"], WIN / "arial.ttf")
        fname = "f" + str(abs(hash(str(ff))) % 10**6)
        font = pymupdf.Font(fontfile=str(ff))
        w_new, w_old = font.text_length(new, s["size"]), r.width
        # 정렬: 위아래 이웃 글자(40pt 안)와 왼쪽 끝이 맞으면 왼쪽, 오른쪽 끝이 맞으면 오른쪽 정렬로 본다
        near = [q for q in allspans if 0 < abs(q.y0 - r.y0) < 40]
        nl = sum(abs(q.x0 - r.x0) < 1.5 for q in near); nr = sum(abs(q.x1 - r.x1) < 1.5 for q in near)
        right = nr > nl if (nl or nr) else r.x1 > page.rect.width * 0.6
        # 칸을 넘치면 글자 크기를 줄인다: 같은 줄 옆 글자까지 4pt 여유를 남긴다
        line = [q for q in allspans if abs(q.y0 - r.y0) < 2 and not (q.x0 >= r.x0 - 1 and q.x1 <= r.x1 + 1)]
        if right:
            lim = max([q.x1 for q in line if q.x1 <= r.x0 + 1], default=0) + 4
            room = r.x1 - lim
        else:
            lim = min([q.x0 for q in line if q.x0 >= r.x1 - 1], default=page.rect.width - 20) - 4
            room = lim - r.x0
        size = s["size"]
        if w_new > max(room, w_old):
            size = s["size"] * max(room, w_old) / w_new
            w_new = font.text_length(new, size)
        x = r.x1 - w_new if right else r.x0
        c = s["color"]; col = ((c >> 16) & 255) / 255, ((c >> 8) & 255) / 255, (c & 255) / 255
        page.insert_text((x, s["origin"][1]), new, fontsize=size, fontname=fname, fontfile=str(ff), color=col)
    out = OUT / pdf.name
    doc.save(out, garbage=3, deflate=True)
    rows.append({"file": pdf.name, "issue": str(new_issue), "deadline_kind": dl_key, "deadline": str(deadline + delta) if deadline else None,
                 "dday": (deadline + delta - TODAY).days if deadline else None, "changed": [(o, n) for _, o, n, _ in edits], "number": new_num or num})
json.dump(rows, open(OUT / "_redate_log.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for r in rows:
    print(r["file"][:36].ljust(36), r["issue"], r["deadline_kind"] or "-", r["deadline"] or "-", r["dday"], r["changed"])
