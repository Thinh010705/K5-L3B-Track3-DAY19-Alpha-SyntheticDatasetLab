# LAB 19 — Alpha · Tính biểu thức số học nhiều bước

**Trạng thái của nhánh này:** Environment, verifier của Quang và khung gọi OpenRouter đã qua test offline. **Nhánh này chưa gọi model thật và chưa có dataset thực tế.** Các số liệu dưới đây sẽ được điền sau khi tích hợp kết quả chạy của Quyền; không tính các ví dụ thử verifier là dữ liệu model sinh.

## Task và cách chấm

`src/environment.py` tạo biểu thức 4–6 số nguyên từ seed. Cùng seed tạo cùng đề và đáp án chuẩn; prompt gửi model không chứa đáp án. Model được yêu cầu trả về đúng một số nguyên. `src/verifier.py` chỉ PASS khi toàn bộ câu trả lời, sau khi bỏ khoảng trắng đầu/cuối, là một số nguyên bằng đáp án chuẩn. Verifier chỉ chấm kết quả cuối, chưa kiểm tra lập luận trung gian.

## Chạy lại

- Kiểm environment và verifier offline: `python3 -m unittest discover -s tests -v`.
- Nếu người chạy đủ điều kiện dùng OpenRouter, đặt API key vào biến môi trường `OPENROUTER_API_KEY` trên máy của mình, không đưa key lên GitHub.
- Sau khi chọn một model chat cố định trên OpenRouter, thay `MODEL_ID_CUA_NHOM` bằng ID đó và chạy thử một lượt: `python3 -m src.generate_dataset --model MODEL_ID_CUA_NHOM --tasks 1 --repeats 1 --output data/test_run.jsonl`.
- Sau khi xác nhận lượt thử thành công, chạy pilot: `python3 -m src.generate_dataset --model MODEL_ID_CUA_NHOM --tasks 10 --repeats 3 --output data/runs.jsonl`. Ghi model ID, nhiệt độ (mặc định `0.8`), phạm vi seed và ngày chạy thực tế ở đây. Script chờ mặc định 3,1 giây giữa các lượt; model `:free` có hạn mức ngày. Lệnh sẽ từ chối ghi đè file output đã tồn tại.
- Lỗi API/timeout được ghi riêng tại `data/runs_errors.jsonl` với seed, số lượt, loại lỗi và HTTP status (nếu có); chúng không được tính PASS/FAIL. Lỗi 401/403/429 làm script dừng để tránh gọi tiếp khi key hoặc hạn mức gặp vấn đề.

## Tự thử lừa verifier

Quang đã thử 10 ca trong [bảng red team](../data/redteam.md). Cách chấm ngây thơ bằng `int()` nhận sai `6_1` và chữ số Unicode; regex `\d` cũng nhận chữ số Unicode. Verifier chính thức dùng chữ số ASCII và không chuyển chuỗi model thành `int`; trong 10 ca đã thử, nó chấm đúng cả 10. Ca `61 hoặc 62` bị **FAIL — Sai định dạng**. Kết quả này chỉ chứng minh trên các ca đã thử, chưa phải độ chính xác tuyệt đối; nhóm cần xem thêm output model thật sau pilot.

## Số liệu và giới hạn

| Chỉ số | Kết quả hiện tại |
| --- | --- |
| Model và cấu hình đã chạy | Chưa chạy |
| Số lời gọi thử / thành công / lỗi | Chưa chạy |
| Số câu trả lời PASS / FAIL | Chưa chạy |
| Số mẫu giữ sau lọc / loại trùng | Chưa chạy |

Chưa có mẫu model bị loại để trình bày. Dataset sau pilot có thể thiên về dạng biểu thức do generator tạo; độ khó cần điều chỉnh theo PASS rate thực tế. Khung code được soạn với sự hỗ trợ của AI coding assistant; các thành viên cần tự kiểm và ghi đóng góp thực tế trong `TEAM.md`.
