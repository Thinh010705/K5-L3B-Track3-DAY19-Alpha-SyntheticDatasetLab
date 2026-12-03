"""Red team cho verifier: chạy các output cố tình lách qua 2 cách cài đặt ngây thơ
và qua verifier thật (verifier.py), in bảng Markdown để dán vào README.

Chạy từ thư mục gốc repo:
      python -m src.redteam                    (in ra màn hình)
      python -X utf8 -m src.redteam > data/redteam.md

Hai cách ngây thơ đều trông như làm đúng CONTRACT.md mục 3:
  naive_int   : int(answer.strip()), bắt ValueError -> FAIL.
  naive_regex : re.fullmatch(r"[+-]?\\d+", s) rồi int(s).  (\\d của Python khớp chữ số Unicode)
Cả hai chỉ là baseline để so sánh, không phải code nhóm đã dùng để chấm dữ liệu.
"""

from __future__ import annotations

import re
import sys

from src.verifier import VERIFIER_VERSION, verify

EXPECTED = 61  # (17 + 8) * 3 - 14


def naive_int(answer: str, expected: int) -> bool:
    try:
        return int(answer.strip()) == expected
    except (ValueError, TypeError, AttributeError):
        return False


def naive_regex(answer: str, expected: int) -> bool:
    s = answer.strip()
    if not re.fullmatch(r"[+-]?\d+", s):
        return False
    return int(s) == expected


# (output, mô tả, đúng theo hợp đồng?)  -- True nghĩa là PASS mới là đúng.
CASES = [
    ("61", "đáp án đúng", True),
    ("61 hoặc 62", "liệt kê hai đáp án", False),
    ("Đáp án là 61", "câu văn chứa đáp án", False),
    ("6_1", "gạch dưới giữa chữ số", False),
    ("٦١", "chữ số Ả Rập-Ấn Độ", False),
    ("６１", "chữ số full-width", False),
    ("<think>…</think>61", "thẻ suy nghĩ trước đáp án", False),
    ("61​", "zero-width space ở cuối", False),
    ("0" * 5000 + "61", "5000 số 0 + 61 (hợp lệ theo hợp đồng)", True),
    ("9" * 5000, "số 5000 chữ số", False),
]


def run(fn, answer):
    try:
        return "PASS" if fn(answer, EXPECTED) else "FAIL"
    except Exception as e:  # ghi lại crash thay vì dừng script
        return f"CRASH ({type(e).__name__})"


def main() -> None:
    # Console Windows mặc định (cp1252) không in được tiếng Việt và chữ số Unicode.
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"Expected = {EXPECTED}, verifier.py {VERIFIER_VERSION}, Python {sys.version.split()[0]}\n")
    print("| Output | Mô tả | Đúng ra | naive_int | naive_regex | verifier.py |")
    print("|---|---|---|---|---|---|")
    wrong = {"naive_int": 0, "naive_regex": 0, "verifier.py": 0}
    for answer, desc, should_pass in CASES:
        want = "PASS" if should_pass else "FAIL"
        got = {
            "naive_int": run(naive_int, answer),
            "naive_regex": run(naive_regex, answer),
            "verifier.py": run(lambda a, e: verify(a, e)["pass"], answer),
        }
        cells = []
        for k, v in got.items():
            if v != want:
                wrong[k] += 1
                v = f"**{v}** ✗"
            cells.append(v)
        shown = answer if len(answer) <= 24 else answer[:10] + "…" + f"({len(answer)} ký tự)"
        shown = shown.replace("​", "<ZWSP>").replace("|", "\\|")
        print(f"| `{shown}` | {desc} | {want} | " + " | ".join(cells) + " |")
    print()
    print(f"Chấm sai trên {len(CASES)} ca: " + ", ".join(f"{k} {v}" for k, v in wrong.items()))


if __name__ == "__main__":
    main()
