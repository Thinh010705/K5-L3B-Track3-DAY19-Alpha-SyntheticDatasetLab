# LAB 19 · Alpha (L3B) — Dataset biểu thức số học có verifier

Nhóm Alpha: Nguyễn Năng Thịnh (environment), Cao Minh Quang (verifier), Hoàng Minh Quyền (dataset, README). Mọi số bên dưới lấy từ file trong `data/` bằng lệnh ở mục 3.

## 1. Task và lý do chọn

Mỗi task là một biểu thức gồm 4–6 số nguyên (2–20) với `+`, `-`, `*`, lồng ngoặc từ trái sang (vd. `((((15 - 3) - 10) - 18) - 17)`), tạo lại được từ `seed` (`src/environment.py`). Model phải trả về **đúng một số nguyên**. Đáp án chuẩn do environment tính từ biểu thức có cấu trúc, nên code chấm đúng/sai được mà không cần người. Task đủ khó để model nhỏ lúc đúng lúc sai (nhất là khi có phép nhân số lớn), và kết quả kiểm được bằng phép tính độc lập (`tests/test_lab.py` so với cây `ast`).

## 2. Model và cấu hình

| Mục | Giá trị |
| --- | --- |
| Model | `google/gemma-3-12b-it` qua OpenRouter |
| Cấu hình | temperature 0.8, max_tokens 256, prompt do `ArithmeticEnvironment.prompt()` tạo (tiếng Việt, không chứa đáp án) |
| Ngày chạy | 2026-12-03 (giờ UTC ghi trong `data/calls.jsonl`) |
| Chạy chính thức | seed 0–99 × 2 lượt = 200 lần gọi |
| Chi phí | tổng mọi lần gọi (smoke, pilot, chính thức) theo OpenRouter: 0.0013 USD |

**Pilot (giữ nguyên trong `data/pilot/`, `data/pilot2/`):** `meta-llama/llama-3.1-8b-instruct`, 10 seed × 3 lượt: **0/30 PASS** (19 sai định dạng vì model viết lời giải từng bước, 11 sai đáp án). Thử 10 seed × 1 lượt với 4 model khác (`data/pilot/calib/`) rồi chọn gemma-3-12b vì luôn trả đúng định dạng và đúng một phần (pilot 2: 9/30 PASS). Không nới verifier để chấp nhận số cuối trong lời giải.

Giới hạn tái lập: model qua API (OpenRouter có thể định tuyến tới nhà cung cấp khác nhau) không bảo đảm cùng output khi chạy lại; tái lập được là **task** (từ seed) và **số liệu** (từ `data/runs.jsonl`).

## 3. Cách chạy

```bash
python3 -m pytest -q tests/                     # 76 test: environment, verifier, pipeline
python3 src/redteam.py                          # ca thử lừa verifier
python3 src/generate_dataset.py stats --calls data/calls.jsonl   # tính lại bảng mục 6
# Sinh lại (cần key, không ghi key vào repo):
export OPENROUTER_API_KEY=...
python3 src/generate_dataset.py run --seeds 0-99 --attempts 2 --model google/gemma-3-12b-it --runs data/new_runs.jsonl --calls data/new_calls.jsonl
python3 src/generate_dataset.py filter          # -> data/accepted.jsonl, data/rejected_examples.jsonl
```

Đếm độc lập không cần script: `wc -l < data/runs.jsonl` (200), `grep -c '"pass": true' data/runs.jsonl` (26), `wc -l < data/accepted.jsonl` (17).

## 4. Verifier kiểm gì

`src/verifier.py`: bỏ khoảng trắng đầu/cuối; rỗng → FAIL "Câu trả lời rỗng"; toàn chuỗi không khớp `[+-]?[0-9]+` (chỉ chữ số ASCII) → FAIL "Sai định dạng"; so với `expected` bằng chuỗi đã chuẩn hoá → PASS "Đúng đáp án" / FAIL "Sai đáp án". Không tìm số giữa câu, không `eval`, không gọi `int()` trên text model.

## 5. Ca thử lừa verifier

`python3 src/redteam.py` (kết quả: [data/redteam.md](../data/redteam.md)) chạy 10 output lách qua verifier và hai cách cài "ngây thơ" trông như đúng hợp đồng. `int(answer.strip())` cho PASS với `6_1`, `٦١`, `６１`; `re.fullmatch(r"[+-]?\d+")` cho PASS với chữ số Unicode và crash với số 5000 chữ số. **verifier.py chấm đúng cả 10 ca** nhờ chỉ nhận `[0-9]` ASCII và so sánh dạng chuỗi.

Ca lừa có thật từ model: llama-3.1-8b (pilot 1) trả lời kiểu `((13 * 14) + 6) + 8\n= 182 + 6 ...\n= 196`, trong đó 14/19 câu có **số cuối đúng**. Verifier chấm FAIL "Sai định dạng" đúng theo hợp đồng; một verifier "nhặt số cuối" sẽ cho các câu này PASS.

## 6. Số liệu (chạy chính thức)

| Số liệu | Giá trị |
| --- | --- |
| Lần gọi model / thành công / lỗi API | 200 / 200 / 0 |
| Lượt có câu trả lời (`runs.jsonl`) | 200 |
| PASS / FAIL | 26 / 174 (pass rate 0.13) |
| FAIL theo lý do | Sai đáp án 173, Sai định dạng 1 |
| Giữ sau loại trùng (`accepted.jsonl`) | 17 (bỏ 9 bản trùng), thuộc 14 task |
| Task: cả 2 lượt PASS / cả 2 FAIL / có cả hai | 12 / 86 / 2 |

`stats` tự kiểm và đều đạt: `runs = PASS + FAIL`, `accepted ≤ PASS`, mọi dòng accepted là một lượt PASS, mọi dòng runs đúng 6 trường.

## 7. Quy tắc lọc

Giữ lượt `pass = true`. Loại trùng theo cặp **`expression` + `answer` nguyên văn** (theo CONTRACT.md), giữ lần đầu. Vì khoá dùng answer nguyên văn, `47` và `47\n` tính là hai mẫu, nên 17 mẫu giữ chỉ thuộc 14 task khác nhau. `rejected_examples.jsonl` lấy 10 lượt FAIL, ưu tiên lý do khác nhau.

## 8. Giới hạn

- Dataset nhỏ: 17 mẫu từ 14 task; model đúng chủ yếu ở biểu thức chỉ có `+`/`-` hoặc số nhỏ, nên dataset thiên về task dễ.
- Model gần như trả cùng đáp án cho cùng seed dù temperature 0.8: chỉ 2/100 task có cả PASS lẫn FAIL, nên thêm lượt cho mỗi seed gần như không thêm tín hiệu.
- Chỉ chấm câu trả lời cuối; dataset không chứa lời giải từng bước. Một model, một prompt tiếng Việt; pass rate không đại diện cho model khác.
- Pilot (10 seed) cho pass rate 0.3, chạy chính thức (100 seed) cho 0.13: 10 seed quá ít để ước lượng độ khó.

## 9. Công cụ AI

Pipeline `src/generate_dataset.py`, `tests/test_generate_dataset.py` và README này được viết với hỗ trợ của Claude Code (AI coding assistant); người phụ trách đã chạy và kiểm số liệu.
