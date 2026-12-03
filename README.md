# Hụi Marketplace — chấm điểm tin cậy và đặt ngưỡng an toàn cho dây hụi

**Bài dự thi MoMo Techday 2026 · Đội 23KDL (TD26-CR39PQ)** · Chủ đề: chống lừa đảo (vỡ hụi, giật hụi) kết hợp trợ lý AI tài chính.

> Một câu: AI **(A)** chấm **Hụi Score** cho từng người và tự đặt **điểm tối thiểu cho từng dây hụi, theo từng kỳ nhận**, rồi **(B)** chỉ đề xuất những dây người dùng đủ điều kiện và chi trả được. Mục tiêu là chặn vỡ hụi **trước khi** tiền rời khỏi ví. Nền tảng không làm chủ hụi, không giữ tiền, không bồi hoàn.

**Dùng thử:** <https://claude.ai/artifact/EMAmoYSTKRwH7HsrJ3dVVV>, hoặc mở `web/index.html` (cần `web/data.js` cạnh bên). Giao diện "Xuân an tâm" dùng sắc hồng MoMo và họa tiết Tết; font Be Vietnam Pro tải từ Google Fonts, khi không có mạng thì dùng font hệ thống. Thêm `#tests` vào cuối link để xem 16 kịch bản kiểm thử chạy trực tiếp.

---

## 1. Kết quả chính (chạy thật trên máy nhóm, 03/12/2026, dữ liệu mô phỏng)

| Hạng mục | Kết quả | Nguồn |
|---|---|---|
| Hụi Score — tập test 1.000 người chưa dùng khi huấn luyện | **AUC 0,830** (97% trần lý thuyết 0,854), KS 0,541, Brier 0,062, **ECE 0,013** | `artifacts/metrics.json`, `reports/risk_report.md` |
| Tỷ lệ vỡ hụi theo dải điểm (test) | 30,9% (< 40) → 13,4% → 4,2% → 5,7% → 1,8% → **0,6%** (≥ 80) | như trên |
| Chất lượng dữ liệu | **23/23** kiểm tra đạt, 0 lỗi chặn | `reports/data_quality.md` |
| Ngưỡng dây | 150 dây mô phỏng đều niêm yết được, \(T_g\) 35–84; dây 2tr × 24 kỳ bị chặn (L7) | `huiscore/threshold.py` |
| Kiểm thử | **144 test đạt** (2 bỏ qua: chỗ giữ engine của API); **16/16 kịch bản E2E**; JS ↔ Python **438/438 ca** | `tests/`, web `#tests` |

## 2. Sản phẩm làm được gì

| Màn hình | Tính năng | Thuật toán / luật |
|---|---|---|
| Hụi Score | Điểm 0–100, xác suất vỡ hụi 12 tháng, điểm thành phần cộng đúng bằng điểm, lý do, cách tăng điểm | Scorecard WoE + LR + Platt (A1) |
| Dây hụi | Điểm tối thiểu từng dây và **từng kỳ nhận**, xét 7 luật, chọn kỳ, đồng ý thỏa thuận, tham gia, sổ hụi | \(T_{g,k}\) (A3), Eligibility D-10, P1 |
| Đề xuất cho bạn | Chỉ dây đủ điều kiện, xếp theo biên an toàn – gánh nặng – mức đầy, 2 lý do mỗi dây; khu "gần đủ" chỉ ra kỳ muộn vào được ngay | B (bản rút gọn) |
| Kiểm tra dây hụi của bạn | Phân tích dây **bên ngoài app**: điểm tự khai bằng scorecard thật, ngưỡng theo kỳ, gánh nặng, mức góp an toàn, **6 cờ đỏ** có căn cứ NĐ 19/2019, dây an toàn hơn; không lưu, không gửi đi | A1 + A3 + cờ đỏ |
| Tạo dây | Chủ hụi nhập mức góp/số kỳ → ngưỡng, kiểm L4 (chủ hụi đủ điểm), L7 (trần niêm yết), P2 (nhắc UBND), gợi ý mức góp | A3 |
| Về mô hình | Chỉ số mô hình, tỷ lệ vỡ hụi theo dải điểm, cách tính ngưỡng | — |
| Kịch bản kiểm thử | 16 kịch bản E2E chạy trong trình duyệt, so mong đợi – thực tế | — |

