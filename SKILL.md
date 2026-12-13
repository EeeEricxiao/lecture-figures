---
name: lecture-figures
description: 给课程复习资料配图的标准流程。当需要把 PPT/课件的图补进讲义、考点总表或例题题册（"例题看不到图""把 PPT 的图截进讲义""给某门课配图""重做某门课的配图""图要和题放一起"），或要把机械原理/工程图学/数据结构那套配图做法复用到别的课时使用。含取图（官方课件 PDF / 平台课件截图）、裁剪去重、按题定位、插图、构建校验、归档的完整脚本与踩坑。
whenToUse: 用户要求给某门课的讲义/题册补图、抱怨复习资料里看不到例题的图、要求"把 PPT 截图嵌进讲义"、要求把配图流程复用到新科目。
---

# 讲义配图

给复习资料配图，目的只有一个：**复习的时候不用再去翻 PPT**。所有做法都服从这一条。

## 一、硬标准（每次都必须满足）

1. **图紧跟题目**。每道例题、每个题单条目、每个需要图的考点，图插在题干/定义正文后面，**不许**堆到章末、不许另出一本"图册"。
2. **一图一句说明**。说明写清"这张图讲什么、关键量/关键点在哪儿"，不要只写"如图所示"。
3. **裁干净**。PPT 窗口截屏必须切掉菜单栏、工具栏、状态栏、左右黑边，只留幻灯片内容和必要的批注。
4. **宁可少，不可错**。图与题对不上就不放。**当前模型没有图像输入能力**——`dp-deepseek-v4.1-flash` 看不到图片，只能靠课件页文本和截图 OCR 定位，所以每条都必须核对"页码/OCR ↔ 图名 ↔ 题目"三者一致，不能凭想象。
5. **一图一文件**。同一张图在多处引用就重复引用同一个路径，不要复制多份。
6. **文件名能认出来**：`图<章>-<序号>_<内容>.png`，放交付目录下的 `图/`。禁止 `image1.png`、`截图.png`。

7. **公式必须跑 `mathcheck.py`，不绿不许交付。**（2026-12-13 加的硬性要求——此前电工电子、机械力学六份资料的公式**全是乱的**，而且两条路各自静默失败、打开 docx 看还是好的，肉眼和"打开 docx 检查"都发现不了。详见 README「踩坑」与 SKILL Step 6 坑④。）

   ```bash
   /opt/anaconda3/bin/python3 scripts/mathcheck.py \
       --dir /path/to/期末复习 \
       --feishu "<docx token>=/path/to/讲义.md"
   ```

   它同时扫四样，任何一样不是 0 就退出码 1：

   | 查什么 | 不通过意味着 | 修法 |
   |---|---|---|
   | md 数学段内的裸 `\|` | 飞书导入会把整张表吃掉 | 改 `$\vert{}H\vert{}$`（**必须带 `{}`**） |
   | PDF 里的原始 LaTeX 残留 | pandoc 没加 `--mathml`，PDF 印的是乱码 | 构建命令补 `--mathml` 重出 PDF |
   | docx 里的字面 LaTeX | 公式没转成对象 | 同上，并检查 pandoc 参数 |
   | 飞书公式元素数（对源 md 交叉比对） | 文档是用 docx 导入的，公式被整个丢掉 | 改用 `--file x.md --type docx` 重传 |

   > **为什么飞书那项必须带源 md 交叉比对**：公式被整份丢掉时，文档里可能连一个"断句"痕迹都没有（`行内：电流 $i=...$ 单位 A。` 丢了公式只剩 `行内：电流  单位 A。`），只靠"公式位缺口"启发式会把坏的判成好的——实测踩过。写成 `--feishu "<token>=<源md>"` 才准。

## 二、图源优先级（必须按此顺序，不许跳级）

**第 1 步：翻本地课件。** 先在课程目录里找 `*.pdf / *.ppt / *.pptx`，也顺手扫下载目录、课程文件夹、班级群下载目录：
```bash
find ~/课程资料/<课程> ~/Downloads -maxdepth 2 \( -iname "*.pdf" -o -iname "*.pptx?" \) | grep -v 期末复习
```
有课件就**用课件做主体**——矢量线条锐利、无播放器 UI、无遮挡、有文本层能直接搜页码定位、不依赖网络。这是最高优先级，几乎不用截图。

**第 2 步：本地没有（或不全），问用户。** 明确告诉用户"本地只有第 X、Y 章课件，缺哪些章"，然后问：课件在哪儿（学习通/雨课堂/班级群/老师发的压缩包）？**不要自己闷头去录屏里硬抠**——先确认用户手上有没有，往往他一分钟就能把 PPT 找出来。

