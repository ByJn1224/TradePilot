"""회사마다 1건씩 시연용 문서 고르기 (ws157에서 실행). 출력: OUT/ 아래 PDF + manifest.json"""
import json, sys, os, collections, random
import pyarrow.parquet as pq, pyarrow as pa

ROOT = "/data/dgu/DA1_TradePilot_LLM_V1/TradePilot/data/company_docs_v2_en/data"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
random.seed(1214)
META = ["doc_id", "split", "company", "company_name", "company_sector", "company_country", "currency", "total",
        "items_count", "counterparty_name", "layout", "theme", "pages", "options", "issue_date", "number"]
LAYOUTS = ["classic", "letterhead", "modern", "sidebar"]
manifest = []
for t, short in [("invoice", "INV"), ("purchase_order", "PO")]:
    rows = []
    for s in ["test", "validation", "train"]:   # test 먼저 (학습에 안 쓴 문서)
        rows += pq.read_table(f"{ROOT}/{t}/{s}.parquet", columns=META).to_pylist()
    by = collections.defaultdict(list)
    for r in rows:
        if r["pages"] == 1:
            by[r["company"]].append(r)
    used_cp = set()
    for i, comp in enumerate(sorted(by)):
        want_layout = LAYOUTS[i % 4]
        def score(r):
            o = json.loads(r["options"] or "{}")
            sc = 0
            sc += 3 if r["split"] == "test" else (1 if r["split"] == "validation" else 0)
            sc += 3 if 2 <= (r["items_count"] or 0) <= 6 else 0
            sc += 2 if r["layout"] == want_layout else 0
            sc += 2 if (t == "invoice" and o.get("show_bank")) else 0
            sc += 1 if o.get("show_ship_to") else 0
            try: sc += 2 if float(r["total"]) >= 300 else 0
            except: pass
            sc += 2 if r["counterparty_name"] not in used_cp else 0
            return sc + random.random()
        best = max(by[comp], key=score)
        used_cp.add(best["counterparty_name"])
        manifest.append({"type": t, "file": None, **{k: best[k] for k in META if k != "options"}})
    # PDF 꺼내기
    want = {m["doc_id"] for m in manifest if m["type"] == t}
    for s in ["test", "validation", "train"]:
        tb = pq.read_table(f"{ROOT}/{t}/{s}.parquet", columns=["doc_id", "pdf", "company"])
        for r in tb.to_pylist():
            if r["doc_id"] in want:
                m = next(m for m in manifest if m["doc_id"] == r["doc_id"])
                name = f"{short}_{r['company']}_{r['doc_id'][:6]}.pdf"
                open(f"{OUT}/{name}", "wb").write(r["pdf"]["bytes"])
                m["file"] = name
                want.discard(r["doc_id"])
json.dump(manifest, open(f"{OUT}/manifest.json", "w"), ensure_ascii=False, indent=1)
print(len(manifest), "건", sum(1 for m in manifest if m["file"]), "PDF")
