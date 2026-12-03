# LAB 19 · Alpha (L3B) — Dataset biểu thức số học có verifier

Nhóm Alpha: Nguyễn Năng Thịnh (environment), Cao Minh Quang (verifier), Hoàng Minh Quyền (dataset, README). Mọi số bên dưới lấy từ file trong `data/` bằng lệnh ở mục 3.

## 1. Task và lý do chọn

Mỗi task là một biểu thức gồm 4–6 số nguyên (2–20) với `+`, `-`, `*`, lồng ngoặc từ trái sang (vd. `((((15 - 3) - 10) - 18) - 17)`), tạo lại được từ `seed` (`src/environment.py`). Model phải trả về **đúng một số nguyên**. Đáp án chuẩn do environment tính từ biểu thức có cấu trúc, nên code chấm đúng/sai được mà không cần người. Task đủ khó để model cỡ vừa lúc đúng lúc sai (nhất là khi có phép nhân số lớn), và kết quả kiểm được bằng phép tính độc lập (`tests/test_lab.py` so với cây `ast`).

## 2. Model và cấu hình

| Mục | Giá trị |
| --- | --- |
| Model | `qwen/qwen3-30b-a3b-instruct-2507` qua OpenRouter (không bật reasoning) |
| Cấu hình | temperature 0.8, max_tokens 256, prompt do `ArithmeticEnvironment.prompt()` tạo (tiếng Việt, không chứa đáp án) |
| Ngày chạy | 2026-12-03 (giờ UTC ghi trong `data/calls.jsonl`) |
| Chạy chính thức | seed 0–99 × 3 lượt = 300 lần gọi |
| Chi phí | tổng mọi lần gọi (smoke, pilot, hiệu chỉnh, hai lần chạy chính thức) theo OpenRouter: 0.0056 USD |

**Chọn model (mọi lượt giữ nguyên trong `data/`):**

| Lần chạy | Model | Kết quả |
| --- | --- | --- |
| Pilot 1 (`data/pilot/`) | `meta-llama/llama-3.1-8b-instruct`, 10 seed × 3 | 0/30 PASS (19 sai định dạng: viết lời giải từng bước) |
| Hiệu chỉnh (`data/pilot/calib/`) | 12 model, 10–20 seed × 1 | PASS từ 0/10 (llama-3.2-3b) tới 10/20 (qwen3-30b-a3b, qwen-2.5-72b) |
| Pilot 2 (`data/pilot2/`) | `google/gemma-3-12b-it`, 10 seed × 3 | 9/30 PASS |
| Chạy chính thức cũ (`data/archive_gemma-3-12b/`) | `google/gemma-3-12b-it`, 100 seed × 2 | 26/200 PASS, giữ 17 (14 task): quá ít, nên đổi model |
| **Chạy chính thức** (`data/`) | `qwen/qwen3-30b-a3b-instruct-2507`, 100 seed × 3 | **82/300 PASS, giữ 30** |

Chọn qwen3-30b-a3b-instruct vì luôn trả đúng định dạng, pass rate ở giữa khi hiệu chỉnh, và rẻ hơn qwen-2.5-72b cùng kết quả. Không nới verifier để chấp nhận số cuối trong lời giải.

Giới hạn tái lập: model qua API (OpenRouter có thể định tuyến tới nhà cung cấp khác nhau) không bảo đảm cùng output khi chạy lại; tái lập được là **task** (từ seed) và **số liệu** (từ `data/runs.jsonl`).

## 3. Cách chạy

```bash
python3 -m pip install -r requirements-dev.txt  # chỉ cần pytest để chạy test
python3 -m pytest -q tests/                     # 37 test: environment, verifier, pipeline
python3 -m src.redteam                          # ca thử lừa verifier
python3 src/generate_dataset.py stats --calls data/calls.jsonl   # tính lại bảng mục 6
# Sinh lại (cần key, không ghi key vào repo):
export OPENROUTER_API_KEY=...
python3 src/generate_dataset.py run --seeds 0-99 --attempts 3 --runs data/new_runs.jsonl --calls data/new_calls.jsonl
python3 src/generate_dataset.py filter --runs data/new_runs.jsonl --accepted data/new_accepted.jsonl --rejected data/new_rejected.jsonl
# (không đối số: filter/stats đọc data/runs.jsonl chính thức)
```

Đếm độc lập không cần script: `wc -l < data/runs.jsonl` (300), `grep -c '"pass": true' data/runs.jsonl` (82), `wc -l < data/accepted.jsonl` (30).

## 4. Verifier kiểm gì

