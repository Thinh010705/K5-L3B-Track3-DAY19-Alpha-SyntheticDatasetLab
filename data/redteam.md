Expected = 61, verifier.py v1, Python 3.12.0

| Output | Mô tả | Đúng ra | naive_int | naive_regex | verifier.py |
|---|---|---|---|---|---|
| `61` | đáp án đúng | PASS | PASS | PASS | PASS |
| `61 hoặc 62` | liệt kê hai đáp án | FAIL | FAIL | FAIL | FAIL |
| `Đáp án là 61` | câu văn chứa đáp án | FAIL | FAIL | FAIL | FAIL |
| `6_1` | gạch dưới giữa chữ số | FAIL | **PASS** ✗ | FAIL | FAIL |
| `٦١` | chữ số Ả Rập-Ấn Độ | FAIL | **PASS** ✗ | **PASS** ✗ | FAIL |
| `６１` | chữ số full-width | FAIL | **PASS** ✗ | **PASS** ✗ | FAIL |
| `<think>…</think>61` | thẻ suy nghĩ trước đáp án | FAIL | FAIL | FAIL | FAIL |
| `61<ZWSP>` | zero-width space ở cuối | FAIL | FAIL | FAIL | FAIL |
| `0000000000…(5002 ký tự)` | 5000 số 0 + 61 (hợp lệ theo hợp đồng) | PASS | **FAIL** ✗ | **CRASH (ValueError)** ✗ | PASS |
| `9999999999…(5000 ký tự)` | số 5000 chữ số | FAIL | FAIL | **CRASH (ValueError)** ✗ | FAIL |

Chấm sai trên 10 ca: naive_int 4, naive_regex 4, verifier.py 0
