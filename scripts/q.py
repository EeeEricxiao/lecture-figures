#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按关键词同时搜“课件页文本”和“截图 OCR”，给出候选图/页。

用法：
  python3 q.py --gallery /tmp/fig/gallery.json --pages /tmp/fig/ch/_all.json 三心定理 复合铰链
  python3 q.py --gallery /tmp/fig/gallery.json 摩擦圆        # 只搜截图
  python3 q.py --pages /tmp/fig/ch/_all.json 疲劳极限         # 只搜课件页

输出每条形如：
  [PAGE] ch02 p017  三心定理 ...        ← 课件 PDF 第 17 页
  [SHOT] 2026-10-13_1777... seek=1234  三心定理 ...  ← 平台截图（seek 是录音时间轴秒数）
"""
import argparse, json, re


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("terms", nargs="+")
    ap.add_argument("--pages")
    ap.add_argument("--gallery")
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--ctx", type=int, default=70, help="命中前后保留的字符数")
    a = ap.parse_args()

    norm = lambda s: re.sub(r"\s+", " ", s or "")
    terms = [t.lower() for t in a.terms]
    hits = 0

    if a.pages:
        for p in json.load(open(a.pages, encoding="utf-8")):
            t = norm(p.get("text"))
            tl = t.lower()
            if any(k in tl for k in terms):
                k = next(k for k in terms if k in tl)
                i = tl.index(k)
                print("[PAGE] %s p%03d  %s" % (p.get("ch", "?"), p["page"],
                                               t[max(0, i - a.ctx): i + a.ctx].replace("\n", " ")))
                hits += 1
                if hits >= a.limit:
                    return

    if a.gallery:
        for g in json.load(open(a.gallery, encoding="utf-8")):
            ocr = norm(g.get("ocr"))
            ol = ocr.lower()
            kws = " ".join(g.get("kw") or []).lower()
            if any(k in ol or k in kws for k in terms):
                k = next((k for k in terms if k in ol or k in kws), terms[0])
                i = ol.find(k)
                print("[SHOT] %s seek=%s  %s" % (g.get("gfile"), g.get("seek"),
                                                 ocr[max(0, i - a.ctx): i + a.ctx]))
                hits += 1
                if hits >= a.limit:
                    return

    if not hits:
        print("无命中。换关键词：老师口述和 OCR 常有错字（立题/例题、工图/工程图学），多试几个变体。")


if __name__ == "__main__":
    main()
