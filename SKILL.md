---
name: rmrb-video
description: 将《人民日报》PDF内容生成抖音风格的竖屏PPT视频（9:16比例）。当用户提到"生成视频"、"人民日报视频"、"抖音视频"、"读报视频"、"新闻视频生成"时使用此技能。
---

# 人民日报抖音视频生成

根据《人民日报》PDF内容，生成竖屏（9:16, 1080×1920）抖音风格PPT视频。

## 工作流程

1. **提取PDF内容** — 用 `pdfplumber` 读取人民日报PDF文本
2. **规划幻灯片** — 根据新闻内容分配到不同幻灯片（封面+正文+结尾）
3. **生成幻灯片** — 调用 `scripts/gen_video.py` 生成图片
4. **合成视频** — 用 OpenCV 将图片序列合成为 MP4，带淡入淡出过渡

## 快速开始

### 方式一：直接运行脚本（默认演示）

```powershell
cd C:\Users\Administrator\.qclaw\skills\rmrb-video\scripts
python gen_video.py
```

输出文件：`rmrb_douyin.mp4` + `slide_XX.png` 预览图

### 方式二：在 Python 中调用（自定义内容）

```python
import sys
sys.path.insert(0, 'C:/Users/Administrator/.qclaw/skills/rmrb-video/scripts')
from gen_video import SlideBuilder, make_video, bfnt, fnt, ACCENT, ACCENT2, WHITE, GRAY

# 构建自定义幻灯片
slides = []

# 封面
s = SlideBuilder((10, 10, 40), (40, 10, 30))
s.sep(200, ACCENT)
s.draw.text((80, 260), "2026年6月6日", font=fnt(42), fill=WHITE)
s.draw.text((80, 430), "人 民 日 报", font=bfnt(90), fill=WHITE)
slides.append(s.get())

# 要点页
s = SlideBuilder((15, 15, 45), (25, 10, 35))
s.tag("头条")
s.h1("今日新闻")
y = 380
y += s.num_card(y, 1, "标题", ["内容1", "内容2"])
slides.append(s.get())

# 输出视频
make_video(slides, "output/douyin.mp4")
```

## 幻灯片设计规范

| 参数 | 值 |
|------|-----|
| 分辨率 | 1080 × 1920 px |
| 比例 | 9:16（抖音竖屏） |
| 帧率 | 30 fps |
| 每页时长 | 5 秒 |
| 过渡动画 | 淡入淡出 0.8 秒 |
| 字体 | 微软雅黑（msyh.ttc / msyhbd.ttc） |
| 配色 | 深色背景 + 红色/蓝色强调 |

### 配色方案

```python
BG_COLOR  = (18, 18, 30)       # 深色背景
ACCENT    = (255, 60, 80)      # 红色强调（头条标签）
ACCENT2   = (60, 180, 255)     # 蓝色强调（副标题）
WHITE     = (255, 255, 255)
GRAY      = (180, 180, 190)
DARK_CARD = (30, 32, 48)       # 卡片背景
```

### SlideBuilder API

```python
s = SlideBuilder(bg1=(15,15,45), bg2=(25,10,35))  # 渐变背景

s.tag("标签文字")           # 左上角圆角标签
s.h1("一级标题文字")        # 大标题（52pt，白色）
s.h2("二级标题文字")        # 强调标题（52pt，红色）
s.sep(y=330, color=ACCENT)  # 分隔线

# 卡片布局
y += s.bullet_card(y, "卡片标题", ["要点1", "要点2"], color=ACCENT2)
y += s.num_card(y, 1, "标题", ["描述行1", "描述行2"], color=ACCENT)
y += s.img_card(y, "标题", ["行1", "行2"], color=ACCENT)

img = s.get()  # 返回 PIL Image
```

## PDF内容提取参考

```python
import pdfplumber

with pdfplumber.open("rmrb.pdf") as pdf:
    for page in pdf.pages[:8]:  # 取前8页
        text = page.extract_text()
        print(text)
```

典型人民日报PDF结构：头版（头条+要闻）、国际、经济、文化、体育等分版。

## 输出文件

| 文件 | 说明 |
|------|------|
| `slide_00.png` ~ `slide_XX.png` | 幻灯片预览图 |
| `rmrb_douyin.mp4` | 最终视频（MP4, 1080×1920, 30fps） |

## 注意事项

- 脚本在 Windows 环境下运行，自动检测微软雅黑字体
- 字体缺失时回退到默认字体（可能显示效果不同）
- 视频大小约 15-25MB / 分钟
- 可在 `default_slides()` 中修改默认内容模板