**第 3 步：确认没有课件，才从录屏取图。** 两条路子：
- 平台课件截图：`scripts/fetch_ppt.py`（覆盖每次课实际讲到的画面，带 `ocrText` + 时间戳，比抽帧省事得多）
- 平台录屏帧：ffmpeg 按秒抽帧，成本最高

录屏唯一不可替代的价值是**老师现场手画的过程图**（辅助线、作图步骤、板书）。所以即使有课件，也可以用它补几张关键过程图。

| 顺序 | 图源 | 什么时候用 |
|---|---|---|
| 1 | 本地课件 PDF/PPT | 有就用，做主体 |
| 2 | 问用户要课件 | 本地缺章时，先问再找 |
| 3 | 平台课件截图 | 确认没课件 |
| 4 | 平台录屏帧 | 补老师手画过程图 / 兜底 |

## 三、流程

### Step 0　盘点
数清楚要配图的对象：题册里多少道例题、讲义里多少个需要图的小节、考点总表哪些条目。列成清单，配完逐条销号——**漏配比配错更容易发生**。

### Step 1　取图

**① 本地课件 PDF → PNG（首选）**
```bash
/opt/anaconda3/bin/python3 scripts/pdfpages.py --pdf "第3章 立体的截切和相贯(1).pdf" --out /tmp/fig/ch3 --zoom 2
```
产出 `<名>_p%03d.png` + `_all.json`（每页 `text`，后面定位全靠它）。
> DSH 自带 python 没有 PyMuPDF（`import fitz` 失败，且 pip 装不上：`code signature ... different Team IDs`）。**必须用 `/opt/anaconda3/bin/python3`**。
> 幻灯片本身是横向的，`--zoom 2` 出来约 2000px 宽，够清晰；超过 2000 就 `--zoom 2.5`。

**② 本地课件是旧版 `.ppt`（二进制）→ 转换基本走不通，直接要 PDF**
实测（电工电子 7 份 `chapter_0N.ppt`）两条路都失败：`wpsoffice --headless --convert-to pdf` 是 GUI 应用，**不返回、只能 kill**；`osascript` 唤 Keynote 报 `"Keynote"遇到一个错误：应用程序没有运行。(-600)`。别在这上面耗时间，**直接问用户要 PDF 版**，或者退到平台截图。

**②′ 课件不全 → 先问用户要，不要自己找**

**②″ 别漏了"用户自制资料"这一源**：用户自己整理的 PDF（串讲、自测、作图解答、复习提纲）质量往往很高，且**直接对准考试**。盘点时 `find <课程目录> -iname "*.pdf"` 除了课件还要认这些，用同一个 `pdfpages.py` 渲染。（机械原理的 `第7章标记题完整解答与作图.pdf`、电工电子的 `六章串讲与闭卷自测.pdf` 都是这类，最后的例题图就取自它们。）

**③ 确认没有课件，才用平台截图**
```bash
python3 scripts/fetch_ppt.py --tecl-id 158288 --out /tmp/fig/all --seu-dir <seu-lecture-notes 仓库路径>
```
产出 `<date>_<cid>_<idx>_<seek>.jpg` + `index.json`（含 `ocr`、`seek`、`cid`、`date`）。
> **必须传课次 id（record 的 `id` 字段）给 `seu.get_ppt`**，不是 record 的 `courseId`——传错会全部 `HTTP Error 500`。图片 URL 在 `dncvsvod.seu.edu.cn`，**不需要 cookie**，urllib 直接下。
> 平台域名 `cvs.seu.edu.cn` 会抽风：用 DoH 查 `Status: 3`（NXDOMAIN）就是 SEU 侧撤了记录（`dncvsvod` 通常一起挂），等恢复或换域名，别在本地瞎折腾 DNS。**注意 dig 一律返回 Clash 的 fake-ip `198.18.x.x`，查 DNS 必须走 DoH。**

### Step 2　清洗去重
```bash
python3 scripts/gallery.py --src /tmp/fig/all --index /tmp/fig/index.json --out /tmp/fig/gallery --json /tmp/fig/gallery.json
```
做四件事：黑边/窗口边框裁切（列/行黑占比 > 0.85 判为边框）、纯色空帧丢弃（`std < 3`）、dHash 去重（汉明距离 ≤ 12）、统一缩放存 JPEG。
> 实测 1,129 张原始截图 → 1,034 张可用。裁完仍是"带标题栏的窗口"就是没裁对，回去调阈值。

