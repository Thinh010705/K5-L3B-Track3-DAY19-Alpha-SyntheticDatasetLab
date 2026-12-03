# LAB 19 · Alpha (L3B) — Dataset biểu thức số học có verifier

> **Trạng thái:** KHUNG. Các mục _(chưa chạy)_ chỉ được điền bằng số in ra từ lệnh `stats` trên file thật.

## 1. Task và lý do chọn

Mỗi task là một biểu thức gồm 4–6 số nguyên (2–20) với `+`, `-`, `*`, lồng ngoặc từ trái sang (vd. `((((15 - 3) - 10) - 18) - 17)`), tạo lại được từ `seed` (`src/environment.py`). Model phải trả về **đúng một số nguyên**. Đáp án chuẩn do environment tính từ biểu thức có cấu trúc, nên code chấm được đúng/sai. Chi tiết giao diện: [CONTRACT.md](../CONTRACT.md).

_(Lý do chọn và độ khó sau pilot: chưa viết)_

## 2. Model và cấu hình

| Mục | Giá trị |
| --- | --- |
| Model | _(chưa chạy — nhóm cần chốt: Gemini theo CONTRACT hay OpenRouter theo nhánh của Thịnh)_ |
| Endpoint | chuẩn OpenAI chat completions, đổi bằng `--base-url` |
| temperature | _(chưa chạy)_ |
| Ngày chạy | _(chưa chạy)_ |
| Seed × lượt | _(chưa chạy)_ |

Giới hạn tái lập: model qua API không bảo đảm cùng output khi chạy lại; tái lập được là **task** (từ seed) và **số liệu** (từ `data/runs.jsonl`).

## 3. Cách chạy

```bash
export GEMINI_API_KEY=...                       # không ghi key vào repo
# OpenRouter: thêm --base-url https://openrouter.ai/api/v1 --api-key-env OPENROUTER_API_KEY --model <id>
python3 src/generate_dataset.py smoke           # gọi thử model 1 lần
python3 src/generate_dataset.py run --seeds 0-9 --attempts 3 --sleep 4
python3 src/generate_dataset.py filter          # -> data/accepted.jsonl, data/rejected_examples.jsonl
python3 src/generate_dataset.py stats --calls data/calls.jsonl
python3 -m pytest -q tests/
```

## 4. Verifier kiểm gì

Bỏ khoảng trắng đầu/cuối; rỗng → FAIL; không khớp toàn bộ `[+-]?[0-9]+` → FAIL "Sai định dạng"; so với `expected`. Không tìm số giữa câu, không `eval` text model trả về.

_(Kết quả test verifier: chưa chạy)_

## 5. Ca thử lừa verifier

Quang chạy 10 output lách (Unicode digits, `6_1`, thẻ `<think>`, số 5000 chữ số…) qua verifier và hai cách cài ngây thơ: `python3 src/redteam.py`, kết quả ở [data/redteam.md](../data/redteam.md). _(Tóm tắt cho README: chưa viết; thêm ca lừa từ output model thật sau pilot)_

## 6. Số liệu

Mọi số dưới đây lấy từ `python3 src/generate_dataset.py stats --calls data/calls.jsonl`.

| Số liệu | Giá trị |
| --- | --- |
| Lần gọi model / thành công / lỗi API | _(chưa chạy)_ |
| Lượt có câu trả lời (`runs.jsonl`) | _(chưa chạy)_ |
| PASS / FAIL | _(chưa chạy)_ |
| Giữ sau loại trùng (`accepted.jsonl`) | _(chưa chạy)_ |
| Task có cả PASS lẫn FAIL | _(chưa chạy)_ |
| FAIL theo lý do | _(chưa chạy)_ |

Kiểm tra tự động trong `stats`: `runs = PASS + FAIL`, `accepted ≤ PASS`, mọi dòng accepted là một lượt PASS, mọi dòng runs đúng 6 trường.

## 7. Quy tắc lọc

Giữ lượt `pass = true`. Loại trùng theo cặp **`expression` + `answer` nguyên văn**, giữ lần xuất hiện đầu. `rejected_examples.jsonl` lấy tối đa 10 lượt FAIL, ưu tiên lý do khác nhau. Nếu verifier đổi sau khi đã có dữ liệu, chấm lại toàn bộ bằng `rescore`.

## 8. Giới hạn

- Chỉ chấm câu trả lời cuối; dataset không chứa lời giải từng bước.
- Một model, một ngôn ngữ prompt; pass rate không đại diện cho model khác.
- _(Giới hạn quan sát được sau khi chạy: chưa viết)_

## 9. Công cụ AI

Pipeline `src/generate_dataset.py` và test `tests/test_generate_dataset.py` được viết với hỗ trợ của Claude Code (AI coding assistant); người phụ trách đã chạy và kiểm.
