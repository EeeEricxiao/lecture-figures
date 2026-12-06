#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""课件截屏 → 可用图库：裁黑边/窗口边框 + 丢空帧 + dHash 去重 + 压缩。

用法：
  python3 gallery.py --src /tmp/fig/all --index /tmp/fig/all/index.json \
                     --out /tmp/fig/gallery --json /tmp/fig/gallery.json

思路：
  * 边框判定：把图缩到 960 宽，逐列/逐行算“近黑像素占比”，>0.85 的连续边缘判为黑边；
  * 空帧判定：灰度标准差 < 3（纯色）；
  * 去重：dHash(16x16)，与已保留的最近 3 张汉明距离 ≤ 12 视为重复。
"""
import argparse, json, os

import numpy as np
from PIL import Image


def crop_box(im, thresh=45):
    W, H = im.size
    small = im.copy()
    small.thumbnail((960, 540))
    a = np.array(small).astype(np.int16)
    h, w, _ = a.shape
    black = (a.max(axis=2) < thresh)

    def bars(m):
        s = 0
        while s < len(m) and m[s] > 0.85:
            s += 1
        e = len(m)
        while e > s and m[e - 1] > 0.85:
            e -= 1
        return s, e

    x0, x1 = bars(black.mean(axis=0))
    y0, y1 = bars(black.mean(axis=1))
    if x1 - x0 < w * 0.3 or y1 - y0 < h * 0.3:
        x0, x1, y0, y1 = 0, w, 0, h
    sc = W / w
    return (max(0, int(x0 * sc)), max(0, int(y0 * sc)), min(W, int(x1 * sc)), min(H, int(y1 * sc)))


def dhash(im, s=16):
    g = np.array(im.convert("L").resize((s + 1, s), Image.BILINEAR)).astype(np.int16)
    return (g[:, 1:] > g[:, :-1]).flatten()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--json")
    ap.add_argument("--width", type=int, default=1400)
    ap.add_argument("--quality", type=int, default=82)
    ap.add_argument("--black", type=int, default=45)
    a = ap.parse_args()
    out_json = a.json or os.path.join(os.path.dirname(a.out.rstrip("/")), "gallery.json")

    idx = json.load(open(a.index, encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    byc = {}
    for r in idx:
        byc.setdefault(r.get("cid") or r.get("date"), []).append(r)
    for c in byc:
        byc[c].sort(key=lambda x: x.get("seek") or 0)

    gallery, n_dup, n_blank = [], 0, 0
    for cid, rows in sorted(byc.items(), key=lambda kv: str(kv[0])):
        kept = []
        for r in rows:
            p = os.path.join(a.src, r["file"])
            if not os.path.exists(p):
                continue
            try:
                im = Image.open(p).convert("RGB")
            except Exception:
                continue
            if np.array(im.convert("L")).std() < 3:
                n_blank += 1
                continue
            bx = crop_box(im, a.black)
            if bx[2] - bx[0] < 200 or bx[3] - bx[1] < 150:
                n_blank += 1
                continue
            sub = im.crop(bx)
            dh = dhash(sub)
            if any(int(np.count_nonzero(dh != k["dh"])) <= 12 for k in kept[-3:]):
                n_dup += 1
                continue
            w, h = sub.size
            if w > a.width:
                sub = sub.resize((a.width, int(h * a.width / w)), Image.LANCZOS)
            outn = "%s_%03d_%04d.jpg" % (r.get("date") or "x", len(gallery), int(r.get("seek") or 0))
            sub.save(os.path.join(a.out, outn), "JPEG", quality=a.quality, optimize=True)
            rec = dict(r)
            rec.update({"gfile": outn, "crop": list(bx), "dw": sub.size[0], "dh": sub.size[1],
                        "bytes": os.path.getsize(os.path.join(a.out, outn))})
            gallery.append(rec)
            kept.append({"dh": dh})

    json.dump(gallery, open(out_json, "w", encoding="utf-8"), ensure_ascii=False)
    tot = sum(g["bytes"] for g in gallery)
    print("原始 %d 张 → 保留 %d 张（重复 %d，空帧/无效 %d）" % (len(idx), len(gallery), n_dup, n_blank))
    print("图库 %.1f MB，平均 %.0f KB → %s" % (tot / 1e6, tot / max(1, len(gallery)) / 1e3, out_json))


if __name__ == "__main__":
    main()
