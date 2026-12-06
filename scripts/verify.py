#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 markdown 里的图片引用：路径是否都存在、每节/每例题是否都配上了图。

用法：
  python3 verify.py --md 题册.md 讲义.md --base /path/to/src [--require 例题]

  --require 可重复：这些前缀开头的条目必须配图（例如例题标题 `**例题`、`### `）。
"""
import argparse, os, re, sys

IMG = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", nargs="+", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--require", action="append", default=[])
    a = ap.parse_args()

    fail = 0
    for fn in a.md:
        path = fn if os.path.isabs(fn) else os.path.join(a.base, fn)
        lines = open(path, encoding="utf-8").read().split("\n")
        refs = []
        for ln in lines:
            refs += IMG.findall(ln)
        missing = []
        for r in refs:
            if r.startswith(("http://", "https://", "data:")):
                continue
            p = r if os.path.isabs(r) else os.path.join(os.path.dirname(path), r)
            if not os.path.exists(p):
                missing.append(r)
        print("%s: 引用 %d 张，缺失 %d 张" % (os.path.basename(path), len(refs), len(missing)))
        if missing:
            fail += 1
            for m in missing:
                print("   缺：%s" % m)

        for pref in a.require:
            heads = [(i, ln) for i, ln in enumerate(lines) if ln.startswith(pref)]
            naked = []
            for k, (i, ln) in enumerate(heads):
                end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
                if "![图 " not in "\n".join(lines[i:end]):
                    naked.append(ln.strip()[:40])
            if naked:
                fail += 1
                print("   未配图 %d 条（%s）：%s" % (len(naked), pref, " | ".join(naked[:10])))

    print("VERIFY OK" if not fail else "VERIFY FAILED（%d 项）" % fail)
    sys.exit(0 if not fail else 1)


if __name__ == "__main__":
    main()