## 3. Cấu trúc repo

```
Hui-Marketplace/
├── README.md                 ← file này
├── PRD.md                    yêu cầu sản phẩm, persona, luật L1–L9 / P1–P4
├── policy.yaml               MỘT nguồn sự thật cho mọi tham số chính sách
├── models.py, schema.md      hợp đồng dữ liệu (Pydantic v2) và từ điển dữ liệu
├── huiscore/                 Thuật toán A
│   ├── generate_data.py      sinh users, payments, truth.json (Bước 2.1)
│   ├── features.py           8 đặc trưng rủi ro + nhãn L8
│   ├── build_features.py     → data/processed/risk_features.parquet (2.4)
│   ├── quality.py, dq_report.py, charts.py   kiểm tra chất lượng + 6 biểu đồ (2.3)
│   ├── scorecard.py          WoE + LR + Platt → Hụi Score (Phase 3)
│   ├── threshold.py          EAD, PD_max, hazard, T_{g,k}, c_max, L7, P2
│   ├── eligibility_rules.py  7 luật, thứ tự D-10
│   ├── red_flags.py          6 cờ đỏ của "Kiểm tra dây hụi"
│   └── export_web.py         → web/data.js (+ ca đối chiếu cho trang tự kiểm)
├── huirec/                   Thuật toán B: sinh dây/sở thích/tương tác (2.2), đặc trưng (2.5)
├── api/                      FastAPI 13 endpoint (fixtures), SQLite cho thành viên và sổ hụi
├── web/                      web app tĩnh: index.html + data.js
├── data/raw/, data/processed/   dữ liệu mô phỏng (seed 42) và 3 bảng đặc trưng
├── artifacts/                scorecard.json, metrics.json, user_scores.parquet
├── reports/                  data_quality.md, risk_report.md, figures/*.svg
├── docs/
│   ├── MoMo_Hui_Mathematical_Model.md   mô hình toán bản 2.0 (khớp code; §16 lý do từng quyết định)
│   ├── feature_dictionary.md
│   └── EXTENSIONS.md         phạm vi MVP và hướng mở rộng
└── tests/                    hợp đồng, dữ liệu, scorecard, API, 16 kịch bản E2E
```

## 4. Cài đặt và chạy lại toàn bộ

Yêu cầu: Python 3.12 (đã chạy trên 3.12.9), Pydantic 2.12.5.

```bash
pip install -r requirements.txt
python -m huiscore.generate_data      # 2.1 (đã có sẵn trong data/raw, không bắt buộc chạy lại)
python -m huirec.generate_data        # 2.2
python -m huiscore.build_features     # 2.4
python -m huirec.build_features       # 2.5
python -m huiscore.dq_report          # 2.3: reports/data_quality.md + 6 biểu đồ + docs/feature_dictionary.md
python -m huiscore.scorecard          # Phase 3: artifacts/ + reports/risk_report.md
python -m huiscore.export_web         # web/data.js
python -m pytest -q                   # toàn bộ kiểm thử
uvicorn api.main:app --reload         # API (tùy chọn)
```

Mở `web/index.html` trong trình duyệt là dùng được ngay. Có thể đưa thư mục `web/` lên GitHub Pages hoặc bất kỳ máy chủ tĩnh nào. Cùng seed **và cùng phiên bản thư viện** thì ra cùng dữ liệu (`data/raw/truth.json › environment`).

## 5. Thiết kế mô hình (tóm tắt — chi tiết và lý do: `docs/MoMo_Hui_Mathematical_Model.md` §16)

