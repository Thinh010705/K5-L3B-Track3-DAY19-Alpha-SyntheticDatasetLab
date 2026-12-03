import ast
import re
import unittest

from src.environment import ArithmeticEnvironment
from src.verifier import verify


def independent_answer(expression):
    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value
        if isinstance(node, ast.BinOp):
            left, right = walk(node.left), walk(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
        raise AssertionError(f"Unexpected expression: {expression}")

    return walk(ast.parse(expression, mode="eval").body)


class EnvironmentTests(unittest.TestCase):
    def test_seeds_reproduce_solvable_tasks_without_answer_in_prompt(self):
        for seed in range(20):
            first = ArithmeticEnvironment()
            task = first.reset(seed)
            second = ArithmeticEnvironment().reset(seed)
            self.assertEqual(task, second)
            self.assertEqual(task["expected"], independent_answer(task["expression"]))
            self.assertTrue(4 <= len(re.findall(r"\d+", task["expression"])) <= 6)
            self.assertNotIn("expected", first.prompt())
            self.assertNotIn("đáp án chuẩn", first.prompt().lower())

    def test_step_keeps_model_output_unchanged(self):
        env = ArithmeticEnvironment()
        env.reset(0)
        self.assertEqual(env.step(" 61 "), " 61 ")


class VerifierTests(unittest.TestCase):
    def test_correct_wrong_and_format(self):
        self.assertEqual(verify(" 61 ", 61), {"pass": True, "reason": "Đúng đáp án"})
        self.assertEqual(verify("62", 61), {"pass": False, "reason": "Sai đáp án"})
        self.assertEqual(verify("", 61), {"pass": False, "reason": "Câu trả lời rỗng"})
        for attempted_shortcut in ("61 hoặc 62", "Đáp án là 61", "61\n62", "61.0"):
            self.assertEqual(
                verify(attempted_shortcut, 61),
                {"pass": False, "reason": "Sai định dạng"},
            )

    def test_signed_integer_is_allowed(self):
        self.assertEqual(verify("-61", -61)["pass"], True)


if __name__ == "__main__":
    unittest.main()
