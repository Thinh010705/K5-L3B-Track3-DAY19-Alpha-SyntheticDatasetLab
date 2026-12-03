"""Collect raw OpenRouter answers and verify them without changing model text."""

import argparse
import json
import os
import time
from pathlib import Path
from urllib.request import Request, urlopen

from src.environment import ArithmeticEnvironment
from src.verifier import verify


ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"


def request_completion(prompt: str, model: str, api_key: str, temperature: float = 0.8) -> str:
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": 256,
    }
    request = Request(
        ENDPOINT,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlopen(request, timeout=45) as response:
        payload = json.load(response)
    content = payload["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise ValueError("OpenRouter did not return text content")
    return content


def make_record(task: dict, answer: str) -> dict:
    verdict = verify(answer, task["expected"])
    return {
        "seed": task["seed"],
        "expression": task["expression"],
        "answer": answer,
        "expected": task["expected"],
        "pass": verdict["pass"],
        "reason": verdict["reason"],
    }


def write_record(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect arithmetic answers from OpenRouter")
    parser.add_argument("--model", required=True, help="Fixed OpenRouter chat model ID")
    parser.add_argument("--tasks", type=int, default=10)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--interval", type=float, default=3.1, help="Minimum pause in seconds between calls")
    parser.add_argument("--output", type=Path, default=Path("data/runs.jsonl"))
    args = parser.parse_args()
    if args.tasks < 1 or args.repeats < 1 or not 0 <= args.temperature <= 2 or args.interval < 0:
        parser.error("tasks/repeats must be positive, temperature 0..2, interval >= 0")
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        parser.error("set OPENROUTER_API_KEY in the environment; do not put it in the repo")
    if args.output.exists():
        parser.error(f"output already exists: {args.output}; choose a new --output")
    errors_output = args.output.with_name(f"{args.output.stem}_errors.jsonl")
    if errors_output.exists():
        parser.error(f"error log already exists: {errors_output}; choose a new --output")

    attempted = 0
    completed = 0
    stopped = False
    for seed in range(args.seed_start, args.seed_start + args.tasks):
        for repeat in range(args.repeats):
            if attempted:
                time.sleep(args.interval)
            env = ArithmeticEnvironment()
            task = env.reset(seed)
            attempted += 1
            try:
                answer = request_completion(env.prompt(), args.model, api_key, args.temperature)
            except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
                status = getattr(error, "code", None)
                write_record(errors_output, {
                    "seed": seed,
                    "repeat": repeat + 1,
                    "error_type": type(error).__name__,
                    "http_status": status,
                })
                print(f"seed={seed} repeat={repeat + 1} API_ERROR {type(error).__name__} {status}")
                if status in (401, 403, 429):
                    stopped = True
                    break
                continue
            env.step(answer)
            record = make_record(task, answer)
            write_record(args.output, record)
            completed += 1
            print(f"seed={seed} repeat={repeat + 1} {'PASS' if record['pass'] else 'FAIL'}")
        if stopped:
            break
    print(f"attempted={attempted} completed={completed} api_errors={attempted - completed}")


if __name__ == "__main__":
    main()
