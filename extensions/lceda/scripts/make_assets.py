#!/usr/bin/env python3
"""生成 EPRJ3 Doctor 扩展素材：logo（1:1 PNG）与 banner（64:27 JPEG）。

仅依赖 Pillow。输出到 ../images/。第三方开源工具标识，不使用嘉立创官方商标。
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "images"
IMAGES.mkdir(parents=True, exist_ok=True)

BG_TOP = (16, 42, 84)
BG_BOTTOM = (9, 24, 52)
ACCENT = (64, 196, 255)
WHITE = (245, 250, 255)


def rounded_bg(size: int) -> Image.Image:
    img = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        t = y / max(1, size - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3))
        d.line([(0, y), (size, y)], fill=c)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=size // 8, fill=255)
    out = Image.new("RGB", (size, size), (255, 255, 255))
    out.paste(img, (0, 0), mask)
    return out


def make_logo(size: int = 512) -> None:
    img = rounded_bg(size)
    d = ImageDraw.Draw(img)
    s = size / 512.0
    # 电路走线（左下 → 中心），象征 PCB
    trace = [(70, 400), (150, 400), (200, 350), (200, 300)]
    d.line([(int(x * s), int(y * s)) for x, y in trace], fill=ACCENT, width=int(14 * s))
    for x, y in [(70, 400), (200, 300)]:
        r = int(20 * s)
        cx, cy = int(x * s), int(y * s)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ACCENT)
    # 医用十字（Doctor），白色圆角
    cx, cy = int(300 * s), int(240 * s)
    arm, thick = int(130 * s), int(58 * s)
    d.rounded_rectangle([cx - thick // 2, cy - arm, cx + thick // 2, cy + arm], radius=int(18 * s), fill=WHITE)
    d.rounded_rectangle([cx - arm, cy - thick // 2, cx + arm, cy + thick // 2], radius=int(18 * s), fill=WHITE)
    # 十字中心检测点
    r = int(20 * s)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BG_TOP)
    # 底部文字位（简洁点阵，避免字体依赖）：三个点象征检查项
    for i, x in enumerate((200, 256, 312)):
        r = int(12 * s)
        cx2 = int(x * s)
        cy2 = int(440 * s)
        d.ellipse([cx2 - r, cy2 - r, cx2 + r, cy2 + r], fill=ACCENT if i == 1 else WHITE)
    img.save(IMAGES / "logo.png", "PNG")
    print("logo:", IMAGES / "logo.png")


def make_banner(w: int = 1280, h: int = 540) -> None:
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=c)
    # 网格电路纹理
    for x in range(0, w, 64):
        d.line([(x, 0), (x, h)], fill=(255, 255, 255, 8), width=1)
    for y in range(0, h, 64):
        d.line([(0, y), (w, y)], fill=(255, 255, 255, 8), width=1)
    logo = Image.open(IMAGES / "logo.png").resize((360, 360))
    img.paste(logo, (80, 90))
    d.text((500, 180), "EPRJ3 Doctor", fill=WHITE)
    d.text((500, 230), "工程体检与验收 · 嘉立创EDA专业版原生扩展", fill=ACCENT)
    d.text((500, 280), "检查 → 发现 → 定位 → 证据", fill=(180, 200, 220))
    img.save(IMAGES / "banner.jpg", "JPEG", quality=90)
    print("banner:", IMAGES / "banner.jpg")


if __name__ == "__main__":
    make_logo()
    make_banner()