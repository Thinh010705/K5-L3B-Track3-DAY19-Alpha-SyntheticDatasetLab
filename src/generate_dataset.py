#!/usr/bin/env python3
"""Pipeline sinh dataset LAB 19: model -> raw run -> verifier -> lọc -> thống kê.

Phụ trách: Hoàng Minh Quyền. Giao diện và schema theo CONTRACT.md.
- data/runs.jsonl: đúng 6 trường (seed, expression, answer, expected, pass, reason),
  một dòng cho mỗi lượt model CÓ câu trả lời. Chỉ ghi thêm (append), không ghi đè.
- data/calls.jsonl: nhật ký mọi lần gọi model (thành công/lỗi API/timeout), kèm model,
  cấu hình và thời điểm, để báo số gọi thử / thành công / lỗi.

Lệnh (chạy từ thư mục gốc repo):
  python3 src/generate_dataset.py smoke                       # gọi thử model 1 lần
  python3 src/generate_dataset.py run --seeds 0-9 --attempts 3
  python3 src/generate_dataset.py rescore --runs data/runs.jsonl --out data/runs_rescored.jsonl
  python3 src/generate_dataset.py filter
  python3 src/generate_dataset.py stats
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

RUN_FIELDS = {"seed": int, "expression": str, "answer": str, "expected": int, "pass": bool, "reason": str}

# Gemini Developer API qua endpoint tương thích OpenAI (CONTRACT.md mục 5).
# Đổi sang model khác (vd. Ollama: --base-url http://localhost:11434/v1 --api-key-env "") bằng cờ/biến môi trường.
DEFAULT_BASE_URL = os.environ.get("MODEL_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
DEFAULT_MODEL = os.environ.get("MODEL_NAME", "gemini-3.5-flash-lite")
DEFAULT_API_KEY_ENV = "GEMINI_API_KEY"
DEFAULT_TEMPERATURE = 0.7

DATA = Path("data")


# ---------------------------------------------------------------- model adapter
def build_chat_payload(prompt: str, *, model: str, temperature: float) -> dict:
    return {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": temperature}


def parse_chat_response(body: dict) -> dict:
    try:
        choice = body["choices"][0]
        text = choice["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"unexpected model response: {json.dumps(body, ensure_ascii=False)[:300]}") from exc
    if not isinstance(text, str):
        raise ValueError(f"model returned no text content: {json.dumps(body, ensure_ascii=False)[:300]}")
    return {"text": text, "model": body.get("model"), "finish_reason": choice.get("finish_reason")}


def make_model_caller(*, base_url: str, model: str, temperature: float, api_key_env: str,
                      timeout: float = 60.0) -> Callable[[str], dict]:
    """Trả về hàm call(prompt) -> {text, model, finish_reason, latency_s}. Key chỉ đọc từ biến môi trường."""
    url = base_url.rstrip("/") + "/chat/completions"
    api_key = os.environ.get(api_key_env) if api_key_env else None
    if api_key_env and not api_key:
        raise SystemExit(f"Thiếu biến môi trường {api_key_env} (API key). Ví dụ: export {api_key_env}=...")

    def call(prompt: str) -> dict:
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        data = json.dumps(build_chat_payload(prompt, model=model, temperature=temperature)).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        t0 = time.monotonic()
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.load(resp)
        out = parse_chat_response(body)
        out["latency_s"] = round(time.monotonic() - t0, 3)
        return out

    return call


# ---------------------------------------------------------------- JSONL
def append_jsonl(path: Path | str, record: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()


def write_jsonl(path: Path | str, records: list[dict]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_jsonl(path: Path | str) -> list[dict]:
    rows = []
    with Path(path).open(encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}: invalid JSON on line {i}: {exc}") from exc
    return rows


# ---------------------------------------------------------------- run loop
def _field(task: Any, name: str) -> Any:
    return task[name] if isinstance(task, dict) else getattr(task, name)


def _verdict(verify: Callable, answer: str, expected: int) -> tuple[bool, str]:
    v = verify(answer, expected)
    passed, reason = _field(v, "pass"), _field(v, "reason")
    if not isinstance(passed, bool):
        raise TypeError(f"verifier must return pass: bool, got {passed!r}")
    return passed, str(reason)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_batch(*, seeds: list[int], attempts: int, runs_path: Path, calls_path: Path, env: Any,
              build_prompt: Callable, call_model: Callable, verify: Callable, call_meta: dict,
              sleep_s: float = 0.0, log: Callable = print) -> int:
    """Chạy tới khi mỗi seed có đủ attempts câu trả lời trong runs_path (chạy lại = bù lượt thiếu)."""
    runs_path, calls_path = Path(runs_path), Path(calls_path)
    have = Counter(r["seed"] for r in read_jsonl(runs_path)) if runs_path.exists() else Counter()
    written = 0
    for seed in seeds:
        missing = attempts - have[seed]
        if missing <= 0:
            continue
        task = env.reset(seed)
        expression, expected = _field(task, "expression"), _field(task, "expected")
        prompt = build_prompt(task)
        for _ in range(missing):
            call_log = {"seed": seed, **call_meta, "created_at": _now()}
            try:
                out = call_model(prompt)
            except Exception as exc:  # lỗi API/timeout: ghi riêng, không phải câu trả lời model
                append_jsonl(calls_path, {**call_log, "ok": False, "error": f"{type(exc).__name__}: {exc}"})
                log(f"seed={seed} MODEL ERROR {type(exc).__name__}: {exc}")
            else:
                answer = out["text"]
                env.step(answer)
                passed, reason = _verdict(verify, answer, expected)
                append_jsonl(runs_path, {"seed": seed, "expression": expression, "answer": answer,
                                         "expected": expected, "pass": passed, "reason": reason})
                append_jsonl(calls_path, {**call_log, "ok": True, "response_model": out.get("model"),
                                          "finish_reason": out.get("finish_reason"),
                                          "latency_s": out.get("latency_s")})
                written += 1
                log(f"seed={seed} pass={passed} reason={reason} answer={answer!r}")
            if sleep_s:
                time.sleep(sleep_s)
    return written


# ---------------------------------------------------------------- rescore / filter / stats
def rescore(runs: list[dict], verify: Callable) -> list[dict]:
    out = []
    for r in runs:
        new = dict(r)
        new["pass"], new["reason"] = _verdict(verify, r["answer"], r["expected"])
        out.append(new)
    return out


def filter_runs(runs: list[dict], dedup: bool = True, max_rejected: int = 10):
    """PASS -> accepted (loại trùng theo expression + answer nguyên văn); FAIL -> vài ví dụ, ưu tiên lý do khác nhau."""
    passed = [r for r in runs if r.get("pass") is True]
    accepted, seen = [], set()
    for r in passed:
        key = (r["expression"], r["answer"])
        if dedup and key in seen:
            continue
        seen.add(key)
        accepted.append(r)

    groups: dict[str, list[dict]] = defaultdict(list)
    for r in runs:
        if r.get("pass") is not True:
            groups[r.get("reason", "")].append(r)
    queues = [list(g) for g in groups.values()]
    rejected: list[dict] = []
    while len(rejected) < max_rejected and any(queues):
        for q in queues:
            if q and len(rejected) < max_rejected:
                rejected.append(q.pop(0))

    info = {"pass": len(passed), "accepted": len(accepted), "duplicates_removed": len(passed) - len(accepted)}
    return accepted, rejected, info


def _schema_ok(r: dict) -> bool:
    return set(r) == set(RUN_FIELDS) and all(
        isinstance(r[k], t) and not (t is int and isinstance(r[k], bool)) for k, t in RUN_FIELDS.items())


def compute_stats(runs: list[dict], accepted: list[dict], calls: list[dict] | None) -> dict:
    n_pass = sum(r.get("pass") is True for r in runs)
    n_fail = sum(r.get("pass") is False for r in runs)
    by_seed: dict[Any, list[bool]] = defaultdict(list)
    for r in runs:
        by_seed[r.get("seed")].append(r.get("pass") is True)
    pass_pool = Counter(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in runs if r.get("pass") is True)
    acc_pool = Counter(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in accepted)
    s = {
        "runs": len(runs), "pass": n_pass, "fail": n_fail,
        "pass_rate": round(n_pass / len(runs), 4) if runs else None,
        "accepted": len(accepted), "pass_not_accepted": n_pass - len(accepted),
        "tasks": len(by_seed),
        "tasks_mixed": sum(any(v) and not all(v) for v in by_seed.values()),
        "tasks_all_pass": sum(all(v) for v in by_seed.values()),
        "tasks_all_fail": sum(not any(v) for v in by_seed.values()),
        "fail_reasons": dict(Counter(r.get("reason") for r in runs if r.get("pass") is not True)),
        "checks": {
            "runs_eq_pass_plus_fail": len(runs) == n_pass + n_fail,
            "accepted_le_pass": len(accepted) <= n_pass,
            "accepted_subset_of_pass": not (acc_pool - pass_pool),
            "runs_schema_ok": all(_schema_ok(r) for r in runs),
        },
    }
    if calls is not None:
        ok = sum(c.get("ok") is True for c in calls)
        s.update(calls=len(calls), calls_ok=ok, calls_error=len(calls) - ok)
    return s


# ---------------------------------------------------------------- integration
def load_components():
    """Nối environment (Thịnh) và verifier (Quang) theo CONTRACT.md mục 2.
    TODO(Mốc 2): chỉnh lại cho khớp tên thật trong src/environment.py và src/verifier.py."""
    try:
        import environment  # noqa: F401  (src/environment.py — Thịnh)
        import verifier  # noqa: F401     (src/verifier.py — Quang)
    except ImportError as exc:
        raise SystemExit(f"Chưa tích hợp được environment/verifier ({exc}). Lệnh run/rescore cần cả hai.")
    env = environment.Environment() if hasattr(environment, "Environment") else environment
    return env, environment.build_prompt, verifier.verify


# ---------------------------------------------------------------- CLI
def parse_seeds(spec: str) -> list[int]:
    seeds: list[int] = []
    for part in spec.split(","):
        if "-" in part.strip()[1:]:
            a, b = part.strip().split("-", 1)
            seeds.extend(range(int(a), int(b) + 1))
        else:
            seeds.append(int(part))
    return seeds


def _distinct(*paths: str) -> None:
    resolved = [Path(p).resolve() for p in paths]
    if len(set(resolved)) != len(resolved):
        raise SystemExit("Đường dẫn đầu ra trùng file đầu vào — từ chối ghi đè raw runs.")


def _add_model_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--base-url", default=DEFAULT_BASE_URL)
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    p.add_argument("--api-key-env", default=DEFAULT_API_KEY_ENV, help='tên biến môi trường chứa key ("" nếu không cần)')
    p.add_argument("--timeout", type=float, default=60.0)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("smoke", help="gọi thử model một lần (kiểm kết nối, không chấm)")
    _add_model_args(p)
    p.add_argument("--prompt", default="Compute (17 + 8) * 3 - 14. Reply with exactly one integer and nothing else.")
    p.add_argument("--out", default=str(DATA / "smoke_test.jsonl"))

    p = sub.add_parser("run", help="chạy model trên các seed, ghi runs + calls")
    _add_model_args(p)
    p.add_argument("--seeds", required=True, help="vd. 0-9 hoặc 0-4,10")
    p.add_argument("--attempts", type=int, default=3)
    p.add_argument("--runs", default=str(DATA / "runs.jsonl"))
    p.add_argument("--calls", default=str(DATA / "calls.jsonl"))
    p.add_argument("--sleep", type=float, default=0.0, help="giây nghỉ giữa các lần gọi (hạn mức free tier)")

    p = sub.add_parser("rescore", help="chấm lại toàn bộ runs bằng verifier hiện tại, ghi ra file mới")
    p.add_argument("--runs", default=str(DATA / "runs.jsonl"))
    p.add_argument("--out", required=True)

    p = sub.add_parser("filter", help="tạo accepted.jsonl và rejected_examples.jsonl")
    p.add_argument("--runs", default=str(DATA / "runs.jsonl"))
    p.add_argument("--accepted", default=str(DATA / "accepted.jsonl"))
    p.add_argument("--rejected", default=str(DATA / "rejected_examples.jsonl"))
    p.add_argument("--max-rejected", type=int, default=10)
    p.add_argument("--no-dedup", action="store_true")

    p = sub.add_parser("stats", help="đếm lại số liệu từ file và kiểm các đẳng thức")
    p.add_argument("--runs", default=str(DATA / "runs.jsonl"))
    p.add_argument("--accepted", default=str(DATA / "accepted.jsonl"))
    p.add_argument("--calls", default=None)

    a = ap.parse_args(argv)

    if a.cmd == "smoke":
        call = make_model_caller(base_url=a.base_url, model=a.model, temperature=a.temperature,
                                 api_key_env=a.api_key_env, timeout=a.timeout)
        meta = {"purpose": "smoke", "base_url": a.base_url, "model": a.model, "temperature": a.temperature,
                "prompt": a.prompt, "created_at": _now()}
        try:
            out = call(a.prompt)
        except Exception as exc:
            append_jsonl(a.out, {**meta, "ok": False, "error": f"{type(exc).__name__}: {exc}"})
            print(f"FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 1
        append_jsonl(a.out, {**meta, "ok": True, "answer": out["text"], "response_model": out["model"],
                             "finish_reason": out["finish_reason"], "latency_s": out["latency_s"]})
        print(json.dumps(out, ensure_ascii=False))
        return 0

    if a.cmd == "run":
        env, build_prompt, verify = load_components()
        call = make_model_caller(base_url=a.base_url, model=a.model, temperature=a.temperature,
                                 api_key_env=a.api_key_env, timeout=a.timeout)
        meta = {"model": a.model, "base_url": a.base_url, "temperature": a.temperature}
        n = run_batch(seeds=parse_seeds(a.seeds), attempts=a.attempts, runs_path=Path(a.runs),
                      calls_path=Path(a.calls), env=env, build_prompt=build_prompt, call_model=call,
                      verify=verify, call_meta=meta, sleep_s=a.sleep)
        print(f"wrote {n} new runs to {a.runs}")
        return 0

    if a.cmd == "rescore":
        _distinct(a.runs, a.out)
        _, _, verify = load_components()
        write_jsonl(a.out, rescore(read_jsonl(a.runs), verify))
        print(f"rescored -> {a.out}")
        return 0

    if a.cmd == "filter":
        _distinct(a.runs, a.accepted, a.rejected)
        accepted, rejected, info = filter_runs(read_jsonl(a.runs), dedup=not a.no_dedup, max_rejected=a.max_rejected)
        write_jsonl(a.accepted, accepted)
        write_jsonl(a.rejected, rejected)
        print(json.dumps({**info, "rejected_examples": len(rejected), "dedup": not a.no_dedup}, ensure_ascii=False))
        return 0

    if a.cmd == "stats":
        calls = read_jsonl(a.calls) if a.calls else None
        s = compute_stats(read_jsonl(a.runs), read_jsonl(a.accepted), calls)
        print(json.dumps(s, ensure_ascii=False, indent=2))
        return 0 if all(s["checks"].values()) else 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
