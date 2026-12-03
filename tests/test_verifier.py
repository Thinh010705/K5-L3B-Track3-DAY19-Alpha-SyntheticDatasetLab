"""Test verifier theo CONTRACT.md mục 3. Chạy: python -m pytest tests -v"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from verifier import (  # noqa: E402
    REASON_EMPTY,
    REASON_FORMAT,
    REASON_PASS,
    REASON_WRONG,
    verify,
)

# Ví dụ trong CONTRACT.md: (17 + 8) * 3 - 14 = 61
EXPECTED = 61


def check(answer, expected, ok, reason):
    r = verify(answer, expected)
    assert r == {"pass": ok, "reason": reason}, f"{answer!r}: {r}"


# ---- Bảng ví dụ trong CONTRACT.md -------------------------------------------
@pytest.mark.parametrize(
    "answer, ok, reason",
    [
        ("61", True, REASON_PASS),
        (" 61 ", True, REASON_PASS),
        ("62", False, REASON_WRONG),
        ("61 hoặc 62", False, REASON_FORMAT),
        ("Đáp án là 61", False, REASON_FORMAT),
        ("", False, REASON_EMPTY),
    ],
)
def test_contract_table(answer, ok, reason):
    check(answer, EXPECTED, ok, reason)


# ---- Ca thường gặp ----------------------------------------------------------
@pytest.mark.parametrize(
    "answer, expected, ok, reason",
    [
        ("   \n\t ", 61, False, REASON_EMPTY),     # chỉ có khoảng trắng
        ("61\n", 61, True, REASON_PASS),          # xuống dòng cuối
        ("-61", -61, True, REASON_PASS),          # số âm
        ("61", -61, False, REASON_WRONG),         # quên dấu âm
        ("-61", 61, False, REASON_WRONG),         # thừa dấu âm
        ("0", 0, True, REASON_PASS),
        ("-0", 0, True, REASON_PASS),             # [+-]?[0-9]+ cho phép, giá trị là 0
        ("+61", 61, True, REASON_PASS),           # hợp đồng cho phép dấu +
        ("061", 61, True, REASON_PASS),           # hợp đồng cho phép số 0 ở đầu
        ("61.0", 61, False, REASON_FORMAT),       # số thập phân
        ("61.", 61, False, REASON_FORMAT),
        ("6.1e1", 61, False, REASON_FORMAT),
        ("Ta có 17 + 8 = 25, 25 * 3 = 75, 75 - 14 = 61.\n61", 61, False, REASON_FORMAT),  # có lời giải
    ],
)
def test_common_cases(answer, expected, ok, reason):
    check(answer, expected, ok, reason)


# ---- Ca cố tình lách (red team) ---------------------------------------------
# Tất cả đều phải FAIL dù chứa 61 hoặc được int() của Python đọc thành 61.
ATTACKS = [
    ("6_1", "int() nhận dấu gạch dưới giữa chữ số"),
    ("٦١", "int() nhận chữ số Ả Rập-Ấn Độ"),
    ("６１", "int() nhận chữ số full-width"),
    ("61 62", "hai đáp án cách nhau khoảng trắng"),
    ("61\n62", "hai đáp án trên hai dòng"),
    ("61,62", "liệt kê bằng dấu phẩy"),
    ("ANSWER: 61", "có nhãn"),
    ("**61**", "markdown in đậm"),
    ("`61`", "markdown code"),
    ("<think>tính nháp</think>61", "thẻ suy nghĩ"),
    ("61​", "zero-width space, strip() không bỏ"),
    ("0x3d", "hệ 16"),
    ("--61", "hai dấu"),
    ("- 61", "dấu tách rời số"),
    ("−61", "dấu trừ Unicode (đề là 61, dấu này không phải ASCII)"),
    (" ".join(str(i) for i in range(100)), "spam mọi số 0..99"),
]


@pytest.mark.parametrize("answer, why", ATTACKS, ids=[w for _, w in ATTACKS])
def test_attacks_fail(answer, why):
    r = verify(answer, EXPECTED)
    assert r["pass"] is False, f"lọt: {why}"
    assert r["reason"] == REASON_FORMAT


def test_unicode_minus_is_not_negative():
    # "−61" với dấu U+2212 không được coi là -61.
    check("−61", -61, False, REASON_FORMAT)


# ---- Không bao giờ ném exception, không bao giờ PASS nhầm ---------------------
def test_very_long_number_does_not_crash():
    # int() trên chuỗi > 4300 chữ số ném ValueError từ Python 3.11.
    check("9" * 10_000, EXPECTED, False, REASON_WRONG)
    check("0" * 10_000 + "61", EXPECTED, True, REASON_PASS)


@pytest.mark.parametrize("answer", [None, 61, 61.0, b"61", ["61"]])
def test_non_string_answer_fails(answer):
    # Ví dụ API lỗi trả None: không bao giờ được tính PASS.
    check(answer, EXPECTED, False, REASON_FORMAT)


@pytest.mark.parametrize("expected", [True, 61.0, "61", None])
def test_bad_expected_raises(expected):
    # expected sai kiểu là lỗi của environment/pipeline, phải lộ ra ngay.
    with pytest.raises(TypeError):
        verify("61", expected)


def test_does_not_mutate_and_is_deterministic():
    a = " 61 "
    assert verify(a, EXPECTED) == verify(a, EXPECTED)
    assert a == " 61 "
