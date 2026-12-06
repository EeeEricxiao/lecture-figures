# lecture-figures

给课程复习资料配图的 Agent Skill。

## 缘起

期末复习资料写完之后发现一个问题：**例题的图看不到**。

讲义、题册里的机构简图、受力图、自由度计算图，全都在老师的课件里，
文字描述替代不了。复习的时候还是得回去翻 PPT，那资料就白做了。

于是做了这个流程：把课件里的图取出来，按题插进讲义和题册。

## 做什么

先把课件 PDF 渲染成逐页 PNG 并存下每页文字，再用关键词在页文字里搜题目数据
（`n=7`、`P₅=9` 这种最好认），定位到页码后按语义命名，最后插进 markdown。

## 脚本

| 脚本 | 作用 |
|---|---|
| `scripts/pdfpages.py` | 课件 PDF → 逐页 PNG + 文本索引 |
| `scripts/fetch_ppt.py` | 拉平台课件截图 + OCR 索引 |
| `scripts/gallery.py` | 裁黑边 / 丢空帧 / dHash 去重 → 图库 |
| `scripts/q.py` | 关键词搜课件页文本与截图 OCR |
| `scripts/insert_figures.py` | 按映射表把图插进 md |
| `scripts/verify.py` | 校验 md 引用与磁盘文件一一对应 |