### Step 3　建索引 + 定位
```bash
python3 scripts/q.py --gallery /tmp/fig/gallery.json --pages /tmp/fig/ch/_all.json 三心定理 复合铰链
```
按关键词同时搜**课件页文本**和**截图 OCR**，输出候选页码/图名。

定位纪律：
- 一道题常常要 2–3 张图（题图 + 解答图 + 概念图），都要找齐；
- 找到候选后**逐个核对**：PDF 页文字里有没有这道题的数据（n=7、P₅=9 这种数字最好认）；截图 OCR 里有没有题干关键词；
- 对不上就换下一张，**不许"大概是这张"**。

### Step 4　命名入库
按语义复制到交付目录 `图/`：
```
图1-17_内燃机曲柄滑块机构.png
图2-7_曲柄滑块瞬心法.png
图8-4_题8.12偏心圆盘凸轮.png
```
题图用"题 X.Y"开头，概念图用概念名，例题图用"例 X.Y"。

### Step 5　插图
写映射表 `map.json`（**一处定义，多文件共用**）：
```json
{"figdir": "图", "targets": [
  {"file": "xxx_例题与作业题专册.md", "prefixes": ["**", "### "], "anchors": [
     {"match": "例题 1.2", "figs": [{"num": "1-4", "file": "图1-4_复合铰链.png", "desc": "复合铰链：m 个构件共 (m−1) 个转动副。"}]}]},
  {"file": "xxx讲义.md", "prefixes": ["## "], "anchors": [...]}
]}
```
```bash
python3 scripts/insert_figures.py --map map.json --base /path/to/src
```
在命中的标题后**第一段正文末尾**插入 `![图 1-4　说明](图/图1-4_复合铰链.png)`；幂等（该块已有 `![图 ` 就跳过）；返回未命中的 anchor，**未命中必须为 0 才算完**。

**三个必踩的坑（都是实测踩出来的）**：

> **坑 1：锚点必须按 match 长度降序排序。** 写 `map.json` 时把 `"题 8-1"` 排在 `"题 8-10"` 前面 → `"题 8-10"` 的标题会被 `"题 8-1"` 抢先命中，图直接挂错题。**定稿 map 后跑一遍长度降序排序**（或按"长的在前"人工排），否则题号一到两位数就错位。这条最隐蔽，因为 1–9 号题全都正常。

> **坑 2：章节标题紧跟小节标题、中间没有正文**（`## 4.5 xxx` 空一行就是 `### 4.5.1 yyy`）。旧版脚本会把下一节的标题一起吞进本节，于是图被挂到下一节名下、同时下一节自己的 anchor 报"未命中"。`insert_figures.py` 已修：扫正文时遇到 `#` 开头立刻停；插图后若紧跟标题会自动补一个空行（否则 pandoc 可能不把 `###` 当标题）。

