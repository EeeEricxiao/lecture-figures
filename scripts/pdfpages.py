#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDF → PNG（渲染整份课件，供后续按页定位与取图）。

必须用装有 PyMuPDF 的解释器：/opt/anaconda3/bin/python3
DSH 自带 python 装不上 pymupdf（code signature ... different Team IDs）。

用法：
  /opt/anaconda3/bin/python3 pdfpages.py --pdf "Chapter 02 xxx.pdf" --out /tmp/fig/ch02 --zoom 2
产物：<out>/<pdfstem>_p%03d.png + <out>/_all.json（每页 page/file/w/h/text/src）
"""
import argparse, json, os, re

import fitz


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--zoom", type=float, default=2.0)
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    stem = re.sub(r"[^\w\u4e00-\u9fff]+", "", os.path.basename(a.pdf).split(".")[0])[:12].lower() or "doc"
    idx_path = os.path.join(a.out, "_all.json")
    index = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else []

    doc = fitz.open(a.pdf)
    mat = fitz.Matrix(a.zoom, a.zoom)
    for i, page in enumerate(doc):
        fn = "%s_p%03d.png" % (stem, i + 1)
        path = os.path.join(a.out, fn)
        if not os.path.exists(path):
            page.get_pixmap(matrix=mat).save(path)
        index.append({
            "page": i + 1, "file": fn, "w": page.rect.width, "h": page.rect.height,
            "text": page.get_text(), "src": os.path.basename(a.pdf), "ch": stem,
        })
    json.dump(index, open(idx_path, "w", encoding="utf-8"), ensure_ascii=False)
    print("%s: %d 页 → %s" % (os.path.basename(a.pdf), len(doc), a.out))


if __name__ == "__main__":
    main()
