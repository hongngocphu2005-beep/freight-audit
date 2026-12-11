from pathlib import Path

import pandas as pd
import streamlit as st

from auditor import AuditError, audit, explain, fallback, llm_config

st.set_page_config(page_title="Freight Audit", layout="wide")
st.title("Freight Audit & Bill Matching")
SAMPLE = Path(__file__).parent / "sample_data"
NAMES = ["rate_card", "actual_ops", "carrier_bill"]

mode = st.sidebar.radio("Nguồn dữ liệu", ["Dữ liệu mẫu", "Upload CSV"])
if mode == "Dữ liệu mẫu":
    sources = [SAMPLE / f"{n}.csv" for n in NAMES]
else:
    sources = [st.sidebar.file_uploader(f"{n}.csv", type="csv", key=n) for n in NAMES]
    if not all(sources):
        st.info("Tải đủ 3 file CSV để bắt đầu đối soát.")
        st.stop()
    for s in sources:
        s.seek(0)

try:
    results = audit(*sources)
except AuditError as e:
    st.error(str(e))
    st.stop()

signature = "".join(r.model_dump_json() for r in results)
if st.session_state.get("signature") != signature:
    st.session_state.signature, st.session_state.explanations = signature, {}

billed = sum(r.billed_total or 0 for r in results)
over = sum(max(r.diff_amount or 0, 0) for r in results)
under = -sum(min(r.diff_amount or 0, 0) for r in results)
cols = st.columns(5)
cols[0].metric("Tổng hóa đơn (VND)", f"{billed:,}")
cols[1].metric("Nghi tính thừa (VND)", f"{over:,}")
cols[2].metric("Tính thiếu (VND)", f"{under:,}")
cols[3].metric("Tỷ lệ thừa", f"{over / billed:.1%}" if billed else "0%")
cols[4].metric("Dòng cần xử lý", f"{sum(r.status != 'MATCHED' for r in results)}/{len(results)}")

label = "Giải thích bằng LLM" if llm_config() else "Giải thích theo quy tắc (chưa có API key)"
if st.button(label):
    with st.spinner("Đang phân tích..."):
        st.session_state.explanations = explain(results)

rows = []
for r in results:
    ex = st.session_state.explanations.get(r.line_no) or fallback(r, "chưa gọi LLM")
    rows.append({
        "line_no": r.line_no, "invoice_id": r.invoice_id, "shipment_id": r.shipment_id,
        "status": r.status.value, "flags": ", ".join(r.flags), "billed_total": r.billed_total,
        "standard_total": r.standard_total, "diff_amount": r.diff_amount, "category": ex.category,
        "explanation": ex.explanation, "action": ex.action, "source": ex.source})
df = pd.DataFrame(rows).astype({c: "Int64" for c in ["billed_total", "standard_total", "diff_amount"]})

left, right = st.columns(2)
statuses = left.multiselect("Trạng thái", ["MATCHED", "MISMATCH", "REVIEW"])
flags = right.multiselect("Loại lỗi", sorted({f for r in results for f in r.flags}))
view = df
if statuses:
    view = view[view.status.isin(statuses)]
if flags:
    view = view[view.flags.apply(lambda s: bool(set(s.split(", ")) & set(flags)))]
st.dataframe(view, hide_index=True, width="stretch")

if view.empty:
    st.info("Không có dòng nào khớp bộ lọc.")
else:
    line = st.selectbox("Xem chi tiết dòng (số dòng trong file hóa đơn)", view.line_no.tolist())
    row = view[view.line_no == line].iloc[0]
    detail = next(r for r in results if r.line_no == line)
    st.write(f"**{row.invoice_id} / {row.shipment_id}**: {row.explanation}")
    st.write(f"Đề xuất: {row.action} (nguồn: {row.source})")
    st.json(detail.model_dump(mode="json"), expanded=False)


def safe(v: object) -> object:  # chặn CSV formula injection khi mở bằng Excel
    return "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r")) else v


report = view.apply(lambda s: s if pd.api.types.is_numeric_dtype(s) else s.map(safe))
st.download_button("Xuất báo cáo CSV", report.to_csv(index=False).encode("utf-8-sig"),
                   "freight_audit_report.csv", "text/csv")
