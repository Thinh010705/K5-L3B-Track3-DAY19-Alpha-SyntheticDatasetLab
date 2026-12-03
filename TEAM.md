# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): Alpha
- Lớp: L3B
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/Thinh010705/K5-L3B-Track3-DAY19-Alpha-SyntheticDatasetLab
- Task nhóm chọn: Tính giá trị biểu thức số học nhiều bước (4–6 số nguyên, phép `+`, `-`, `×` và ngoặc; model trả lời một số nguyên).

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Nguyễn Năng Thịnh | 2A202604028 | Environment |
|   2 | Cao Minh Quang | 2A202603906 | Verifier |
|   3 | Hoàng Minh Quyền | 2A202603961 | Dataset và README |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## Nguyễn Năng Thịnh - 2A202604028

### Phần việc phụ trách

Phần 1 — Environment: task, `reset` / action / `step`, chỗ model làm việc. File phụ trách: chưa cập nhật.

### Đóng góp cụ thể

Chưa cập nhật; thành viên tự ghi sau khi thực hiện.

### Bằng chứng

Chưa cập nhật; thành viên tự ghi đường dẫn file hoặc mã commit và cách chạy lại.

## Cao Minh Quang - 2A202603906

### Phần việc phụ trách

Phần 1 — Verifier: code trả PASS hoặc FAIL kèm lý do; thử một ca lừa verifier. File phụ trách: chưa cập nhật.

### Đóng góp cụ thể

Chưa cập nhật; thành viên tự ghi điều kiện kiểm, ca đã thử lừa, kết quả và cách vá nếu lách được.

### Bằng chứng

Chưa cập nhật; thành viên tự ghi đường dẫn file hoặc mã commit và cách chạy lại.

## Hoàng Minh Quyền - 2A202603961

### Phần việc phụ trách

Phần 2 — Dataset và README: sinh, chấm, lọc dữ liệu; ghi số liệu, mẫu bị loại và giới hạn còn thiếu. File phụ trách: `src/generate_dataset.py`, `tests/test_generate_dataset.py`, `data/` (runs, calls, accepted, rejected_examples, pilot, archive), `submission/README.md`. Tích hợp nhánh environment (Thịnh) và verifier (Quang) vào nhánh `quyen/dataset-pipeline-readme`.

### Đóng góp cụ thể

- Viết pipeline `src/generate_dataset.py` với các lệnh `smoke` (gọi thử model), `run` (reset → model → step → verify → ghi `data/runs.jsonl`, chỉ ghi thêm, chạy lại thì bù lượt thiếu), `rescore`, `filter`, `stats` (đếm lại và kiểm `runs = PASS + FAIL`, `accepted ≤ PASS`, schema 6 trường). Lỗi API/timeout ghi riêng vào `data/calls.jsonl`, không bao giờ tính là PASS. 25 test trong `tests/test_generate_dataset.py`.
- Tích hợp: gộp nhánh của Thịnh và Quang; giữ `verifier.py` của Quang theo phân công; sửa pipeline để gọi `reset()` mỗi lượt vì `step()` chỉ nhận một câu trả lời.
- Chọn model qua pilot: `llama-3.1-8b-instruct` 0/30 PASS (19 lượt sai định dạng vì viết lời giải), hiệu chỉnh 12 model, chạy `gemma-3-12b-it` 100 seed × 2 (26/200 PASS, lưu ở `data/archive_gemma-3-12b/`), rồi chọn `qwen/qwen3-30b-a3b-instruct-2507`.
- Dataset chính thức: sinh **300** lượt (100 seed × 3), **82 PASS / 218 FAIL**, giữ **30** mẫu sau loại trùng theo `expression` + `answer` nguyên văn (bỏ 52 bản trùng). Lý do loại: toàn bộ 218 lượt FAIL là "Sai đáp án". Tổng chi phí API 0.0056 USD.
- Viết `submission/README.md`: task, model/cấu hình, cách chạy, verifier, ca thử lừa (gồm ca thật từ model: lời giải có số cuối đúng vẫn bị FAIL "Sai định dạng"), số liệu, quy tắc lọc, giới hạn.
- Dùng AI coding assistant (Claude Code) để viết code, test và README; tôi chạy lại và kiểm số liệu. Đã ghi trong README.

### Bằng chứng

- Commit: `6b7c4bf` (pipeline + test), `c8961d0` (tích hợp), `fc50656` (pilot + chạy gemma), `e577fb2` (chạy chính thức qwen3) trên nhánh `quyen/dataset-pipeline-readme`.
- Tính lại số sinh / giữ / loại: `python3 src/generate_dataset.py stats --calls data/calls.jsonl` (300 runs, 82 pass, 218 fail, 30 accepted, mọi `checks` true). Đếm độc lập: `wc -l < data/runs.jsonl`, `grep -c '"pass": true' data/runs.jsonl`, `wc -l < data/accepted.jsonl`.
- Test: `python3 -m pytest -q tests/` (76 passed).