`src/verifier.py`: bỏ khoảng trắng đầu/cuối; rỗng → FAIL "Câu trả lời rỗng"; toàn chuỗi không khớp `[+-]?[0-9]+` (chỉ chữ số ASCII) → FAIL "Sai định dạng"; so với `expected` bằng chuỗi đã chuẩn hoá → PASS "Đúng đáp án" / FAIL "Sai đáp án". Không tìm số giữa câu, không `eval`, không gọi `int()` trên text model.

## 5. Ca thử lừa verifier

`python3 -m src.redteam` (kết quả: [data/redteam.md](../data/redteam.md)) chạy 10 output lách qua verifier và hai cách cài "ngây thơ" trông như đúng quy tắc ở mục 4. `int(answer.strip())` cho PASS với `6_1`, `٦١`, `６１`; `re.fullmatch(r"[+-]?\d+")` cho PASS với chữ số Unicode và crash với số 5000 chữ số. **verifier.py chấm đúng cả 10 ca** nhờ chỉ nhận `[0-9]` ASCII và so sánh dạng chuỗi.

Ca lừa có thật từ model: llama-3.1-8b (pilot 1) trả lời kiểu `((13 * 14) + 6) + 8\n= 182 + 6 ...\n= 196`, trong đó 14/19 câu có **số cuối đúng**. Verifier chấm FAIL "Sai định dạng" đúng quy tắc ở mục 4; một verifier "nhặt số cuối" sẽ cho các câu này PASS.

Chấm lại toàn bộ 760 lượt trong 16 file `data/**/runs.jsonl` bằng verifier v1 (`python3 src/generate_dataset.py rescore --runs <file> --out <tmp>` rồi so với file gốc): 0 lượt lệch, nên không đổi verifier sau khi có dữ liệu.

## 6. Số liệu (chạy chính thức)

| Số liệu | Giá trị |
| --- | --- |
| Lần gọi model / thành công / lỗi API | 300 / 300 / 0 |
| Lượt có câu trả lời (`runs.jsonl`) | 300 |
| PASS / FAIL | 82 / 218 (pass rate 0.27) |
| FAIL theo lý do | Sai đáp án 218 (không lượt nào sai định dạng) |
| Giữ sau loại trùng (`accepted.jsonl`) | 30 (bỏ 52 bản trùng), thuộc 30 task |
| Task: cả 3 lượt PASS / cả 3 FAIL / có cả hai | 23 / 70 / 7 |

`stats` tự kiểm và đều đạt: `runs = PASS + FAIL`, `accepted ≤ PASS`, mọi dòng accepted là một lượt PASS, mọi dòng runs đúng 6 trường.

## 7. Quy tắc lọc

Giữ lượt `pass = true`. Loại trùng theo cặp **`expression` + `answer` nguyên văn**, giữ lần đầu. Với model này mọi câu trả lời đúng của cùng task đều giống hệt nhau, nên 30 mẫu giữ ứng với 30 task khác nhau. `rejected_examples.jsonl` lấy 10 lượt FAIL, ưu tiên lý do khác nhau (ở lần chạy này chỉ có "Sai đáp án").

## 8. Giới hạn

- Dataset nhỏ: 30 mẫu từ 30/100 task, và thiên về task dễ: lượt không có phép nhân PASS 42/57, có ≥1 phép nhân chỉ PASS 40/243.
- Ít tín hiệu PASS/FAIL trong cùng task: chỉ 7/100 task có cả PASS lẫn FAIL. Không phải vì model lặp lại câu trả lời (chỉ 49/100 seed cho cùng câu trả lời ở cả 3 lượt; 31 seed có 2 câu khác nhau, 20 seed có 3), mà vì câu trả lời khác nhau thường đều sai: 44/51 seed có câu trả lời thay đổi vẫn FAIL cả 3 lượt.
- Pass rate khi hiệu chỉnh (10/20 seed) cao hơn lần chạy chính thức (0.27 trên 100 seed): 20 seed quá ít để ước lượng độ khó.
- Chỉ chấm câu trả lời cuối; dataset không chứa lời giải từng bước. Một model, một prompt tiếng Việt; pass rate không đại diện cho model khác.

## 9. Công cụ AI

Thịnh dùng Codex hỗ trợ soạn `src/environment.py` và các test environment trong `tests/test_lab.py`. Quang dùng Claude Code hỗ trợ viết verifier `src/verifier.py`, `tests/test_verifier.py`, `src/redteam.py` và kiểm lại số liệu. Quyền dùng Claude Code hỗ trợ viết pipeline `src/generate_dataset.py`, `tests/test_generate_dataset.py` và README này; nhóm đã chạy và kiểm số liệu như các lệnh ở mục 3.
