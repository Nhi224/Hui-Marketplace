"""Biểu đồ tĩnh dạng SVG cho báo cáo (Bước 2.3, 6.1) — chỉ dùng thư viện chuẩn, không cần matplotlib.

Quy ước trình bày: một màu xanh (#257de0) cho chuỗi số liệu duy nhất; lưới nhạt, trục xám; nhãn chữ dùng màu chữ,
không dùng màu chuỗi; mỗi cột / điểm có <title> để rê chuột thấy giá trị. Ma trận tương quan dùng thang phân kỳ
xanh – xám – đỏ (−1 … 0 … +1) và in số trong ô.
"""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Sequence

BLUE = "#257de0"
INK, INK2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
FONT = "font-family:Segoe UI,Arial,sans-serif"
W, H = 720, 400
ML, MR, MT, MB = 70, 20, 56, 64


def _nice_max(v: float) -> float:
    if v <= 0:
        return 1.0
    import math
    e = 10 ** math.floor(math.log10(v))
    for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * e >= v:
            return m * e
    return 10 * e


def _frame(title: str, subtitle: str, body: list[str], w: int = W, h: int = H) -> str:
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="{escape(title)}">',
        f'<rect width="{w}" height="{h}" fill="{SURFACE}"/>',
        f'<text x="{ML}" y="24" style="{FONT};font-size:16px;font-weight:600" fill="{INK}">{escape(title)}</text>',
        f'<text x="{ML}" y="43" style="{FONT};font-size:12px" fill="{INK2}">{escape(subtitle)}</text>',
    ]
    return "\n".join(head + body + ["</svg>"])


def _y_axis(ymax: float, fmt, x0: int, x1: int, y0: int, y1: int, label: str) -> list[str]:
    out = []
    for i in range(5):
        v = ymax * i / 4
        y = y1 - (y1 - y0) * i / 4
        out.append(f'<line x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID if i else AXIS}" stroke-width="1"/>')
        out.append(f'<text x="{x0 - 8}" y="{y + 4:.1f}" text-anchor="end" style="{FONT};font-size:11px" fill="{INK2}">{escape(fmt(v))}</text>')
    out.append(f'<text transform="translate(16,{(y0 + y1) / 2:.0f}) rotate(-90)" text-anchor="middle" '
               f'style="{FONT};font-size:12px" fill="{INK2}">{escape(label)}</text>')
    return out


