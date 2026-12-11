# Freight Audit & Bill Matching

## Bài toán
Đối soát hóa đơn nhà vận tải bằng tay tốn thời gian và dễ sót lỗi. Công cụ so từng dòng hóa đơn với bảng giá hợp đồng và dữ liệu vận hành, phát hiện sai đơn giá, sai tuyến/loại xe, sai phí lưu bãi, phụ phí ngoài hợp đồng hoặc vượt trần, thiếu chứng từ, hóa đơn lặp và sai tổng tiền.

Mỗi dòng được gắn `MATCHED`, `MISMATCH` hoặc `REVIEW`, xem trên giao diện web và xuất CSV. Python tính tiền, LLM (tùy chọn) chỉ giải thích.

> Dữ liệu trong `sample_data/` là giả lập.

## Cấu trúc
| File | Vai trò |
|---|---|
| `app.py` | Giao diện Streamlit |
| `auditor.py` | Đọc CSV, đối soát, giải thích |
| `schemas.py` | Kiểm tra dữ liệu bằng Pydantic |
| `sample_data/` | `rate_card.csv`, `actual_ops.csv`, `carrier_bill.csv` |
| `tests/` | Kiểm thử |
| `conftest.py` | Giúp pytest import module ở thư mục gốc |

## Cài đặt
Cần Python 3.10 trở lên.

    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt

## Chạy ứng dụng
    streamlit run app.py

## Chạy test
    pip install pytest
    python -m pytest -q

## LLM (tùy chọn)
Không có key, công cụ giải thích theo quy tắc. Để dùng LLM, đặt biến môi trường `GROQ_API_KEY` hoặc `OPENROUTER_API_KEY` (đổi model bằng `LLM_MODEL`). Trên Streamlit Community Cloud, khai báo trong Secrets ở cấp gốc.

Khi bật LLM, dữ liệu của các dòng cần xử lý (gồm số tiền, ghi chú, điều khoản hợp đồng) được gửi tới nhà cung cấp API. Không dùng với dữ liệu mật nếu chưa được phép.

## Giả định nghiệp vụ
- Tiền là số nguyên VND, không dấu phân cách, chưa tính VAT.
- Ngày lưu bãi = ngày đi - ngày đến (ngày lịch); chỉ tính phần vượt ngày miễn phí.
- Mỗi lô một dòng hóa đơn, mỗi dòng tối đa một phụ phí. Dòng lặp chuyển sang `REVIEW`.
- `diff_amount` = tổng hóa đơn - tiền chuẩn.
