"""Quy ước làm tròn duy nhất của dự án (policy.yaml › rounding). [AB-mới]

- round_half_up: Score, ngưỡng T, gap (QĐ-3). Không dùng round() của Python (làm tròn về số chẵn: 84.5 → 84).
- largest_remainder: điểm thành phần hiển thị nguyên, tổng luôn bằng Score (QĐ-L2-5).
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal


def round_half_up(x: float) -> int:
    """Làm tròn nửa lên theo giá trị thập phân in ra của x (84.5 → 85, 2.5 → 3, -0.5 → -1)."""
    return int(Decimal(repr(float(x))).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def largest_remainder(values: list[float], total: int) -> list[int]:
    """Phân bổ số nguyên cho từng phần sao cho tổng đúng bằng `total` (phương pháp Hamilton).

    Bước 1 lấy phần nguyên dưới (floor); bước 2 cộng 1 cho các phần có phần dư lớn nhất cho tới khi đủ tổng.
    Hòa phần dư thì ưu tiên phần đứng trước (tất định). Chênh lệch (total − Σfloor) có thể âm khi các giá trị
    có tổng lớn hơn total; khi đó trừ 1 ở các phần có phần dư nhỏ nhất.
    """
    if not values:
        if total != 0:
            raise ValueError("Danh sách rỗng chỉ phân bổ được tổng 0")
        return []
    floors = [math.floor(v) for v in values]
    remainders = [v - f for v, f in zip(values, floors)]
    diff = total - sum(floors)
    order_desc = sorted(range(len(values)), key=lambda i: (-remainders[i], i))
    result = floors[:]
    if diff >= 0:
        for step in range(diff):
            result[order_desc[step % len(values)]] += 1
    else:
        order_asc = sorted(range(len(values)), key=lambda i: (remainders[i], i))
        for step in range(-diff):
            result[order_asc[step % len(values)]] -= 1
    return result
