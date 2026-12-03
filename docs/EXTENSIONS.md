# Phạm vi MVP đã nộp và hướng mở rộng

> Quyết định Trưởng nhóm 03/12/2026 20:56: tập trung hoàn thành **dự án tối thiểu** để tối đa khả năng vào chung kết. Các phần dưới đây **đã cắt hoặc rút gọn có chủ đích**, ghi lại để viết phần "Hướng mở rộng" trong báo cáo và làm tiếp sau vòng sơ khảo.

## 1. Những gì bản MVP CÓ

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| Dữ liệu mô phỏng có nhân quả (5.000 người, 150 dây, ~30.000 tương tác), nhãn không rò rỉ | Đủ (Bước 2.1–2.5) | `data/raw/truth.json`, `reports/data_quality.md`, `docs/feature_dictionary.md` |
| **Hụi Score**: WoE (bin đơn điệu) + Logistic Regression + hiệu chỉnh Platt, thang A = 60 / odds 20 / PDO 10 | Đủ | `artifacts/scorecard.json`, `reports/risk_report.md` |
| **Điểm tối thiểu của dây** $T_{g,k}$ theo kỳ nhận, trần niêm yết L7, gợi ý $c^{max}$ | Đủ | `huiscore/threshold.py`, test hợp đồng |
| **Eligibility 7 luật** (thứ tự D-10) | Đủ | `huiscore/eligibility_rules.py`, 34 test API |
| "Kiểm tra dây hụi của bạn" với điểm tự khai chấm bằng scorecard thật + 6 cờ đỏ | Đủ (trên web app) | `web/index.html`, `huiscore/scorecard.py › self_report_features` |
| Web app dùng thử trực tiếp (trang tĩnh, không cần máy chủ) | Đủ | `web/index.html` + `web/data.js` (sinh từ Python) |
| API FastAPI 13 endpoint (chế độ fixtures) | Đủ, chưa triển khai công khai | `api/`, `tests/test_api_contract.py` |

## 2. Những gì đã CẮT hoặc RÚT GỌN

| # | Hạng mục gốc (Lộ trình) | Bản MVP | Vì sao cắt | Cách làm tiếp |
|---|---|---|---|---|
| X1 | **Bước 4.1–4.2** Phân khúc K-Means (ma trận phân khúc, chọn k bằng silhouette + bootstrap ARI) | Không làm | Không thay đổi kết quả an toàn; tốn thời gian | Chạy K-Means trên `pref_features` (k ∈ [3, 6]), dùng phân khúc cho trọng số $w_s$ và điểm $f_{seg}$ |
| X2 | **Bước 4.4** Hàm phù hợp $R(u,g)$ 6 thành phần + tinh chỉnh trọng số trên lưới simplex | Luật xếp hạng 3 thành phần: biên an toàn σ((S − T)/5) 50%, gánh nặng tài chính 30%, mức đầy của dây 20% | Giữ bất biến quan trọng nhất (chỉ đề xuất dây đủ điều kiện) với chi phí thấp | Bổ sung $f_{amt}, f_{dur}, f_{goal}$ từ `pref_features`; tối ưu $w$ theo NDCG@5 trên valid |
| X3 | **Bước 4.5** MMR đa dạng hóa (λ = 0,7) | Không làm | Danh sách MVP ngắn (7 dây demo) | Áp MMR với độ tương tự theo (mức góp, thời hạn) |
| X4 | **Bước 4.6** Đánh giá đề xuất (NDCG@5, Recall@5 so 3 baseline, kiểm tra người mới) trên `choice_truth.json` | Không làm | Phụ thuộc X1–X3 | Tách tương tác theo thời gian, gọi `pref_features(..., until_ts=mốc_train)` để không rò rỉ |
| X5 | **Bước 3.5** Hiệu chỉnh $B_0$ trên lưới 100k–1tr + backtest tổn thất có/không có chính sách | $B_0$ = 300.000 đ **đã chốt theo lập luận độ phủ ngưỡng** (mô hình toán §16.3: lưới dây phổ biến phủ 35–84; ×2 ⇒ −10 điểm) | Backtest cần mô phỏng dây chạy theo thời gian | Mô phỏng tổn thất mỗi chỗ trên `hui_groups` × `user_scores`, chọn $B_0$ trên valid |
| X6 | **Bước 3.7** Kiểm định độc lập đầy đủ (PX-04: so hệ số với `truth.json`, ổn định theo seed, công bằng theo nhóm) | Báo cáo chỉ số chính (AUC, KS, Brier, ECE, dải điểm) trên tập test + so dấu hệ số với dấu thật | Thời gian | Chạy PX-04 đầy đủ; thêm kiểm tra 5 seed trên máy nhóm |
| X7 | **Bước 5.3–5.6** Next.js + shadcn/ui, tích hợp API thật, triển khai bền vững (máy chủ không ngủ) | Một trang HTML tĩnh tự chạy công thức (JS) với dữ liệu xuất từ Python; tự kiểm khớp JS ↔ Python khi tải trang | Không có máy chủ để ngủ hay sập; nhanh nhất để có link thật | Dựng Next.js gọi `api/` (13 endpoint đã có test), triển khai Render/Vercel |
| X8 | Hồ sơ demo dùng **điểm minh họa** trên đúng thang scorecard (api/fixtures) | Giữ | 5 persona phục vụ kịch bản demo cố định | Thay bằng điểm do scorecard chấm từ lịch sử thật của từng persona |
| X9 | `/check` của API: `self_score` còn lấy từ fixtures | Web app đã chấm bằng scorecard thật | API chưa triển khai | Gọi `huiscore.scorecard.self_report_features` + `score_row` trong `api/main.py` |
| X10 | Hụi có lãi | Khóa (QĐ-L2-7), báo "sắp hỗ trợ" | Ngoài phạm vi; khác cơ chế rủi ro | Mở `policy.yaml › check.supported_hui_types` sau khi có mô hình riêng |
| X11 | Kiểm 5 seed lại trên máy nhóm (Bước 2.3) | Số 5 seed đo lúc dò tham số | Mỗi seed ~3 phút trên máy nhóm | Chạy `huiscore.generate_data` với 5 seed, ghi vào `data_quality.md` |
