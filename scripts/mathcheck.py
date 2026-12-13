#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""公式完整性校验 —— 每一份产出都必须跑。

这个脚本存在的唯一理由：2026-12-13 之前交付的电工电子、机械力学六份资料
**公式全是乱的**，而且两条路各自静默失败、docx 打开看还是好的，
肉眼和"打开 docx 检查"都发现不了：

  ① PDF  —— pandoc 的默认数学处理器转不了 \\frac \\dfrac \\sqrt \\begin{aligned}，
             它**只往 stderr 打条警告、退出码仍是 0**，然后把原始 LaTeX
             原样印进 PDF。页面上就是 `$i=\\dfrac{\\mathrm{d}q}{\\mathrm{d}t}$`。
             修法：pandoc 加 `--mathml`。
  ② 飞书 —— 用 `drive +import --file x.docx`（导入 docx）会把 OMML 公式
             **整个丢掉**，块里只剩空格，正文读起来是断句。
             修法：改用 `drive +import --file x.md --type docx`（md 直接导入）。
  ③ 连带 —— md 表格里 `$|H|$` 这种**数学段内的裸竖线**会被飞书当列分隔符，
             整张表被吃掉。改 `$\\vert{}H\\vert{}$`（必须带 {}）。

四样都扫，缺一不可。**任何一项不是 0，就不许交付。**

用法：
  # 本地文件（md / docx / pdf 混着给都行，按扩展名分派）
  python3 mathcheck.py --file 讲义.md 讲义.docx 讲义.pdf

  # 飞书文档（要传 docx token，不是 wiki node token）
  python3 mathcheck.py --feishu FCUlwUq8GiIWpvkPk4IcSEvrnNb

  # 一次查一整个交付目录
  python3 mathcheck.py --dir /path/to/期末复习

  # 有时 PDF 里的裸 LaTeX 出现在代码示例里（确实是正文要展示的），
  # 用 --allow 放行特定匹配
  python3 mathcheck.py --file x.pdf --allow '\\begin\{'

退出码：0 = 全部干净；1 = 有问题（会列出具体位置）。
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

# 原始 LaTeX 残留的特征：控制序列 (\dfrac)、行间公式包裹、环境起始
LATEX_RE = re.compile(r"\\[a-zA-Z]{2,}|\$[^$\n]{2,}\$|\\begin\{")
# 表格行里位于 $...$ 内部的裸竖线
NAKED_PIPE_RE = re.compile(r"(?<!\\)\|")


def _red(s):
    return "\033[31m%s\033[0m" % s if sys.stdout.isatty() else s


def _green(s):
    return "\033[32m%s\033[0m" % s if sys.stdout.isatty() else s


def check_md(path, allow):
    """md 源：数学段内的裸竖线（会让飞书吃掉整张表）。"""
    text = open(path, encoding="utf-8").read()
    bad = []
    fence = False
    for i, ln in enumerate(text.split("\n"), 1):
        st = ln.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            fence = not fence
            continue
        if fence or not ln.strip().startswith("|"):
            continue
        segs = ln.split("$")
        # 奇数下标才是数学段——用整行正则会误伤表格分隔符那些 |
        for j in range(1, len(segs), 2):
            if NAKED_PIPE_RE.search(segs[j]):
                bad.append("L%d  数学段内有裸竖线（飞书会吃掉整张表）: %s"
                           % (i, ln.strip()[:70]))
                break
    return bad


def check_docx(path, allow):
    """docx：要同时看有没有公式对象、有没有字面 LaTeX。"""
    import zipfile
    bad = []
    try:
        xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8", "replace")
    except Exception as e:
        return ["读不出 docx：%s" % e]
    n_omml = xml.count("<m:oMath")
    plain = re.sub(r"<[^>]+>", "", xml)
    n_latex = len(re.findall(r"\\[a-zA-Z]{2,}", plain))
    if n_latex:
        bad.append("docx 里有 %d 处字面 LaTeX（公式没转成对象）" % n_latex)
    return bad, n_omml


