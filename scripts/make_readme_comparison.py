#!/usr/bin/env python3
"""Render the README's one-glance declarative regression comparison from archived real outcomes.

Source: examples/declarative-acceptance/evidence/logs/03-initial-test, 05-damaged-regression and
06-restored-regression.  This is a designed summary graphic, not a terminal screenshot.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "readme-pass-fail-pass.png"
W, H = 1600, 860
BG = "#081321"
CARD = "#102136"
CARD_BORDER = "#223b56"
WHITE = "#f4f8fc"
MUTED = "#9eb1c8"
CYAN = "#42d7e8"
GREEN = "#43e0a0"
RED = "#ff657a"
AMBER = "#ffd166"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size=size)


REGULAR = r"C:\Windows\Fonts\msyh.ttc"
BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
MONO_REG = r"C:\Windows\Fonts\consola.ttf"
F = {}


def get(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key not in F:
        F[key] = font({"regular": REGULAR, "bold": BOLD, "mono": MONO_REG}[kind], size)
    return F[key]


def text(d: ImageDraw.ImageDraw, xy: tuple[int, int], value: str, kind: str, size: int, fill: str, anchor: str = "la") -> None:
    d.text(xy, value, font=get(kind, size), fill=fill, anchor=anchor)


def check(d: ImageDraw.ImageDraw, x: int, y: int, color: str, ok: bool) -> None:
    if ok:
        d.line([(x, y + 12), (x + 8, y + 21), (x + 23, y + 2)], fill=color, width=4, joint="curve")
    else:
        d.line([(x + 2, y + 3), (x + 20, y + 21)], fill=color, width=4)
        d.line([(x + 20, y + 3), (x + 2, y + 21)], fill=color, width=4)


def card(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, title: str, verdict: str, color: str, metric: str, exit_code: str, rows: list[tuple[bool, str, str]]) -> None:
    d.rounded_rectangle((x, y, x + w, y + h), radius=26, fill=CARD, outline=CARD_BORDER, width=2)
    # Top accent and verdict.
    d.rounded_rectangle((x + 28, y + 28, x + 40, y + 72), radius=6, fill=color)
    text(d, (x + 58, y + 24), title, "bold", 32, WHITE)
    text(d, (x + w - 34, y + 20), verdict, "mono", 38, color, "ra")
    text(d, (x + 34, y + 94), metric, "bold", 45, WHITE)
    text(d, (x + w - 34, y + 108), exit_code, "mono", 26, color, "ra")
    d.line((x + 32, y + 166, x + w - 32, y + 166), fill=CARD_BORDER, width=2)
    row_y = y + 192
    for ok, label, detail in rows:
        check(d, x + 35, row_y + 1, GREEN if ok else RED, ok)
        text(d, (x + 76, row_y - 2), label, "regular", 27, WHITE if ok else "#ffd7dc")
        if detail:
            text(d, (x + 76, row_y + 32), detail, "regular", 19, MUTED)
            row_y += 72
        else:
            row_y += 56


def main() -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # Brand line and headline.
    text(d, (52, 38), "EPRJ3 DOCTOR · 改版验收与基线回归", "bold", 28, CYAN)
    text(d, (52, 86), "同一条断言回归：改前 PASS，改坏 FAIL，修好后 PASS", "bold", 44, WHITE)
    text(d, (1550, 56), "5 条断言 · 同一份冻结基线", "regular", 24, MUTED, "ra")
    y, h, w, gap = 184, 552, 482, 25
    xs = [52, 52 + w + gap, 52 + 2 * (w + gap)]
    card(
        d, xs[0], y, w, h, "改前", "PASS", GREEN, "5 / 5 通过", "exit 0",
        [
            (True, "J1、U1 保持在基线位置", "位移容差 0.05 mm"),
            (True, "GND 最小线宽 ≥ 0.25 mm", "track_width_min"),
            (True, "J1.1 仍连接 VCC", "preserve_pad_net"),
            (True, "无新增 error / warning", "no_new_findings"),
        ],
    )
    card(
        d, xs[1], y, w, h, "改坏", "FAIL", RED, "1 通过 / 4 失败", "exit 1",
        [
            (False, "J1 位置超出容差", "实际位移 1.27 mm；U1 位置仍 PASS"),
            (False, "GND 走线低于 0.25 mm", "最短 0.1016 mm，两段同时命中"),
            (False, "J1.1 网络由 VCC 变为 GND", "pad_net_changed"),
            (False, "新增 2 条 E004 finding", "未被破坏的 U1 位置断言保持 PASS"),
        ],
    )
    card(
        d, xs[2], y, w, h, "修好后", "PASS", GREEN, "5 / 5 通过", "exit 0",
        [
            (True, "恢复原始工程后重新回归", "initial → restored"),
            (True, "文件哈希与初始逐字节一致", "恢复后重新运行五条断言"),
            (True, "失败项全部回到 PASS", "基线与规格保持同一绑定"),
            (True, "正常布局微调仍有空间", "只移动未受保护的 R4：同样 5/5 PASS"),
        ],
    )
    # Footer evidence line.
    d.line((52, 772, 1548, 772), fill=CARD_BORDER, width=2)
    text(d, (52, 790), "确定性离线样例 · 核心 test / regression 实跑结果", "regular", 24, MUTED)
    text(d, (1548, 790), "来源：examples/declarative-acceptance/evidence/logs", "regular", 22, MUTED, "ra")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    print(f"wrote {OUT} {OUT.stat().st_size} bytes {img.size}")


if __name__ == "__main__":
    main()
