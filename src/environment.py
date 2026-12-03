"""Deterministic one-answer arithmetic environment."""

import random


class ArithmeticEnvironment:
    def __init__(self):
        self.task = None
        self.answer = None

    def reset(self, seed: int) -> dict:
        if type(seed) is not int:
            raise TypeError("seed must be an integer")
        rng = random.Random(seed)
        count = rng.randint(4, 6)
        values = [rng.randint(2, 20) for _ in range(count)]
        expression = str(values[0])
        expected = values[0]
        for value in values[1:]:
            operator = rng.choice(("+", "-", "*"))
            expression = f"({expression} {operator} {value})"
            if operator == "+":
                expected += value
            elif operator == "-":
                expected -= value
            else:
                expected *= value
        self.task = {"seed": seed, "expression": expression, "expected": expected}
        self.answer = None
        return self.task.copy()

    def prompt(self) -> str:
        if self.task is None:
            raise RuntimeError("call reset before prompt")
        return (
            "Tính giá trị biểu thức sau. Chỉ trả về đúng một số nguyên, "
            "không giải thích:\n" + self.task["expression"]
        )

    def step(self, answer: str) -> str:
        if self.task is None:
            raise RuntimeError("call reset before step")
        if self.answer is not None:
            raise RuntimeError("this task already has an answer; call reset")
        if not isinstance(answer, str):
            raise TypeError("answer must be text")
        self.answer = answer
        return self.answer