def check_pdf(path, allow):
    """pdf：扫原始 LaTeX 残留。这是唯一能发现"公式乱码"的一步。"""
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return ["环境里没有 PyMuPDF，跳过 PDF 检查——"
                "用 /opt/anaconda3/bin/python3 跑本脚本（见 SKILL 五、脚本清单）"]
    doc = fitz.open(path)
    bad = []
    for pno in range(doc.page_count):
        for ln in doc[pno].get_text().split("\n"):
            if not LATEX_RE.search(ln):
                continue
            if any(re.search(a, ln) for a in allow):
                continue
            bad.append("p%d  %s" % (pno + 1, ln.strip()[:70]))
    return bad, doc.page_count


def _feishu_blocks(token):
    """分页拿全部 block。注意 --params 传 query，路径里不能带 ?。"""
    import urllib.parse
    allb, pt = [], None
    for _ in range(80):
        params = {"page_size": 500}
        if pt:
            params["page_token"] = pt
        tok = urllib.parse.quote(token, safe="")
        r = subprocess.run(
            ["lark-cli", "api", "GET",
             "/open-apis/docx/v1/documents/%s/blocks" % tok,
             "--params", json.dumps(params), "--as", "user"],
            capture_output=True, text=True, timeout=180)
        try:
            d = json.loads(r.stdout)
        except Exception:
            return None, "响应不是 JSON：%s" % (r.stdout or r.stderr)[:120]
        if not d.get("ok"):
            err = d.get("error") or {}
            return None, "API 失败 code=%s %s" % (err.get("code"), err.get("message"))
        allb += d["data"].get("items", [])
        pt = d["data"].get("page_token")
        if not d["data"].get("has_more"):
            break
    return allb, None


def count_md_math(path):
    """数 md 里的数学段（奇数下标才是数学段，$$ 成对算一段）。"""
    n = 0
    fence = False
    for ln in open(path, encoding="utf-8").read().split("\n"):
        st = ln.lstrip()
        if st.startswith("```") or st.startswith("~~~"):
            fence = not fence
            continue
        if fence:
            continue
        segs = ln.split("$")
        for j in range(1, len(segs), 2):
            if segs[j].strip() or (j + 1 < len(segs) and not segs[j].strip()):
                n += 1
        # $$ ... $$ 会让 split 产生空段（连续两个 $），上面已按段计
    return n


def check_feishu(token, allow, src=None):
    """飞书：数 equation 元素（不是 block_type==16，那是独立公式块）。

    src 给源 md 时会交叉比对——**这一步不可省**：公式被整份丢掉时，
    文档里可能连一个"公式位缺口"都没有（比如 `行内：电流 $i=...$ 单位 A。`
    丢了公式只剩 `行内：电流  单位 A。`，看不出断句），
    只靠缺口启发式会误判成 OK（实测踩过）。
    """
    blocks, err = _feishu_blocks(token)
    if blocks is None:
        return [err], {}
    s = json.dumps(blocks, ensure_ascii=False)
    n_eq = s.count('"equation"')
    # 公式位缺口：冒号后直接跟标点，说明中间那个公式没了
    n_gap = s.count("：，") + s.count("：。") + s.count("：；")
    n_tab = sum(1 for b in blocks if b.get("block_type") == 31)
    n_img = sum(1 for b in blocks if b.get("block_type") == 27)
    bad = []

    n_want = None
    if src:
        if not os.path.exists(src):
            bad.append("源 md 不存在，无法交叉比对：%s" % src)
        else:
            n_want = count_md_math(src)
            if n_want and n_eq < n_want * 0.5:
                bad.append(
                    "源 md 有 %d 个数学段，飞书只有 %d 个公式元素"
                    "（<50%%）→ 公式被丢掉了，**必须改用 md 导入重传**"
                    % (n_want, n_eq))
            elif n_want and n_eq:
                pass
    if n_eq == 0 and n_gap == 0 and n_want is None:
        bad.append("公式元素 0 —— 若这份文档本来含公式，就是被 docx 导入丢掉了；"
                   "加 `--feishu <token>=<源md>` 做交叉比对才准")
    if n_gap:
        bad.append("%d 处公式位缺口（`：，`/`：。` 这种断句 = 公式被丢掉了）" % n_gap)
    info = {"块": len(blocks), "公式元素": n_eq}
    if n_want is not None:
        info["源md数学段"] = n_want
    info.update({"图": n_img, "表": n_tab})
    return bad, info