- **Hụi Score.** Có 8 đặc trưng từ 12 tháng quan sát: đúng hạn (làm trơn Beta), ngày trễ lớn nhất, số kỳ bỏ, thu nhập (log), độ biến động thu nhập, gánh nặng, đệm thanh khoản, tuổi tài khoản.
  - Nhãn vỡ hụi lấy từ 12 tháng **sau** đó: bỏ 2 kỳ liên tiếp hoặc trễ quá 60 ngày. Không rò rỉ nhãn.
  - Chia bin WoE đơn điệu, dùng Logistic Regression rồi hiệu chỉnh Platt.
  - Thang điểm: A = 60, odds 20:1, PDO = 10, tức +10 điểm ≈ rủi ro giảm một nửa.
- **Điểm tối thiểu của dây, theo kỳ nhận \(k\).**
  - Người nhận kỳ \(k\) còn nợ dây \(EAD = c(N-k)\).
  - Xác suất vỡ hụi chấp nhận được \(PD^{max} = \min(30\%, B_0/(EAD \cdot LGD))\), với \(B_0\) = 300.000 đ và LGD = 0,6.
  - Quy về 12 tháng bằng hazard, đổi sang điểm rồi kẹp trong [35, 90].
  - Dây cần trên 90 điểm thì không niêm yết.
- **Eligibility.** Thứ tự xét: đóng → đã tham gia → đủ người → tối đa 3 dây → gánh nặng sau khi tham gia ≤ 30% → đủ điểm → hồ sơ mỏng cần xem xét. Chặn cứng trước, xem xét mềm sau.
- **Đề xuất (bản nộp).** Chỉ xếp hạng các dây đã đủ điều kiện:
  - công thức: \(0{,}5\,\sigma((S-T)/5) + 0{,}3\,(1 - \text{gánh nặng}/30\%) + 0{,}2\,\text{mức đầy}\);
  - mỗi dây kèm 2 lý do.

## 6. Phạm vi MVP và hướng mở rộng

Đã rút gọn có chủ đích (chi tiết `docs/EXTENSIONS.md`):
- K-Means phân khúc;
- hàm phù hợp \(R(u,g)\) 6 thành phần và tinh chỉnh trọng số theo NDCG;
- MMR đa dạng hóa;
- hiệu chỉnh \(B_0\) bằng backtest;
- giao diện Next.js gọi API.

Thiết kế đầy đủ đã có trong mô hình toán (§6–8), dữ liệu cho bước này đã có (`choice_truth.json`, `pref_features.parquet`), và API 13 endpoint đã có test.

**Khác biệt đã biết:**
- 5 hồ sơ demo dùng điểm minh họa trên đúng thang scorecard.
- Endpoint `/check` của API đang chạy chế độ fixtures. Web app đã chấm điểm tự khai bằng scorecard thật.

## 7. Dữ liệu, giấy phép và công cụ AI

- **100% dữ liệu mô phỏng** do nhóm tự sinh (mô hình biến ẩn, seed 42). **Không có dữ liệu cá nhân thật.** Không dùng tuổi, giới tính, vùng miền trong mô hình.
- **Căn cứ tham khảo:** Nghị định 19/2019/NĐ-CP về họ, hụi, biêu, phường. Đây là cách nhóm đọc văn bản để thiết kế, **không phải tư vấn pháp lý**. Hụi Score **không phải điểm tín dụng chính thức**.
- **Thư viện mã nguồn mở:**
  - FastAPI, Pydantic, PyYAML, pytest: MIT;
  - NumPy, pandas, scikit-learn, Uvicorn, HTTPX: BSD-3-Clause;
  - PyArrow: Apache-2.0.
  - Web app không dùng thư viện ngoài.
- **Công cụ AI:** trợ lý lập trình (Claude) hỗ trợ rà công thức, viết mã, sinh kiểm thử và soạn tài liệu. Mọi công thức, tham số và kết quả được nhóm kiểm tra và **chạy lại trên máy của nhóm**. Log nằm trong thư mục nhật ký của nhóm.
