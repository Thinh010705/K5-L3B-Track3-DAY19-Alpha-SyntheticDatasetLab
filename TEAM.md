# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): Alpha
- Lớp: L3B
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): https://github.com/Thinh010705/K5-L3B-Track3-DAY19-Alpha-SyntheticDatasetLab — README nộp: [`submission/README.md`](submission/README.md); dataset trong [`data/`](data/); code trong [`src/`](src/) và [`tests/`](tests/).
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

Phần 1 — Environment: tạo task biểu thức số học, `reset(seed)`, `step(answer)` và prompt cho model. File phụ trách: `src/environment.py`; kiểm tra môi trường trong `tests/test_lab.py`.

### Đóng góp cụ thể

- Tạo biểu thức gồm 4–6 số nguyên với `+`, `-`, `*` và ngoặc; cùng seed cho cùng biểu thức và đáp án chuẩn. Tính đáp án trong environment và chỉ gửi biểu thức cho model, không gửi `expected`.
- Cài `reset(seed)` để khởi tạo task và `step(answer)` để giữ nguyên văn câu trả lời một lượt. Phối hợp tích hợp với verifier của Quang và pipeline/dataset của Quyền qua PR #2 và PR #3.
- Soạn environment và test; đã kiểm tra lại bằng test trong repo.

### Bằng chứng

- File: `src/environment.py`, `tests/test_lab.py` (các ca `EnvironmentTests`); commit `167e92d` và PR #2.
- Chạy lại: `python3 -m pytest -q tests/` → **37 passed**; `python3 -m src.redteam` → verifier chấm đúng **10/10** ca; `python3 src/generate_dataset.py stats --calls data/calls.jsonl` → **300 runs, 82 PASS, 218 FAIL, 30 accepted, mọi kiểm tra nhất quán đều đúng**. Đếm độc lập bằng `wc`/`grep` cũng cho 300 / 82 / 30. Riêng `EnvironmentTests` kiểm 20 seed, so đáp án với cây `ast` và xác nhận prompt không lộ `expected`.

## Cao Minh Quang - 2A202603906

### Phần việc phụ trách

Phần 1 — Verifier: code trả PASS hoặc FAIL kèm lý do; thử lừa verifier. File phụ trách: `src/verifier.py`, `tests/test_verifier.py`, `src/redteam.py`, `data/redteam.md`, `data/test_verifier_output.txt`.

### Đóng góp cụ thể

- **Verifier kiểm gì** (`src/verifier.py`, `verify(answer, expected) -> {"pass", "reason"}`): bỏ khoảng trắng đầu/cuối; rỗng → FAIL "Câu trả lời rỗng"; toàn chuỗi không khớp `[+-]?[0-9]+` (chỉ chữ số ASCII) → FAIL "Sai định dạng"; so dạng chuỗi đã chuẩn hoá (bỏ `+`, bỏ số 0 đầu) với `expected` → PASS "Đúng đáp án" / FAIL "Sai đáp án". Không tìm số giữa câu, không `eval`, không gọi `int()` trên text model. `answer` không phải chuỗi (vd. `None`) → FAIL; `expected` sai kiểu → `TypeError`.
- **Ca đã thử lừa** (`src/redteam.py`, kết quả ở `data/redteam.md`): 10 output so với hai cách cài "ngây thơ" trông như đúng quy tắc. `int(answer.strip())` cho PASS `6_1`, `٦١`, `６１` (đáp án 61); regex `\d` cho PASS chữ số Unicode và crash `ValueError` với số 5000 chữ số. Vá: chỉ nhận `[0-9]` ASCII bằng `re.fullmatch`, so sánh dạng chuỗi thay vì `int()`. `verifier.py` chấm đúng 10/10 ca. Kiểm test bắt được lỗi: cố ý đổi `[0-9]` thành `\d` thì test báo FAIL đúng 2 ca chữ số Unicode. Các ca này là chuỗi tự nghĩ ra, không phải output model.
- **Rà trên dữ liệu thật:** chấm lại toàn bộ 760 lượt trong 16 file `runs.jsonl` (pilot, hiệu chỉnh, archive gemma, chạy chính thức) bằng verifier v1: 0 lượt lệch, nên không đổi `VERIFIER_VERSION`. Ca lách thật từ model: ở pilot 1, llama-3.1-8b viết lời giải và 14/19 câu "Sai định dạng" có số cuối đúng; verifier chấm FAIL đúng quy tắc.
- **Chạy lại README nộp** (người không viết README): mọi lệnh ở mục 3 của `submission/README.md` cho đúng số đã ghi. Phát hiện `python -m src.redteam` crash `UnicodeEncodeError` trên console Windows không bật UTF-8; đã sửa.
- Tích hợp: chuyển test sang `unittest`, import kiểu package `src` theo khung của Thịnh; thử ghép PR #1 với PR #2 trước khi merge.
- Dùng AI coding assistant (Claude Code) để viết verifier, test, red team và kiểm số liệu; tôi đọc, chạy lại và chịu trách nhiệm giải thích verifier. Đã ghi trong README.

### Bằng chứng

- PR #1 (merge `df34a9b`), commit `a7dae71` (verifier, test, red team), `8d491ac` (chuyển sang unittest).
- Test: `python3 -m pytest -q tests/` (37 passed, gồm 8 test verifier với 47 ca qua `subTest`); riêng verifier: `python3 -m unittest discover -s tests -p test_verifier.py -v` (8 test OK).
- Red team: `python3 -m src.redteam` (in lại bảng trong `data/redteam.md`, dòng cuối: `naive_int 4, naive_regex 4, verifier.py 0`).
- Chấm lại dữ liệu thật: `python3 src/generate_dataset.py rescore --runs data/runs.jsonl --out /tmp/rescored.jsonl` rồi `cmp data/runs.jsonl /tmp/rescored.jsonl` (giống hệt từng byte); lặp cho từng file `runs.jsonl` trong `data/`.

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
- Test: `python3 -m pytest -q tests/` (37 passed).

