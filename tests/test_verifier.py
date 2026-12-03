"""Test verifier theo CONTRACT.md mục 3.

Chạy từ thư mục gốc repo: python -m unittest discover -s tests -v
"""

import unittest

from src.verifier import (
    REASON_EMPTY,
    REASON_FORMAT,
    REASON_PASS,
    REASON_WRONG,
    verify,
)

# Ví dụ trong CONTRACT.md: (17 + 8) * 3 - 14 = 61
EXPECTED = 61


class VerifierTestCase(unittest.TestCase):
    def check(self, answer, expected, ok, reason):
        self.assertEqual(verify(answer, expected), {"pass": ok, "reason": reason}, repr(answer))


class ContractTableTests(VerifierTestCase):
    """Bảng ví dụ trong CONTRACT.md."""

    def test_contract_table(self):
        cases = [
            ("61", True, REASON_PASS),
            (" 61 ", True, REASON_PASS),
            ("62", False, REASON_WRONG),
            ("61 hoặc 62", False, REASON_FORMAT),
            ("Đáp án là 61", False, REASON_FORMAT),
            ("", False, REASON_EMPTY),
        ]
        for answer, ok, reason in cases:
            with self.subTest(answer=answer):
                self.check(answer, EXPECTED, ok, reason)


class CommonCaseTests(VerifierTestCase):
    def test_common_cases(self):
        cases = [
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
        ]
        for answer, expected, ok, reason in cases:
            with self.subTest(answer=answer, expected=expected):
                self.check(answer, expected, ok, reason)


# Ca cố tình lách (red team): tất cả phải FAIL "Sai định dạng"
# dù chứa 61 hoặc được int() của Python đọc thành 61.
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
    ("−61", "dấu trừ Unicode (không phải ASCII)"),
    (" ".join(str(i) for i in range(100)), "spam mọi số 0..99"),
]


class AttackTests(VerifierTestCase):
    def test_attacks_fail(self):
        for answer, why in ATTACKS:
            with self.subTest(why=why):
                r = verify(answer, EXPECTED)
                self.assertIs(r["pass"], False, f"lọt: {why}")
                self.assertEqual(r["reason"], REASON_FORMAT)

    def test_unicode_minus_is_not_negative(self):
        # "−61" với dấu U+2212 không được coi là -61.
        self.check("−61", -61, False, REASON_FORMAT)


class RobustnessTests(VerifierTestCase):
    """Không bao giờ ném exception với answer bất kỳ, không bao giờ PASS nhầm."""

    def test_very_long_number_does_not_crash(self):
        # int() trên chuỗi > 4300 chữ số ném ValueError từ Python 3.11.
        self.check("9" * 10_000, EXPECTED, False, REASON_WRONG)
        self.check("0" * 10_000 + "61", EXPECTED, True, REASON_PASS)

    def test_non_string_answer_fails(self):
        # Ví dụ API lỗi trả None: không bao giờ được tính PASS.
        for answer in (None, 61, 61.0, b"61", ["61"]):
            with self.subTest(answer=answer):
                self.check(answer, EXPECTED, False, REASON_FORMAT)

    def test_bad_expected_raises(self):
        # expected sai kiểu là lỗi của environment/pipeline, phải lộ ra ngay.
        for expected in (True, 61.0, "61", None):
            with self.subTest(expected=expected):
                with self.assertRaises(TypeError):
                    verify("61", expected)

    def test_does_not_mutate_and_is_deterministic(self):
        a = " 61 "
        self.assertEqual(verify(a, EXPECTED), verify(a, EXPECTED))
        self.assertEqual(a, " 61 ")


if __name__ == "__main__":
    unittest.main()
