"""Test cho pipeline dataset (Hoàng Minh Quyền). Environment/verifier ở đây là bản giả trong test."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import generate_dataset as gd  # noqa: E402


def rec(seed, answer, passed, reason="Đúng đáp án", expression=None, expected=61):
    return {"seed": seed, "expression": expression or f"expr-{seed}", "answer": answer,
            "expected": expected, "pass": passed, "reason": reason}


class FakeEnv:
    """Cùng ngữ nghĩa với ArithmeticEnvironment: prompt() sau reset, step() đúng một lần mỗi reset."""

    def __init__(self):
        self.stepped = []
        self.task = None
        self.answered = False

    def reset(self, seed):
        self.task = {"seed": seed, "expression": "(17 + 8) * 3 - 14", "expected": 61}
        self.answered = False
        return dict(self.task)

    def prompt(self):
        return "Tính: " + self.task["expression"]

    def step(self, answer):
        if self.answered:
            raise RuntimeError("this task already has an answer; call reset")
        self.answered = True
        self.stepped.append(answer)
        return answer


def exact_verify(answer, expected):
    ok = answer.strip() == str(expected)
    return {"pass": ok, "reason": "Đúng đáp án" if ok else "Sai đáp án"}


def fake_model(*answers):
    calls = []
    queue = list(answers)

    def call(prompt):
        calls.append(prompt)
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, Exception):
            raise item
        return {"text": item, "model": "fake-model", "latency_s": 0.0}

    call.calls = calls
    return call


def run(tmp_path, seeds, attempts, model, env=None, verify=exact_verify):
    return gd.run_batch(seeds=seeds, attempts=attempts, runs_path=tmp_path / "runs.jsonl",
                        calls_path=tmp_path / "calls.jsonl", env=env or FakeEnv(),
                        call_model=model, verify=verify,
                        call_meta={"model": "fake-model"}, sleep_s=0, log=lambda *_: None)


# ---------- model adapter ----------
def test_chat_payload_has_model_message_and_temperature():
    assert gd.build_chat_payload("hi", model="m", temperature=0.8) == {
        "model": "m", "messages": [{"role": "user", "content": "hi"}], "temperature": 0.8, "max_tokens": 256}


def test_defaults_follow_team_choice_openrouter():
    assert gd.DEFAULT_BASE_URL == "https://openrouter.ai/api/v1"
    assert gd.DEFAULT_API_KEY_ENV == "OPENROUTER_API_KEY"
    assert gd.DEFAULT_TEMPERATURE == 0.8


def test_parse_chat_response_keeps_raw_text():
    body = {"model": "g", "choices": [{"message": {"content": " 61\n"}, "finish_reason": "stop"}]}
    assert gd.parse_chat_response(body) == {"text": " 61\n", "model": "g", "finish_reason": "stop"}


def test_parse_chat_response_without_choices_raises():
    with pytest.raises(ValueError):
        gd.parse_chat_response({"error": {"message": "quota"}})


def test_parse_chat_response_null_content_raises():
    with pytest.raises(ValueError):
        gd.parse_chat_response({"choices": [{"message": {"content": None}}]})


# ---------- JSONL ----------
def test_append_jsonl_keeps_previous_lines_and_utf8(tmp_path):
    p = tmp_path / "x.jsonl"
    gd.append_jsonl(p, {"a": 1})
    gd.append_jsonl(p, {"reason": "Sai đáp án"})
    assert gd.read_jsonl(p) == [{"a": 1}, {"reason": "Sai đáp án"}]
    assert "Sai đáp án" in p.read_text(encoding="utf-8")


def test_read_jsonl_reports_bad_line_number(tmp_path):
    p = tmp_path / "bad.jsonl"
    p.write_text('{"a": 1}\nnot json\n', encoding="utf-8")
    with pytest.raises(ValueError, match="line 2"):
        gd.read_jsonl(p)


# ---------- run loop ----------
def test_run_record_has_exactly_contract_fields(tmp_path):
    run(tmp_path, [0], 1, fake_model(" 61 "))
    rows = gd.read_jsonl(tmp_path / "runs.jsonl")
    assert rows == [{"seed": 0, "expression": "(17 + 8) * 3 - 14", "answer": " 61 ",
                     "expected": 61, "pass": True, "reason": "Đúng đáp án"}]


def test_prompt_is_built_from_task_and_does_not_contain_expected(tmp_path):
    model = fake_model("61")
    run(tmp_path, [0], 1, model)
    assert model.calls == ["Tính: (17 + 8) * 3 - 14"]


def test_raw_answer_goes_through_env_step(tmp_path):
    env = FakeEnv()
    run(tmp_path, [0], 2, fake_model("61", "62"), env=env)
    assert env.stepped == ["61", "62"]


def test_model_error_goes_to_calls_log_not_runs(tmp_path):
    run(tmp_path, [0], 2, fake_model(TimeoutError("timed out"), "61"))
    runs = gd.read_jsonl(tmp_path / "runs.jsonl")
    calls = gd.read_jsonl(tmp_path / "calls.jsonl")
    assert len(runs) == 1
    assert [c["ok"] for c in calls] == [False, True]
    assert "TimeoutError" in calls[0]["error"]
    assert calls[0]["model"] == "fake-model" and calls[0]["seed"] == 0


def test_rerun_tops_up_missing_attempts_without_overwriting(tmp_path):
    first = fake_model(TimeoutError("x"), "61", "61")
    run(tmp_path, [0, 1], 2, first)                   # seed 0: 1 lỗi + 1 OK, seed 1: 2 OK
    second = fake_model("62")
    written = run(tmp_path, [0, 1], 2, second)        # chỉ bù 1 lượt cho seed 0
    runs = gd.read_jsonl(tmp_path / "runs.jsonl")
    assert written == 1 and len(second.calls) == 1
    assert sorted(r["seed"] for r in runs) == [0, 0, 1, 1]


def test_verifier_non_bool_pass_stops_run(tmp_path):
    with pytest.raises(TypeError):
        run(tmp_path, [0], 1, fake_model("61"), verify=lambda a, e: {"pass": "yes", "reason": "?"})


def test_pipeline_with_real_environment_and_verifier(tmp_path):
    from environment import ArithmeticEnvironment
    from verifier import verify
    task = ArithmeticEnvironment().reset(3)
    run(tmp_path, [3], 2, fake_model(str(task["expected"]), "61 hoặc 62"),
        env=ArithmeticEnvironment(), verify=verify)
    rows = gd.read_jsonl(tmp_path / "runs.jsonl")
    assert [(r["pass"], r["reason"]) for r in rows] == [(True, "Đúng đáp án"), (False, "Sai định dạng")]
    assert all(r["expression"] == task["expression"] and r["expected"] == task["expected"] for r in rows)


def test_load_components_wires_team_modules():
    env, verify = gd.load_components()
    task = env.reset(0)
    assert str(task["expected"]) not in env.prompt().split("\n", 1)[0]
    assert verify(str(task["expected"]), task["expected"])["pass"] is True


# ---------- rescore ----------
def test_rescore_uses_new_verifier_and_keeps_raw_answer():
    old = [rec(0, "61 hoặc 62", True, "Đúng đáp án")]
    new = gd.rescore(old, exact_verify)
    assert new[0]["pass"] is False and new[0]["reason"] == "Sai đáp án"
    assert new[0]["answer"] == "61 hoặc 62"
    assert old[0]["pass"] is True


# ---------- filter ----------
def test_filter_keeps_pass_and_dedups_on_raw_expression_answer():
    runs = [rec(0, "61", True), rec(0, "61", True), rec(0, " 61", True),
            rec(0, "62", False, "Sai đáp án"), rec(1, "61", True)]
    accepted, rejected, info = gd.filter_runs(runs, dedup=True, max_rejected=5)
    assert accepted == [runs[0], runs[2], runs[4]]
    assert rejected == [runs[3]]
    assert info == {"pass": 4, "accepted": 3, "duplicates_removed": 1}


def test_filter_without_dedup_keeps_every_pass():
    runs = [rec(0, "61", True), rec(0, "61", True)]
    accepted, _, info = gd.filter_runs(runs, dedup=False, max_rejected=5)
    assert len(accepted) == 2 and info["duplicates_removed"] == 0


def test_rejected_examples_cover_distinct_reasons_first():
    runs = [rec(0, "62", False, "Sai đáp án"), rec(1, "63", False, "Sai đáp án"),
            rec(2, "", False, "Câu trả lời rỗng"), rec(3, "61 hoặc 62", False, "Sai định dạng")]
    _, rejected, _ = gd.filter_runs(runs, dedup=True, max_rejected=3)
    assert sorted(r["reason"] for r in rejected) == ["Câu trả lời rỗng", "Sai đáp án", "Sai định dạng"]


# ---------- stats ----------
def test_stats_counts_tasks_and_checks():
    runs = [rec(0, "61", True), rec(0, "62", False, "Sai đáp án"),
            rec(1, "61", True), rec(1, "61", True),
            rec(2, "x", False, "Sai định dạng")]
    accepted = [runs[0], runs[2]]
    calls = [{"ok": True}] * 5 + [{"ok": False, "error": "429"}]
    s = gd.compute_stats(runs, accepted, calls)
    assert (s["runs"], s["pass"], s["fail"], s["accepted"]) == (5, 3, 2, 2)
    assert (s["tasks"], s["tasks_mixed"], s["tasks_all_pass"], s["tasks_all_fail"]) == (3, 1, 1, 1)
    assert s["fail_reasons"] == {"Sai đáp án": 1, "Sai định dạng": 1}
    assert (s["calls"], s["calls_ok"], s["calls_error"]) == (6, 5, 1)
    assert all(s["checks"].values()), s["checks"]


def test_stats_flags_accepted_row_that_is_not_a_pass_run():
    runs = [rec(0, "62", False, "Sai đáp án")]
    s = gd.compute_stats(runs, runs, None)
    assert s["checks"]["accepted_le_pass"] is False
    assert s["checks"]["accepted_subset_of_pass"] is False


def test_stats_flags_row_with_wrong_schema():
    bad = rec(0, "61", True)
    bad["extra"] = 1
    s = gd.compute_stats([bad], [], None)
    assert s["checks"]["runs_schema_ok"] is False


# ---------- CLI ----------
def test_parse_seeds():
    assert gd.parse_seeds("0-2,7") == [0, 1, 2, 7]


def test_cli_filter_then_stats(tmp_path, capsys):
    runs_p, acc_p, rej_p = tmp_path / "runs.jsonl", tmp_path / "acc.jsonl", tmp_path / "rej.jsonl"
    for r in [rec(0, "61", True), rec(0, "61", True), rec(0, "62", False, "Sai đáp án")]:
        gd.append_jsonl(runs_p, r)
    assert gd.main(["filter", "--runs", str(runs_p), "--accepted", str(acc_p), "--rejected", str(rej_p)]) == 0
    capsys.readouterr()
    assert gd.main(["stats", "--runs", str(runs_p), "--accepted", str(acc_p)]) == 0
    s = json.loads(capsys.readouterr().out)
    assert (s["runs"], s["pass"], s["fail"], s["accepted"]) == (3, 2, 1, 1)


def test_cli_refuses_to_overwrite_runs_file(tmp_path):
    runs_p = tmp_path / "runs.jsonl"
    gd.append_jsonl(runs_p, rec(0, "61", True))
    with pytest.raises(SystemExit):
        gd.main(["filter", "--runs", str(runs_p), "--accepted", str(runs_p), "--rejected", str(tmp_path / "r.jsonl")])
    assert len(gd.read_jsonl(runs_p)) == 1
