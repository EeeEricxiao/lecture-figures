#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按映射表把图插进 markdown：图跟在标题后第一段正文末尾。

map.json 结构：见 SKILL.md；核心字段
  {"figdir": "图",
   "targets": [{"file": "xxx题册.md", "prefixes": ["**", "### "],
                "anchors": [{"match": "例题 1.2",
                             "figs": [{"num": "1-4", "file": "图1-4_复合铰链.png",
                                       "desc": "复合铰链：m 个构件共 (m−1) 个转动副。"}]}]}]}

用法：
  python3 insert_figures.py --map map.json --base /path/to/src [--dry-run]

幂等：目标块里已有 `![图 ` 就跳过，可反复运行。
"""
import argparse, json, os


def fig_md(num, fname, desc, figdir):
    return "![图 %s　%s](%s/%s)" % (num, desc, figdir, fname)


def insert(text, anchors, prefixes, figdir):
    lines = text.split("\n")
    out, used, i = [], set(), 0
    while i < len(lines):
        ln = lines[i]
        out.append(ln)
        hit = None
        for an in anchors:
            for p in prefixes:
                if ln.startswith(p) and an["match"] in ln:
                    hit = (p + an["match"], an)
                    break
            if hit:
                break
        if hit and hit[0] not in used:
            used.add(hit[0])
            start = len(out)          # 本块起点（不能用全局窗口判重）
            j = i + 1
            while j < len(lines) and lines[j].strip() == "":
                out.append(lines[j]); j += 1
            # 只吃本节正文：遇到下一个标题（页面里"标题紧跟标题"很常见）立刻停，
            # 否则会把下一节的标题吞进本节、把图挂到下一个小节名下。
            # 同时要躲开 ``` 代码围栏：整段代码块也算正文，吃完围栏再停，
            # 否则图会被塞进 cpp 代码里、pandoc 直接当代码文本吞掉。
            fence = False
            while j < len(lines):
                t = lines[j]
                st = t.lstrip()
                if st.startswith("```") or st.startswith("~~~"):
                    fence = not fence
                    out.append(t); j += 1; continue
                if fence:
                    out.append(t); j += 1; continue
                if st == "" or st.startswith("#"):
                    break
                out.append(t); j += 1
            if not any(l.startswith("![图 ") for l in out[start:]):
                out.append("")
                for f in hit[1]["figs"]:
                    out.append(fig_md(f["num"], f["file"], f["desc"], figdir))
                if j < len(lines) and lines[j].lstrip().startswith("#"):
                    out.append("")   # 图后紧跟标题时补空行，否则 pandoc 可能不认这个标题
            i = j
            continue
        i += 1
    missing = [an["match"] for an in anchors
               if not any((p + an["match"]) in used for p in prefixes)]
    return "\n".join(out), missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True)
    ap.add_argument("--base", required=True, help="md 所在目录")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    mp = json.load(open(a.map, encoding="utf-8"))
    figdir = mp.get("figdir", "图")
    bad = 0
    for t in mp["targets"]:
        path = os.path.join(a.base, t["file"])
        if not os.path.exists(path):
            print("!! 找不到 %s" % path); bad += 1; continue
        txt = open(path, encoding="utf-8").read()
        new, missing = insert(txt, t["anchors"], t["prefixes"], figdir)
        n_img = new.count("![图 ")
        if a.dry_run:
            print("%s: 将插入后共 %d 处图（未写盘）" % (t["file"], n_img))
        else:
            open(path, "w", encoding="utf-8").write(new)
            print("%s: 图 %d 处" % (t["file"], n_img))
        if missing:
            bad += 1
            print("   ⚠️ 未命中 anchor：" + "、".join(missing))

    # 顺带校验磁盘上有没有这些图
    miss_file = set()
    for t in mp["targets"]:
        path = os.path.join(a.base, t["file"])
        if not os.path.exists(path):
            continue
        for an in t["anchors"]:
            for f in an["figs"]:
                if not os.path.exists(os.path.join(a.base, figdir, f["file"])):
                    miss_file.add(f["file"])
    if miss_file:
        bad += 1
        print("   ⚠️ 磁盘缺图 %d 个：%s" % (len(miss_file), "、".join(sorted(miss_file))))
    print("OK" if not bad else "有问题 %d 处，见上" % bad)


if __name__ == "__main__":
    main()
