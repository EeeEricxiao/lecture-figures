#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""拉取某门课全部课时页的课件截图（含 OCR 索引）。

依赖 seu.py（seu-lecture-notes 仓库里的），需先 login 拿到 ~/SEU课堂/.cookies.txt。

用法：
  python3 fetch_ppt.py --tecl-id 158288 --out /tmp/fig/all \
      --seu-dir ~/seu-lecture-notes

坑：
  * seu.get_ppt 必须传课次 id（record 的 "id"），不是 record 的 "courseId"，否则 HTTP 500。
  * 图片 CDN 不需要 cookie，urllib 直下。
"""
import argparse, json, os, sys, urllib.request


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tecl-id", required=True, help="课程 teclId")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seu-dir",
                    default=os.environ.get("SEU_REPO")
                    or os.path.expanduser("~/seu-lecture-notes"),
                    help="seu-lecture-notes 仓库路径（也可用环境变量 SEU_REPO）")
    a = ap.parse_args()

    sys.path.insert(0, os.path.expanduser(a.seu_dir))
    import seu

    os.makedirs(a.out, exist_ok=True)
    idx_path = os.path.join(a.out, "index.json")
    index = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else []
    have = {r["key"] for r in index}

    recs = sorted(seu.get_lectures(a.tecl_id), key=lambda x: str(x.get("courBeginTime")))
    total = 0
    for rec in recs:
        cid = rec["id"]
        beg = str(rec.get("courBeginTime"))[:10]
        try:
            p = seu.get_ppt(cid)
        except Exception as e:
            print("PPT ERR", cid, e, flush=True)
            continue
        docs = ((p or {}).get("data") or {}).get("docList") or []
        for i, d in enumerate(docs):
            u = d.get("imageUrl")
            if not u:
                continue
            key = "%s_%03d" % (cid, i)
            if key in have:
                continue
            fn = os.path.join(a.out, "%s_%s_%03d_%s.jpg" % (beg, cid, i, int(d.get("imageSeekTime") or 0)))
            if not os.path.exists(fn):
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
                    open(fn, "wb").write(urllib.request.urlopen(req, timeout=40).read())
                except Exception as e:
                    print("DL ERR", fn, e, flush=True)
                    continue
            index.append({
                "key": key, "cid": cid, "date": beg,
                "seek": d.get("imageSeekTime"), "snap": d.get("imageSnapshotTime"),
                "url": u, "file": os.path.basename(fn), "docid": d.get("pptDocId"),
                "size": os.path.getsize(fn),
                "ocr": (d.get("ocrText") or "").strip(),
                "kw": d.get("textKeywordList") or [],
            })
            total += 1
        json.dump(index, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False)
        print("%s %s -> %d 张（累计 %d）" % (beg, cid, len(docs), len(index)), flush=True)

    print("DONE 新增 %d 张，索引共 %d 张" % (total, len(index)))
    if not index:
        print("⚠️ 一张都没拿到：先确认 cvs.seu.edu.cn 能解析、cookie 有效（seu.py login）。")


if __name__ == "__main__":
    main()
