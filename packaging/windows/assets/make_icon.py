# -*- coding: utf-8 -*-
"""原创产品图标：芯片 + 心电脉冲（Doctor 信号），石墨灰底 + 青绿强调。

与 launcher/static/logo.svg 同一设计。构建时用 ``--out-dir <staging assets>``
把 app.ico/app.png/logo.ico 全部写入独立 build dir，不触碰源码树；仅在显式
手动重新生成源图标时才省略 --out-dir（默认仍为 assets 目录）。
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
WIN = HERE.parent
TEAL = (45, 212, 191, 255)
BG = (22, 25, 31, 255)
BORDER = (42, 47, 58, 255)


def render(size: int) -> Image.Image:
    s = size / 64.0
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def R(*v):
        return [x * s for x in v]

    d.rounded_rectangle(R(2, 2, 62, 62), radius=12 * s, fill=BG, outline=BORDER, width=max(1, round(1.5 * s)))
    pin_w = max(1, round(2.4 * s))
    for x in (22, 32, 42):
        d.line(R(x, 10, x, 16), fill=TEAL, width=pin_w)
        d.line(R(x, 48, x, 54), fill=TEAL, width=pin_w)
    for y in (22, 32, 42):
        d.line(R(10, y, 16, y), fill=TEAL, width=pin_w)
        d.line(R(48, y, 54, y), fill=TEAL, width=pin_w)
    d.rounded_rectangle(R(16, 16, 48, 48), radius=5 * s, outline=TEAL, width=max(1, round(2.6 * s)))
    pulse = R(21, 34, 27, 34, 30, 25, 35, 40, 38, 34, 43, 34)
    d.line(pulse, fill=TEAL, width=max(1, round(2.8 * s)), joint="curve")
    r = 2.2 * s
    d.ellipse([45 * s - r, 34 * s - r, 45 * s + r, 34 * s + r], fill=TEAL)
    return img


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=HERE, help="图标输出目录（构建期传独立 staging）")
    args = parser.parse_args(argv)
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    base = render(256)
    ico_path = out_dir / "app.ico"
    base.save(ico_path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    base.save(out_dir / "app.png")
    logo_path = out_dir / "logo.ico"
    base.save(logo_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print(f"[icon] {ico_path} ({ico_path.stat().st_size} bytes)")
    print(f"[icon] {logo_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
