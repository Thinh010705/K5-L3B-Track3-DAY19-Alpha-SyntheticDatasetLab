"""Strict final-answer verifier; never evaluates model text as code."""

import re


INTEGER = re.compile(r"[+-]?[0-9]+", re.ASCII)


def verify(answer: str, expected: int) -> dict:
    if not isinstance(answer, str):
        return {"pass": False, "reason": "Sai định dạng"}
    clean = answer.strip()
    if not clean:
        return {"pass": False, "reason": "Câu trả lời rỗng"}
    if len(clean) > 64 or INTEGER.fullmatch(clean) is None:
        return {"pass": False, "reason": "Sai định dạng"}
    if int(clean) != expected:
        return {"pass": False, "reason": "Sai đáp án"}
    return {"pass": True, "reason": "Đúng đáp án"}
