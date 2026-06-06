# -*- coding: utf-8 -*-
"""
人民日报抖音风格视频生成器
用法: python gen_video.py [输出目录]
依赖: Pillow, opencv-python
"""
import os, sys, textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ── 默认参数 ──────────────────────────────────────────────
W, H = 1080, 1920        # 抖音竖屏 9:16
FPS = 30
SLIDE_SEC = 5            # 每页停留秒数
TRANSITION_SEC = 0.8    # 过渡动画秒数

# ── 颜色 ─────────────────────────────────────────────────
BG_COLOR  = (18, 18, 30)
ACCENT    = (255, 60, 80)    # 红色强调
ACCENT2   = (60, 180, 255)  # 蓝色强调
WHITE     = (255, 255, 255)
GRAY      = (180, 180, 190)
DARK_CARD = (30, 32, 48)

# ── 字体检测 ─────────────────────────────────────────────
def _font(path):
    if os.path.exists(path):
        return ImageFont.truetype(path)
    return ImageFont.load_default()

FONT_REG  = _font(os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'msyh.ttc'))
FONT_BOLD = _font(os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'msyhbd.ttc'))

def fnt(size):   return FONT_REG  .font_variant(size=size)
def bfnt(size):  return FONT_BOLD .font_variant(size=size)

# ── 基础绘图工具 ──────────────────────────────────────────
def grad_bg(img, color1, color2):
    """从上到下线性渐变"""
    draw = ImageDraw.Draw(img)
    w, h = img.size
    for y in range(h):
        t = y / h
        r = int(color1[0] + (color2[0] - color1[0]) * t)
        g = int(color1[1] + (color2[1] - color1[1]) * t)
        b = int(color1[2] + (color2[2] - color1[1]) - color1[2]) * t
        draw.line([(0, y), (w, y)], fill=(r, g, b))

def card(draw, x, y, w, h, radius=20, color=DARK_CARD):
    draw.rounded_rectangle([(x, y), (x+w, y+h)], radius=radius, fill=color)

def wrap(text, font, max_w, draw):
    """中文自动换行，返回行列表"""
    lines = []
    for para in text.split('\n'):
        para = para.strip()
        if not para:
            lines.append('')
            continue
        line = ''
        for ch in para:
            test = line + ch
            bw = font.getbbox(test)[2] - font.getbbox(test)[0]
            if bw > max_w:
                lines.append(line)
                line = ch
            else:
                line = test
        if line:
            lines.append(line)
    return lines

