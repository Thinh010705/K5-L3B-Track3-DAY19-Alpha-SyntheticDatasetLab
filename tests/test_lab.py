import ast
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.environment import ArithmeticEnvironment
from src.generate_dataset import main, make_record, request_completion, write_record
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


class PipelineTests(unittest.TestCase):
    def test_api_request_sends_prompt_only_and_preserves_raw_output(self):
        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return None

            def read(self):
                return json.dumps({"choices": [{"message": {"content": " 61 "}}]}).encode()

        with patch("src.generate_dataset.urlopen", return_value=FakeResponse()) as send:
            answer = request_completion("Tính: (17 + 8) * 3 - 14", "test/model", "secret")
        sent = json.loads(send.call_args.args[0].data)
        self.assertEqual(answer, " 61 ")
        self.assertNotIn("expected", json.dumps(sent))
        self.assertEqual(sent["model"], "test/model")

    def test_record_is_written_as_one_json_line(self):
        task = {"seed": 0, "expression": "(17 + 8) * 3 - 14", "expected": 61}
        record = make_record(task, "61 hoặc 62")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "runs.jsonl"
            write_record(path, record)
            self.assertEqual(json.loads(path.read_text()), record)
        self.assertEqual(record["pass"], False)
        self.assertEqual(record["reason"], "Sai định dạng")

    def test_api_timeout_is_saved_separately_and_next_attempt_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "runs.jsonl"
            args = [
                "generate_dataset", "--model", "test/model", "--tasks", "1",
                "--repeats", "2", "--interval", "0", "--output", str(output),
            ]
            with patch("sys.argv", args), patch.dict("os.environ", {"OPENROUTER_API_KEY": "fake"}), patch(
                "src.generate_dataset.request_completion", side_effect=[TimeoutError(), " 61 "]
            ):
                main()

            errors = output.with_name("runs_errors.jsonl")
            self.assertEqual(len(output.read_text(encoding="utf-8").splitlines()), 1)
            rows = [json.loads(line) for line in errors.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(rows, [{"seed": 0, "repeat": 1, "error_type": "TimeoutError", "http_status": None}])


if __name__ == "__main__":
    unittest.main()
