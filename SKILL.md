---
name: lecture-figures
description: 给课程复习资料配图的标准流程。当需要把课件里的图补进讲义或例题题册（"例题看不到图""把 PPT 的图截进讲义""给某门课配图"）时使用。含从课件 PDF 与平台课件截图取图、裁剪去重、按题定位、插图、校验的脚本。
whenToUse: 用户要求给某门课的讲义/题册补图、抱怨复习资料里看不到例题的图、要求"把 PPT 截图嵌进讲义"。
---

# 讲义配图

给复习资料配图，目的只有一个：**复习的时候不用再去翻 PPT**。所有做法都服从这一条。

## 一、硬标准

1. **图紧跟题目**。每道例题、每个题单条目，图插在题干正文后面，不许堆到章末、不许另出一本"图册"。
2. **一图一句说明**。写清"这张图讲什么、关键量在哪儿"，不要只写"如图所示"。
3. **裁干净**。平台截图是 PPT 窗口截图，必须切掉菜单栏、工具栏、状态栏、黑边。
4. **宁可少，不可错**。图与题对不上就不放。**当前模型没有图像输入能力**，看不到图片，只能靠课件页文本和截图 OCR 定位，所以必须核对"页码/OCR ↔ 图名 ↔ 题目"三者一致。
5. **一图一文件**。同一张图多处引用就重复引用同一路径，不要复制多份。
6. **文件名能认出来**：`图<章>-<序号>_<内容>.png`，放交付目录下的 `图/`。禁止 `image1.png`。

## 二、图源优先级

**第 1 步：翻本地课件。**

```bash
find ~/专业课文件/<学期>/<课程> -maxdepth 2 -iname "*.pdf"
```

有课件就**用课件做主体**——矢量线条锐利、无播放器 UI、有文本层能直接搜页码定位。

**第 2 步：本地没有（或不全），问用户。** 明确告诉用户"本地只有第 X、Y 章，缺哪些章"，再问课件在哪儿（学习通/雨课堂/班级群）。不要自己闷头去录屏里硬抠。

**第 3 步：确认没有课件，才用平台课件截图。** `scripts/fetch_ppt.py` 覆盖每次课实际讲到的画面，带 `ocrText` + 时间戳，比抽帧省事得多。平台的课件截屏是 PPT 运行时窗口截图，含菜单栏与黑边，必须裁。

## 三、流程

### Step 1　取图

**① 课件 PDF → PNG（首选）**

```bash
/opt/anaconda3/bin/python3 scripts/pdfpages.py --pdf "Chapter 02.pdf" --out /tmp/fig/ch2 --zoom 2
```

产出 `<名>_p%03d.png` + `_all.json`（每页 `text`，定位全靠它）。

> DSH 自带 python 没有 PyMuPDF，pip 也装不上（`code signature ... different Team IDs`）。**必须用 `/opt/anaconda3/bin/python3`**。

**② 平台课件截图**

```bash
python3 scripts/fetch_ppt.py --tecl-id 158288 --out /tmp/fig/all
```

产出 `<date>_<cid>_<idx>_<seek>.jpg` + `index.json`（含 `ocr`、`seek`、`cid`、`date`）。

### Step 2　清洗去重

```bash
python3 scripts/gallery.py --src /tmp/fig/all --index /tmp/fig/index.json --out /tmp/fig/gallery --json /tmp/fig/gallery.json
```

裁黑边/窗口边框（列/行黑占比 > 0.85 判为边框）、丢纯色空帧（`std < 3`）、dHash 去重（汉明距离 ≤ 12）、统一存 JPEG。

### Step 3　定位

```bash
python3 scripts/q.py --gallery /tmp/fig/gallery.json --pages /tmp/fig/ch2/_all.json 复合铰链 虚约束
```

按关键词同时搜**课件页文本**和**截图 OCR**，输出候选页码/图名。

定位纪律：一道题常常要 2–3 张图（题图 + 解答图 + 概念图），都要找齐；找到候选后**逐个核对**，页文字里有没有这道题的数据（`n=7`、`P₅=9` 这种数字最好认），对不上就换，不许"大概是这张"。

### Step 4　命名入库

按语义复制到交付目录 `图/`：

```
图1-17_内燃机曲柄滑块机构.png
图2-7_曲柄滑块瞬心法.png
```

### Step 5　插图

写映射表 `map.json`，一处定义、多文件共用：

```json
{"figdir": "图", "targets": [
  {"file": "xxx讲义.md", "prefixes": ["## "], "anchors": [
     {"match": "2.5 复合铰链", "figs": [{"num": "1-4", "file": "图1-4_复合铰链.png", "desc": "m 个构件共 (m−1) 个转动副。"}]}]}
]}
```

```bash
python3 scripts/insert_figures.py --map map.json --base /path/to/src
```

命中标题后插在第一段正文末尾；返回未命中的 anchor，**未命中必须为 0**。

### Step 6　校验

```bash
python3 scripts/verify.py --md x.md --base /path/to/src
```

md 里每个图片路径都存在，缺失为 0；docx 里 `image` 数量与 md 引用数一致。

## 四、脚本清单

| 脚本 | 作用 |
|---|---|
| `scripts/pdfpages.py` | 课件 PDF → 逐页 PNG + 文本索引 |
| `scripts/fetch_ppt.py` | 拉平台课件截图 + OCR 索引 |
| `scripts/gallery.py` | 裁黑边 / 丢空帧 / dHash 去重 → 图库 |
| `scripts/q.py` | 关键词搜课件页文本与截图 OCR |
| `scripts/insert_figures.py` | 按映射表把图插进 md |
| `scripts/verify.py` | 校验 md 引用与磁盘文件一一对应 |