def txt_c(draw, text, font, y, w, fill=WHITE):
    bw = font.getbbox(text)[2] - font.getbbox(text)[0]
    draw.text(((w - bw) // 2, y), text, font=font, fill=fill)

def txt_l(draw, text, font, x, y, fill=WHITE, max_w=None, lh=None):
    """左对齐文本，支持自动换行"""
    if max_w:
        lines = wrap(text, font, max_w, draw)
        lh = lh or (font.getbbox('A')[3] - font.getbbox('A')[1] + 10)
        for i, line in enumerate(lines):
            draw.text((x, y + i * lh), line, font=font, fill=fill)
        return len(lines) * lh
    else:
        draw.text((x, y), text, font=font, fill=fill)
        return font.getbbox(text)[3] - font.getbbox(text)[1] + 10

# ── 内置幻灯片生成器 ─────────────────────────────────────
class SlideBuilder:
    def __init__(self, bg1=None, bg2=None):
        self.img = Image.new('RGB', (W, H), BG_COLOR)
        self.draw = ImageDraw.Draw(self.img)
        if bg1 and bg2:
            self._grad(bg1, bg2)

    def _grad(self, c1, c2):
        draw = self.draw
        for y in range(H):
            t = y / H
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)
            draw.line([(0, y), (W, y)], fill=(r, g, b))

    def tag(self, text, x=80, y=80, color=ACCENT):
        self.draw.rounded_rectangle([(x, y), (x+len(text)*38, y+52)], radius=8, fill=color)
        self.draw.text((x+16, y+8), text, font=bfnt(34), fill=WHITE)

    def h1(self, text, x=80, y=170):
        self.draw.text((x, y), text, font=bfnt(52), fill=WHITE)

    def h2(self, text, x=80, y=240):
        self.draw.text((x, y), text, font=bfnt(52), fill=ACCENT)

    def sep(self, y=330, color=ACCENT):
        self.draw.rounded_rectangle([(80, y), (W-80, y+6)], radius=3, fill=color)

    def bullet_card(self, y, title, items, color=ACCENT2):
        """带左侧色条的要点卡片"""
        h = 80 + len(items) * 50
        card(self.draw, 60, y, W-120, h)
        self.draw.rounded_rectangle([(60, y), (66, y+h)], radius=3, fill=color)
        self.draw.text((110, y+15), title, font=bfnt(36), fill=color)
        iy = y + 70
        for item in items:
            self.draw.text((130, iy), '• ' + item, font=fnt(30), fill=GRAY)
            iy += 48
        return h + 25

    def num_card(self, y, num, title, desc_lines, color=ACCENT):
        """带编号圆圈的卡片"""
        h = 80 + len(desc_lines) * 48
        card(self.draw, 60, y, W-120, h)
        # 编号圆
        cx, cy = 120, y + 42
        self.draw.ellipse([(cx-25, cy-25), (cx+25, cy+25)], fill=color)
        self.draw.text((cx-14, cy-20), str(num), font=bfnt(30), fill=WHITE)
        # 标题
        self.draw.text((170, y+20), title, font=bfnt(36), fill=ACCENT2)
        # 描述
        iy = y + 75
        for line in desc_lines:
            self.draw.text((170, iy), line, font=fnt(30), fill=GRAY)
            iy += 46
        return h + 20

    def img_card(self, y, title, lines, color=ACCENT):
        """普通信息卡片"""
        h = 70 + len(lines) * 45
        card(self.draw, 60, y, W-120, h)
        self.draw.text((100, y+15), title, font=bfnt(36), fill=WHITE)
        iy = y + 68
        for line in lines:
            self.draw.text((120, iy), line, font=fnt(30), fill=GRAY)
            iy += 44
        return h + 18

    def get(self):
        return self.img


# ── 默认幻灯片内容（可完全替换）──────────────────────────
def default_slides():
    """生成默认演示幻灯片（可按需修改或传入自定义内容）"""
    slides = []

    # Slide 0: 封面
    s = SlideBuilder((10, 10, 40), (40, 10, 30))
    s.sep(200, ACCENT)
    txt_c(s.draw, "2026年6月6日", fnt(42), 260, W)
    txt_c(s.draw, "星期五  农历丙午年四月廿一", fnt(32), 320, W)
    txt_c(s.draw, "人 民 日 报", bfnt(90), 430, W)
    txt_c(s.draw, "今 日 头 条", bfnt(72), 560, W)
    s.sep(680, (60, 60, 80))
    txt_c(s.draw, "第28455期  今日8版", fnt(36), 710, W)
    card(s.draw, 80, 800, W-160, 580, color=(25, 28, 45))
    s.draw.rounded_rectangle([(80, 800), (160, 810)], radius=3, fill=ACCENT)
    y = 840
    for line in [
        "习近平同老挝国家主席通伦举行会谈",
        "携手打造新时代全天候中老命运共同体",
        "习近平将对朝鲜进行国事访问",
        "李强主持国务院常务会议",
        "韩正出席圣彼得堡国际经济论坛",
    ]:
        s.draw.text((120, y), "• " + line, font=fnt(32), fill=WHITE)
        y += 60
    s.sep(H-160, (60, 60, 80))
    txt_c(s.draw, "每日新闻  一览无余", fnt(30), H-130, W, (100, 100, 120))
    slides.append(s.get())

    # Slide 1: 要点列表（示例）
    s = SlideBuilder((15, 15, 45), (25, 10, 35))
    s.tag("头条焦点")
    s.h1("今日要点一览")
    s.sep()
    y = 380
    for i, (title, *lines) in enumerate([
        ("中老会谈", "深化两党治国经验交流", "推进中老铁路沿线开发"),
        ("访朝安排", "6月8日至9日，时隔7年再次访朝", "《中朝友好合作互助条约》签订65周年"),
        ("国务院会议", "审议通过就业优先\"十五五\"规划", "研究新型工业化和未来产业发展"),
    ]):
        y += s.num_card(y, i+1, title, lines)
    slides.append(s.get())

    # Slide 2: 结尾
    s = SlideBuilder((10, 10, 40), (40, 10, 30))
    txt_c(s.draw, "人 民 日 报", bfnt(80), 620, W)
    s.sep(740, ACCENT)
    txt_c(s.draw, "2026年6月6日", fnt(40), 780, W)
    txt_c(s.draw, "关注我  每日读报", bfnt(48), 900, W, ACCENT2)
    txt_c(s.draw, "新闻不缺席  见证时代", fnt(34), 990, W, (100, 100, 120))
    slides.append(s.get())

    return slides


# ── 视频合成 ─────────────────────────────────────────────
def make_video(slides, output_path, fps=FPS, slide_sec=SLIDE_SEC,
               trans_sec=TRANSITION_SEC):
    """将幻灯片列表合成为 MP4 视频"""
    import cv2
    total_f = int(slide_sec * fps)
    trans_f  = int(trans_sec * fps)

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (W, H))

    for idx, slide in enumerate(slides):
        frame = cv2.cvtColor(np.array(slide), cv2.COLOR_RGB2BGR)
        main_f = total_f - trans_f
        for _ in range(main_f):
            out.write(frame)
        if idx < len(slides) - 1:
            next_f = cv2.cvtColor(np.array(slides[idx+1]), cv2.COLOR_RGB2BGR)
            for f in range(trans_f):
                alpha = f / trans_f
                blended = cv2.addWeighted(frame, 1-alpha, next_f, alpha, 0)
                out.write(blended)

    out.release()
    size_kb = os.path.getsize(output_path) // 1024
    print(f"视频已生成: {output_path}")
    print(f"分辨率: {W}x{H}  帧率: {fps}fps  大小: {size_kb//1024}MB")


# ── 主入口 ───────────────────────────────────────────────
def main(output_dir=None, custom_slides=None):
    output_dir = output_dir or os.path.dirname(os.path.abspath(__file__))
    slides = custom_slides if custom_slides else default_slides()

    # 保存幻灯片预览图
    for i, s in enumerate(slides):
        s.save(os.path.join(output_dir, f"slide_{i:02d}.png"), quality=95)
    print(f"共生成 {len(slides)} 张幻灯片")

    out = os.path.join(output_dir, "rmrb_douyin.mp4")
    make_video(slides, out)
    return out


if __name__ == '__main__':
    out_dir = sys.argv[1] if len(sys.argv) > 1 else None
    main(out_dir)