def bar_chart(path: str | Path, categories: Sequence[str], values: Sequence[float], title: str, subtitle: str,
              y_label: str, x_label: str = "", fmt=lambda v: f"{v:g}", value_labels: bool = True) -> None:
    x0, x1, y0, y1 = ML, W - MR, MT + 10, H - MB
    ymax = _nice_max(max(values) if values else 1)
    n = max(len(values), 1)
    slot = (x1 - x0) / n
    bw = max(2.0, min(48.0, slot * 0.7))
    body = _y_axis(ymax, fmt, x0, x1, y0, y1, y_label)
    for i, (c, v) in enumerate(zip(categories, values)):
        cx = x0 + slot * (i + 0.5)
        h = (y1 - y0) * (v / ymax)
        r = min(4.0, bw / 2, h)
        top = y1 - h
        # cột bo 4px ở đầu dữ liệu, chân cột vuông trên đường gốc
        body.append(
            f'<path d="M{cx - bw / 2:.1f},{y1} V{top + r:.1f} Q{cx - bw / 2:.1f},{top:.1f} {cx - bw / 2 + r:.1f},{top:.1f} '
            f'H{cx + bw / 2 - r:.1f} Q{cx + bw / 2:.1f},{top:.1f} {cx + bw / 2:.1f},{top + r:.1f} V{y1} Z" fill="{BLUE}">'
            f'<title>{escape(str(c))}: {escape(fmt(v))}</title></path>')
        if value_labels and n <= 12:
            body.append(f'<text x="{cx:.1f}" y="{top - 6:.1f}" text-anchor="middle" style="{FONT};font-size:11px" '
                        f'fill="{INK}">{escape(fmt(v))}</text>')
        if n <= 24 or i % max(1, n // 12) == 0:
            body.append(f'<text x="{cx:.1f}" y="{y1 + 16}" text-anchor="middle" style="{FONT};font-size:11px" '
                        f'fill="{INK2}">{escape(str(c))}</text>')
    if x_label:
        body.append(f'<text x="{(x0 + x1) / 2:.0f}" y="{H - 18}" text-anchor="middle" style="{FONT};font-size:12px" '
                    f'fill="{INK2}">{escape(x_label)}</text>')
    Path(path).write_text(_frame(title, subtitle, body), encoding="utf-8")


def line_chart(path: str | Path, xs: Sequence[int], ys: Sequence[float], title: str, subtitle: str, y_label: str,
               x_label: str, fmt=lambda v: f"{v:g}", split_after: int | None = None, split_labels=("", "")) -> None:
    x0, x1, y0, y1 = ML, W - MR, MT + 10, H - MB
    ymax = _nice_max(max(ys) if ys else 1)
    lo, hi = min(xs), max(xs)

    def px(x):
        return x0 + (x1 - x0) * (x - lo) / max(hi - lo, 1)

    def py(y):
        return y1 - (y1 - y0) * y / ymax

    body = _y_axis(ymax, fmt, x0, x1, y0, y1, y_label)
    if split_after is not None:
        sx = (px(split_after) + px(split_after + 1)) / 2
        body.append(f'<line x1="{sx:.1f}" x2="{sx:.1f}" y1="{y0}" y2="{y1}" stroke="{AXIS}" stroke-dasharray="4 4"/>')
        body.append(f'<text x="{sx - 6:.1f}" y="{y0 + 12}" text-anchor="end" style="{FONT};font-size:11px" fill="{INK2}">{escape(split_labels[0])}</text>')
        body.append(f'<text x="{sx + 6:.1f}" y="{y0 + 12}" style="{FONT};font-size:11px" fill="{INK2}">{escape(split_labels[1])}</text>')
    pts = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in zip(xs, ys))
    body.append(f'<polyline points="{pts}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linejoin="round"/>')
    for x, y in zip(xs, ys):
        body.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="4" fill="{BLUE}" stroke="{SURFACE}" stroke-width="2">'
                    f'<title>{escape(str(x))}: {escape(fmt(y))}</title></circle>')
        body.append(f'<text x="{px(x):.1f}" y="{y1 + 16}" text-anchor="middle" style="{FONT};font-size:11px" fill="{INK2}">{x}</text>')
    body.append(f'<text x="{(x0 + x1) / 2:.0f}" y="{H - 18}" text-anchor="middle" style="{FONT};font-size:12px" fill="{INK2}">{escape(x_label)}</text>')
    Path(path).write_text(_frame(title, subtitle, body), encoding="utf-8")


def _diverging(v: float) -> str:
    """−1 → xanh #1757ac, 0 → xám #efefef, +1 → đỏ #c62e2f (nội suy tuyến tính trong RGB)."""
    def lerp(a, b, t):
        return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
    mid, neg, pos = (0xEF, 0xEF, 0xEF), (0x17, 0x57, 0xAC), (0xC6, 0x2E, 0x2F)
    t = max(-1.0, min(1.0, v))
    c = lerp(mid, neg, -t) if t < 0 else lerp(mid, pos, t)
    return "#%02x%02x%02x" % c


def heatmap(path: str | Path, labels: Sequence[str], matrix: Sequence[Sequence[float]], title: str, subtitle: str) -> None:
    n = len(labels)
    cell = 52
    left, top = 170, 70
    w, h = left + cell * n + 30, top + cell * n + 120
    body = []
    for i, li in enumerate(labels):
        body.append(f'<text x="{left - 8}" y="{top + cell * i + cell / 2 + 4:.0f}" text-anchor="end" style="{FONT};font-size:11px" fill="{INK}">{escape(li)}</text>')
        body.append(f'<text transform="translate({left + cell * i + cell / 2:.0f},{top + cell * n + 10}) rotate(40)" '
                    f'style="{FONT};font-size:11px" fill="{INK}">{escape(li)}</text>')
        for j in range(n):
            v = matrix[i][j]
            fill = _diverging(v)
            ink = "#ffffff" if abs(v) > 0.55 else INK
            body.append(f'<rect x="{left + cell * j + 1}" y="{top + cell * i + 1}" width="{cell - 2}" height="{cell - 2}" '
                        f'fill="{fill}"><title>{escape(li)} × {escape(labels[j])}: {v:+.2f}</title></rect>')
            body.append(f'<text x="{left + cell * j + cell / 2:.0f}" y="{top + cell * i + cell / 2 + 4:.0f}" text-anchor="middle" '
                        f'style="{FONT};font-size:11px" fill="{ink}">{v:+.2f}</text>')
    Path(path).write_text(_frame(title, subtitle, body, w, h), encoding="utf-8")
