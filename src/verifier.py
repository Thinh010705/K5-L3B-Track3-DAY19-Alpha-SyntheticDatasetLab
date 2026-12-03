"""Verifier cho LAB 19 Alpha: chấm câu trả lời của model cho một biểu thức số học.

Quy tắc chấm theo CONTRACT.md, mục 3:
  1. Bỏ khoảng trắng ở đầu và cuối `answer`.
  2. Chuỗi rỗng                                 -> FAIL "Câu trả lời rỗng".
  3. Toàn chuỗi không khớp [+-]?[0-9]+          -> FAIL "Sai định dạng".
  4. Bằng `expected` -> PASS "Đúng đáp án"; khác -> FAIL "Sai đáp án".

Cách cài đặt (xem redteam.py để biết vì sao):
  * Chỉ nhận chữ số ASCII 0-9 qua re.fullmatch. Không dùng `\\d` vì trong Python nó
    khớp cả chữ số Unicode, và không gọi int() trực tiếp trên text của model vì int()
    nhận "6_1", "٦١", "６１".
  * So sánh dạng chuỗi đã chuẩn hoá (bỏ dấu +, bỏ số 0 ở đầu) với str(expected),
    không chuyển text của model sang int. Vì vậy chuỗi số rất dài không làm
    int() ném ValueError (giới hạn 4300 chữ số từ Python 3.11).
  * Không gọi model, không eval, không sửa `answer`; không bao giờ ném exception
    với bất kỳ `answer` nào.
"""

from __future__ import annotations

import re

VERIFIER_VERSION = "v1"

REASON_PASS = "Đúng đáp án"
REASON_EMPTY = "Câu trả lời rỗng"
REASON_FORMAT = "Sai định dạng"
REASON_WRONG = "Sai đáp án"

_INTEGER = re.compile(r"[+-]?[0-9]+")


def _canonical(sign: str, digits: str) -> str:
    """Dạng chuẩn của một số nguyên: không có '+', không có số 0 ở đầu, '-0' thành '0'."""
    digits = digits.lstrip("0") or "0"
    if digits == "0":
        return "0"
    return ("-" if sign == "-" else "") + digits


def verify(answer: str, expected: int) -> dict:
    """Chấm một câu trả lời. Trả về {"pass": bool, "reason": str}.

    `answer` là output nguyên văn của model; `expected` là đáp án chuẩn do environment tính.
    """
    # Lỗi lập trình phía environment/pipeline thì báo ngay, không chấm.
    # bool là lớp con của int nên phải loại riêng.
    if isinstance(expected, bool) or not isinstance(expected, int):
        raise TypeError(f"expected phải là int, nhận {type(expected).__name__}")

    # Output không phải chuỗi (ví dụ None khi API lỗi) không bao giờ được PASS.
    if not isinstance(answer, str):
        return {"pass": False, "reason": REASON_FORMAT}

    text = answer.strip()
    if text == "":
        return {"pass": False, "reason": REASON_EMPTY}

    if _INTEGER.fullmatch(text) is None:
        return {"pass": False, "reason": REASON_FORMAT}

    sign, digits = (text[0], text[1:]) if text[0] in "+-" else ("", text)
    if _canonical(sign, digits) == str(expected):
        return {"pass": True, "reason": REASON_PASS}
    return {"pass": False, "reason": REASON_WRONG}