> **坑 3：图会被塞进代码块。** 讲义里常有 ```cpp / ```python 片段，整段代码也算"本节正文"。脚本现在**跟踪 ` ``` ` 围栏状态**：围栏内一律当正文继续吃，围栏闭合后才停。不修的话图变成代码里的一行文本，pandoc 直接吞掉（实测 26 张图只进去了 24 张）。

**跑完必须核对三件事**，全对上才算完：① 未命中 0；② md 里 `![图 ` 总数 == map 里的图总数；③ docx 里 `image` 数 == 同一个数。

### 用 `<!--FIG-->` 占位符（多子代理并行写稿时强烈推荐）

写作子代理**看不到图库**，不知道该配哪张——让它编文件名必然对不上。正确分工：

1. 写稿时在需要图的位置留一行 `<!--FIG: 关键词或题号-->`（如 `<!--FIG: 复合铰链-->`）；
2. 你拿到稿子后统一扫占位符，按关键词到 `gallery.json` / `_all.json` 里选图、定语义文件名、写 `map.json`；
3. 插图后**正则清掉所有残留占位符**，并断言 `<!--FIG` 计数为 0。

好处：图的位置由写稿人（最懂内容的人）决定，图的选取得由你（能查图库的人）决定，职责不混。

另一个实操点：`讲义` 的 md 在 `/private/tmp/.../build/` 里构建、`图/` 放在交付目录，中间用**软链**接通（`ln -sfn <交付目录>/图 <build 目录>/图`），md 里写 `图/xxx.png` 即可，两边都能解析。**build 目录和 md 所在目录都要有这个软链**，少一个 pandoc 就报 `Could not fetch resource 图/...`。

### Step 6　构建
```bash
pandoc -f markdown x.md -o x.docx --toc --toc-depth=2
python3 seu.py render x.md --pdf          # 若配套了 seu-lecture-notes，直接用它的 render
#  或任意 md→html→Chrome --print-to-pdf 脚本，关键是下面的 CSS
```
> **四个必踩的坑**：
> ① md 里出现裸 `^---$`（列表项或引用块后面的分隔线）会被 pandoc 当成 YAML front matter，报 `Error parsing YAML metadata ... did not find expected comment or line break`、`exit status 64`。**全量替换成 `* * *`**（各文件常见几处到几十处，别漏）。
> ② `mkpdf.py` 的 CSS 若沿用 pandoc 默认 `max-width: 36em`（351pt），A4 有 182mm 可用却只用 124mm，图会小到看不清。**必须是 `max-width: 46em`**，并加 `img{max-width:100%;max-height:190mm;page-break-inside:avoid}`。改完量一下：图宽应 ≥ 350pt（实测达标是 448pt）。
> ③ **LaTeX 里的 `\mu` 之类命中 pandoc 数学解析的边界**：`\text{ \mu V}` 会报 `Could not convert TeX math ... unexpected "\\"`。改成 `\ \mu\text{V}`（单位放 `\text{}` 外）。这也是"飞书不认 LaTeX"之外的另一个理由——**能不用 LaTeX 就写纯文本**。
> ④ ⚠️ **pandoc 必须加 `--mathml`，否则 PDF 里公式全是原始 LaTeX 乱码**（2026-12-13 才发现，此前 机械力学I + 电工电子 两门课的 PDF 全坏了）。
>    pandoc 默认的数学处理器**只能转简单式子**（`u=Ri`、`x^2`、`\alpha` 没问题），
>    遇到 `\frac` `\dfrac` `\tfrac` `\sqrt` `\begin{aligned}` 就转不了——
>    **只往 stderr 打一条警告、退出码仍是 0**，然后把原始 LaTeX 原样写进 HTML，
>    PDF 上就印出 `$i=\dfrac{\mathrm{d}q}{\mathrm{d}t}$` 这种东西给考生看
>    （`\text{总}` 里的反斜杠还会被吃掉，渲染成 ` ext{总}`）。
>    ```bash
>    pandoc x.md -f markdown -t html5 -s --mathml -o x.html   # ← 关键
>    ```
>    用 `--mathml`（不是 `--katex`/`--mathjax`：那两个要联网拉 CDN，离线打 PDF 会失败）；
>    MathML 是 Chrome 109+ 原生的，无外部依赖。**同时必须把 stderr 抓出来显式报警**，
>    因为退出码 0 让 `check=True` 完全拦不住（这是它能潜伏这么久的原因）。
>    **docx 那条路是好的**——pandoc 内部 TeX→OMML 转换器更强，公式全对。
>    所以"打开 docx 看一眼"永远发现不了这个 bug，**只有 PDF 坏**，而 PDF 正是要打印去考场的那个。

### Step 7　校验（缺一不可）
```bash
python3 scripts/verify.py --md x.md --base /path/to/src
python3 scripts/mathcheck.py --dir /path/to/期末复习 \
    --feishu "<docx token>=/path/to/讲义.md"     # ← 公式，硬标准第 7 条
```
- md 里每个图片路径都存在 → **缺失必须 0**
- docx 里 `image` 数量 == md 引用数：`lark-cli docs +fetch --as user --doc <token>` 后数 `image`（flag 是 `--doc`）
- PDF 里图宽 ≥ 350pt（`pdftotext` 没有就用 PyMuPDF 量 `get_images` 的显示矩形）
- **PDF 里没有原始 LaTeX 残留**（`\frac` `\dfrac` `$...$` `\begin{`）——**必须扫，这是唯一能发现"公式乱码"的一步**：
  ```python
  import fitz, re
  pat = re.compile(r"\\[a-zA-Z]{2,}|\$[^$]{2,}\$|\\begin\{")
  for line in "".join(p.get_text() for p in fitz.open("x.pdf")).split("\n"):
      if pat.search(line): print("乱码:", line[:80])
  ```
  有输出就说明构建时漏了 `--mathml`，**必须重出 PDF 并把飞书那份也换掉**。
- 抽查 5 张图，确认没有黑边残留、不是空帧、不是"回收站/WPS/腾讯会议"那种桌面图标截图（那说明这节课根本没放 PPT）
- 每道例题都有图：题号清单逐条对

### Step 8　归档
- md 源文件 → `学习总控/课堂录播/源文件/<课程>/`
- 脚本 → 同目录 `配图脚本/`（或本 skill 的 `scripts/`）
- 图 → 交付目录 `图/`
- 飞书覆盖式更新：`drive +import` 得新 token → `wiki +move` → `drive permission.public patch --yes` → 删旧 node → `drive +update-title --as user --token <wiki node_token> --type wiki`（**中文标题走 import 会乱码，必须事后改**）
- **含公式的文档必须用 md 导入，不能用 docx 导入**：`drive +import --file x.md --type docx`。
  用 docx（pandoc 生成的 OMML）导入，**公式会被飞书整个丢掉**，块里只剩空格，
  正文读起来是断句。md 导入则成为 `equation` 元素、渲染正常。
  验证要数块 JSON 的 `"equation"` 个数（**不是 `block_type==16`**，那是独立公式块）：
  `lark-cli api GET /open-apis/docx/v1/documents/<token>/blocks --params '{"page_size":500}' --as user`
- **md 表格里数学段内的裸 `|` 会被当成列分隔符，整张表被吃**（33 张表只剩 28 张）：
  `$|H|$` → `$\vert{}H\vert{}$`（**必须带 `{}`**，否则 `\vertH` 是非法控制序列）。
  排查按 `$` 切分、奇数下标才是数学段，别用整行正则（会误伤表格分隔符）。
- 更新 `进度与技术档案.md`

**飞书三个参数坑（都报过错）**：
- `drive +import` **不接受 allowlist 外的绝对路径**，报 `unsafe file path: ... is outside the built-in allowlist`。**先 `cd` 到文件所在目录，用相对路径** `--file "./x.docx"`。
- `drive +delete` 的参数是 **`--file-token`**（不是 `--token`）；`wiki +node-delete` 的参数是 **`--node-token`**。
- `wiki +node-list --space-id my_library --parent-node-token <节点>` 列子节点**要同时给 `--space-id`**，否则返回空；`wiki` 没有 `+node-children` 子命令。查公式用上面的 block API，查图可用 `lark-cli docs +fetch --as user --doc <token>` 数 `image`。
- ⚠️ **覆盖式更新的参数别串位**：`+move` 要的是**新的 obj-token**，`+node-delete` 要的是**旧的 node-token**。这两个一旦写反，会把刚建好的东西删掉、或者删错节点（实测踩过一次：把新文档的 token 当旧节点传给了 `node-delete`）。建议写成固定顺序的函数并传命名参数。

## 四、常见死路

- **看不到图就无法目视校验**。别硬撑，用文本证据（页码文字、OCR、图注）交叉验证，并在交付时向用户说明这一点。
- **OCR / 转写里有错别字**（"立题"=例题、"工图"=工程图学、"自所"=自锁、"复合脚链"=复合铰链），搜索时用多个变体。
- **`/private/tmp` 会被系统清空**：模型缓存、pip 装的包、渲染出的 PNG 都可能一夜消失（实测 `/private/tmp/asrl2` 里一批 `.py` 被删、`/private/tmp/hfcache` 的 whisper 模型变 0 字节）。**大件（模型、图库、渲染页）要么放 `~/SEU课堂/` 下，要么接受重来**；脚本本身在 skill 里，不受影响。重建 pip 环境：`/opt/anaconda3/bin/python3 -m pip install --target /private/tmp/asrl2 faster-whisper==1.2.1 imageio-ffmpeg`（依赖冲突 warning 可忽略）。
- **`pdftoppm`/`gs`/`mutool`/`convert` 在本机都不存在**，`sips` 只能单页 PDF→PNG。PDF 渲染只走 PyMuPDF（anaconda python）。
- **课件页文本为空**不代表没有幻灯片：有些课老师用桌面软件讲，抓到的 OCR 是桌面图标文字——这种直接放弃截图源，改用录屏帧或干脆不配。
- **OCR 里有错别字**（"立题"=例题、"工图"=工程图学），搜索时用多个变体。

## 五、脚本清单

| 脚本 | 作用 |
|---|---|
| `scripts/pdfpages.py` | PDF → PNG（PyMuPDF，需 anaconda python） |
| `scripts/fetch_ppt.py` | 拉平台课件截图 + OCR 索引 |
| `scripts/gallery.py` | 裁黑边/去重/压缩 → 图库 |
| `scripts/q.py` | 关键词搜课件页文本与截图 OCR |
| `scripts/insert_figures.py` | 按映射表把图插进 md |
| `scripts/verify.py` | 校验 md 引用与磁盘文件一一对应 |