def main():
    ap = argparse.ArgumentParser(description="公式完整性校验（每次交付前必跑）")
    ap.add_argument("--file", nargs="+", default=[], help="md/docx/pdf 文件")
    ap.add_argument("--dir", action="append", default=[], help="扫这个目录下的 md/docx/pdf")
    ap.add_argument("--feishu", action="append", default=[],
                    help="飞书 docx token（不是 wiki node token）；"
                         "强烈建议写成 `<token>=<源md路径>` 以交叉比对公式条数")
    ap.add_argument("--allow", action="append", default=[],
                    help="放行的正则（PDF 里正当展示 LaTeX 的情况）")
    ap.add_argument("--expect-formula", action="store_true",
                    help="docx 里必须有公式对象（无公式的文档别加这个）")
    a = ap.parse_args()

    targets = list(a.file)
    for d in a.dir:
        for ext in ("md", "docx", "pdf"):
            targets += sorted(glob.glob(os.path.join(d, "*." + ext)))

    if not targets and not a.feishu:
        ap.error("至少给一个 --file / --dir / --feishu")

    fails = 0
    for path in targets:
        name = os.path.basename(path)
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".md":
                bad = check_md(path, a.allow); extra = ""
            elif ext == ".docx":
                r = check_docx(path, a.allow)
                if isinstance(r, list):
                    bad = r; extra = ""
                else:
                    bad, n = r
                    extra = " ｜ OMML %d" % n
                    if a.expect_formula and n == 0:
                        bad = list(bad) + ["docx 里一个公式对象都没有（应有 %d+）" % 1]
            elif ext == ".pdf":
                r = check_pdf(path, a.allow)
                if isinstance(r, list):
                    bad = r; extra = ""
                else:
                    bad, npg = r
                    extra = " ｜ %d 页" % npg
                    if isinstance(bad, str):
                        bad = [bad]; extra = ""
            else:
                continue
        except Exception as e:
            bad, extra = ["检查出错：%s" % e], ""
        if bad:
            fails += 1
            print("%s %s%s" % (_red("❌"), name, extra))
            for b in bad[:8]:
                print("     " + b)
            if len(bad) > 8:
                print("     …还有 %d 处" % (len(bad) - 8))
        else:
            print("%s %s%s" % (_green("✓"), name, extra))

    for spec in a.feishu:
        token, _, src = spec.partition("=")
        token, src = token.strip(), (src.strip() or None)
        bad, info = check_feishu(token, a.allow, src)
        desc = " ｜ " + " ".join("%s %s" % (k, v) for k, v in info.items()) if info else ""
        if bad:
            fails += 1
            print("%s 飞书 %s%s" % (_red("❌"), token, desc))
            for b in bad:
                print("     " + b)
        else:
            print("%s 飞书 %s%s" % (_green("✓"), token, desc))

    print()
    if fails:
        print(_red("MATHCHECK FAILED（%d 项）") % fails +
              " —— 不许交付。PDF 补 --mathml 重出；飞书改用 md 导入重传。")
        print("详见 SKILL「Step 7 校验」。")
        sys.exit(1)
    print(_green("MATHCHECK OK") + " —— 公式、表格、图都干净。")


if __name__ == "__main__":
    main()
