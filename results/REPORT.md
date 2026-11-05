# Báo cáo mô phỏng vỉa - Vỉa cát kết phân lớp (mô hình tổng hợp)

*Sinh tự động bởi `src/analysis.py`. Bộ mô phỏng: OPM Flow 2026.04 (black-oil, ẩn hoàn toàn). Deck CMG IMEX tương đương nằm trong `cmg/`.*

## 1. Tóm tắt

| Chỉ tiêu | Suy giảm tự nhiên | Bơm ép nước |
|---|---:|---:|
| OOIP (mô phỏng), MMSTB | 44.53 | 44.53 |
| Thời gian giữ ổn định 6 000 STB/d, năm | 3.9 | 6.5 |
| Thời điểm ngừng khai thác, năm | 5.5 | > 20 (vẫn khai thác) |
| Dầu thu hồi Np (trữ lượng thu hồi), MMSTB | **9.82** | **24.78** |
| Np, triệu m³ | 1.56 | 3.94 |
| Hệ số thu hồi dầu RF | **22.1 %** | **55.6 %** |
| Khí thu hồi Gp, Bscf | 13.05 | 14.15 |
| Nước khai thác Wp, MMSTB | 0.00 | 38.80 |
| Nước bơm ép Wi, MMSTB | 0.00 | 68.66 |
| Áp suất vỉa cuối, psia | 1,017 | 2,417 |
| Độ ngập nước cuối | 0.0 % | 94.2 % |
| GOR lớn nhất, scf/STB | 4,900 | 605 |
| Dầu còn lại trong vỉa, MMSTB | 34.70 | 19.75 |

Bơm ép nước tăng trữ lượng thu hồi thêm **14.95 MMSTB** (+33.6 điểm % RF) so với khai thác suy giảm tự nhiên.

## 2. Mô hình vỉa

* Lưới Cartesian 21×21×5 = 2205 ô, ΔX = ΔY = 200 ft; diện tích 405 acre (164 ha); nóc vỉa 8000 ft; tổng chiều dày 120 ft.
* 5 lớp, độ thấm log-normal có tương quan không gian (seed cố định), kv/kh = 0,1; độ rỗng theo quan hệ φ = 0,05 + 0,03·ln(k).
* Áp suất ban đầu 4000 psia tại 8000 ft, Pb = 2500 psia (dầu chưa bão hòa), ranh giới dầu-nước 8200 ft (dưới đáy vỉa), không có mũ khí.
* PVT: Standing (Rs, Bo), Beggs-Robinson (μo), Hall-Yarborough (z), Lee-Gonzalez-Eakin (μg). Boi = 1.3145 rb/STB, Rsi = 581 scf/STB.
* Độ thấm pha Corey: Swc = 0.2, Sorw = 0.25, Sgc = 0.05, Sorg = 0.2; mô hình 3 pha Stone II.
* Giếng: 4 giếng khai thác ở 4 góc (P1-P4), 1 giếng bơm ép ở tâm (I1, mô hình 5 điểm ngược), mở vỉa cả 5 lớp, rw = 0.25 ft.
* Điều khiển: Qo ≤ 1500 STB/d/giếng, Qliquid ≤ 2500 STB/d/giếng, BHP ≥ 1000 psia. Bơm ép từ 2028-01-01: Qwi ≤ 10000 STB/d, BHP ≤ 5000 psia.
* Giới hạn kinh tế mỗi giếng: Qo < 100 STB/d hoặc WCT > 95% thì đóng giếng. Thời gian dự báo 20 năm (2027-2047).

![](figures/fig01_static_properties.png)

![](figures/fig02_pvt_relperm.png)

## 3. Trữ lượng dầu tại chỗ (OOIP)

| Phương pháp | OOIP (MMSTB) | OOIP (triệu m³) |
|---|---:|---:|
| Thể tích theo từng ô lưới (Σ PV·So/Bo) | 44.47 | 7.07 |
| Công thức 7758·A·h·φ·(1-Swi)/Boi | 44.47 | 7.07 |
| Bộ mô phỏng OPM Flow (FOIP ban đầu) | 44.53 | 7.08 |
| Cân bằng vật chất Havlena-Odeh (từ dữ liệu khai thác) | 44.65 | 7.10 |
| Monte Carlo P90 / P50 / P10 | 38.33 / 42.67 / 47.08 | 6.09 / 6.78 / 7.49 |

Thông số trung bình: A = 405.0 acre, h = 120 ft, φ = 0.1938, Swi = 0.200, Boi = 1.3145 rb/STB. Khí hòa tan ban đầu ≈ 25.82 Bscf.

Phân bố OOIP theo lớp: L1 sand 7.66 MMSTB, L2 shaly sand 9.91 MMSTB, L3 clean sand 10.98 MMSTB, L4 tight sand 3.76 MMSTB, L5 sand 12.15 MMSTB.

Monte Carlo (50 000 lần thử, phân bố tam giác): A ∈ [-15%, +10%], h ∈ ±10%, φ ∈ [-0,02; +0,015], Sw ∈ [0,18; 0,25], Boi ∈ [-0,02; +0,03].

Trữ lượng thu hồi theo xác suất (OOIP × RF mô phỏng, đơn giản hóa):

| Kịch bản | Thấp (P90), MMSTB | Cơ sở (P50), MMSTB | Cao (P10), MMSTB |
|---|---:|---:|---:|
| Suy giảm tự nhiên | 8.46 | 9.41 | 10.39 |
| Bơm ép nước | 21.33 | 23.74 | 26.20 |

![](figures/fig06_volumetric_montecarlo.png)

## 4. Động thái khai thác

![](figures/fig03_field_rates.png)

![](figures/fig04_pressure_wct_gor_rf.png)

![](figures/fig05_well_oil_rates.png)

**Suy giảm tự nhiên.** Áp suất giảm nhanh từ 4 000 psia xuống dưới Pb sau khoảng 212 ngày; khí tách ra, khi Sg vượt Sgc thì GOR tăng mạnh (tối đa 4,900 scf/STB). Giếng chạm giới hạn BHP 1000 psia, lưu lượng sụt nhanh và toàn bộ giếng bị đóng theo giới hạn kinh tế sau ~5.5 năm. RF = 22.1% - điển hình cho cơ chế khí hòa tan.

**Bơm ép nước.** Sau 1 năm suy giảm, I1 bơm ép giúp áp suất hồi phục lên ~4,540 psia, GOR giữ quanh Rsi. Nước xâm nhập giếng khai thác ở năm ~4.3; ổn định sản lượng kéo dài 6.5 năm. Đến năm 20, WCT = 94.2%, RF = 55.6%.

### Bảng sản lượng theo năm - Suy giảm tự nhiên

| Năm | Qo (STB/d) | Qw (STB/d) | Qg (Mscf/d) | Qwi (STB/d) | P cuối năm (psia) | WCT | GOR (scf/STB) | Np (MMSTB) | RF (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2027 | 6,000 | 0 | 3,399 | 0 | 2,354 | 0.000 | 566 | 2.19 | 4.9 |
| 2028 | 6,000 | 0 | 3,382 | 0 | 2,080 | 0.000 | 564 | 4.39 | 9.9 |
| 2029 | 6,000 | 0 | 6,048 | 0 | 1,774 | 0.000 | 1,008 | 6.58 | 14.8 |
| 2030 | 5,973 | 1 | 13,051 | 0 | 1,314 | 0.000 | 2,185 | 8.76 | 19.7 |
| 2031 | 2,823 | 1 | 9,382 | 0 | 1,031 | 0.000 | 3,323 | 9.79 | 22.0 |
| 2032 | 103 | 0 | 470 | 0 | 1,017 | 0.000 | 4,574 | 9.82 | 22.1 |
| 2033 | 0 | 0 | 0 | 0 | 1,018 | 0.000 | 0 | 9.82 | 22.1 |

### Bảng sản lượng theo năm - Bơm ép nước

| Năm | Qo (STB/d) | Qw (STB/d) | Qg (Mscf/d) | Qwi (STB/d) | P cuối năm (psia) | WCT | GOR (scf/STB) | Np (MMSTB) | RF (%) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2027 | 6,000 | 0 | 3,399 | 0 | 2,354 | 0.000 | 566 | 2.19 | 4.9 |
| 2028 | 6,000 | 0 | 3,278 | 10,000 | 2,461 | 0.000 | 546 | 4.39 | 9.9 |
| 2029 | 6,000 | 0 | 3,504 | 10,000 | 2,968 | 0.000 | 584 | 6.58 | 14.8 |
| 2030 | 6,000 | 0 | 3,507 | 10,000 | 3,837 | 0.000 | 585 | 8.77 | 19.7 |
| 2031 | 6,000 | 169 | 3,497 | 9,584 | 4,534 | 0.027 | 583 | 10.96 | 24.6 |
| 2032 | 6,000 | 1,077 | 3,493 | 8,579 | 4,486 | 0.152 | 582 | 13.15 | 29.5 |
| 2033 | 5,826 | 2,821 | 3,391 | 9,814 | 4,314 | 0.326 | 582 | 15.28 | 34.3 |
| 2034 | 4,987 | 4,656 | 2,901 | 10,000 | 3,879 | 0.483 | 582 | 17.10 | 38.4 |
| 2035 | 4,188 | 5,795 | 2,436 | 10,000 | 3,372 | 0.580 | 582 | 18.63 | 41.8 |
| 2036 | 3,400 | 6,600 | 1,978 | 10,000 | 2,936 | 0.660 | 582 | 19.87 | 44.6 |
| 2037 | 2,764 | 7,236 | 1,601 | 10,000 | 2,579 | 0.724 | 579 | 20.88 | 46.9 |
| 2038 | 2,244 | 7,756 | 1,251 | 10,000 | 2,475 | 0.776 | 557 | 21.70 | 48.7 |
| 2039 | 1,833 | 8,167 | 1,003 | 10,000 | 2,434 | 0.817 | 547 | 22.37 | 50.2 |
| 2040 | 1,516 | 8,484 | 817 | 10,000 | 2,402 | 0.848 | 539 | 22.92 | 51.5 |
| 2041 | 1,255 | 8,745 | 671 | 10,000 | 2,376 | 0.874 | 534 | 23.38 | 52.5 |
| 2042 | 1,051 | 8,949 | 559 | 10,000 | 2,355 | 0.895 | 532 | 23.77 | 53.4 |
| 2043 | 889 | 9,111 | 471 | 10,000 | 2,338 | 0.911 | 530 | 24.09 | 54.1 |
| 2044 | 756 | 9,244 | 400 | 10,000 | 2,323 | 0.924 | 530 | 24.37 | 54.7 |
| 2045 | 644 | 9,356 | 342 | 10,000 | 2,310 | 0.936 | 531 | 24.60 | 55.3 |
| 2046 | 479 | 8,056 | 253 | 10,000 | 2,417 | 0.944 | 529 | 24.78 | 55.6 |

## 5. Kiểm chứng trữ lượng bằng phương pháp giải tích

### 5.1 Đường cong suy giảm Arps

| Kịch bản | qi (STB/d) | Di (1/năm) | b | Cửa sổ khớp (năm) | Kết quả |
|---|---:|---:|---:|---|---|
| Suy giảm tự nhiên | 7,867 | 2.38 | 0.00 (≈ hàm mũ) | 4.0-5.1 | EUR (DCA) = 9.90 MMSTB so với mô phỏng 9.82 (+0.8%) |
| Bơm ép nước | 5,979 | 0.20 | 0.00 (≈ hàm mũ) | 6.7-13.2 | Dự báo Np năm 20 = 24.74 MMSTB so với mô phỏng 24.78 (-0.1%); EUR tới 400 STB/d = 24.77 MMSTB (năm 20.2) |

![](figures/fig07_decline_curve.png)

### 5.2 Cân bằng vật chất và xu thế WOR

* Havlena-Odeh (F = N·(Eo + Efw)) từ Np, Gp, FPR của kịch bản suy giảm cho N = **44.65 MMSTB**, sai khác +0.3% so với OOIP của mô hình.
* Xu thế ln(WOR) - Np (bơm ép nước, khớp đoạn thẳng cuối WCT ≥ 80%) ngoại suy tới WOR = 19 (WCT 95%) cho Np ≈ **25.09 MMSTB** (mô phỏng: 24.78 MMSTB tại năm 20, WCT 94.2%).

![](figures/fig08_mbe_wor.png)

## 6. Phân bố áp suất và độ bão hòa

![](figures/fig09_depletion_sgas_maps.png)

![](figures/fig10a_depletion_pressure_maps.png)

![](figures/fig10b_waterflood_swat_maps.png)

![](figures/fig11_cross_section_sw.png)

## 7. Nhận xét

1. Cơ chế khí hòa tan cho thu hồi thấp và cạn nhanh: khí tự do thoát ra và bị khai thác (GOR tăng ~8 lần so với Rsi), năng lượng vỉa mất đi, áp suất xuống ~1 000 psia (bằng BHP tối thiểu) nên giếng ngừng chảy.
2. Duy trì áp suất bằng bơm ép nước tăng mạnh hệ số thu hồi (RF 22% → 56%) và kéo dài thời gian ổn định sản lượng.
3. Lớp L3 (k ≈ 400 mD) dẫn nước đi trước (Hình 11) - ứng viên cho xử lý định hướng dòng (conformance control) hoặc đóng mở vỉa chọn lọc để tăng hiệu quả quét.
4. Ở giai đoạn cuối bơm ép (từ ~năm 2038), các giếng khai thác chạy ở giới hạn lỏng 4 × 2500 STB/d; thể tích rút ra ở điều kiện vỉa (dầu Bo ≈ 1,3) lớn hơn 10000 STB/d nước bơm ép (VRR < 1) nên áp suất tụt dưới Pb. Nên tăng lưu lượng bơm ép (VRR ≥ 1) hoặc thêm giếng bơm ép để giữ P > Pb.
5. Cân bằng vật chất (sai số +0.3%) và DCA cho bơm ép nước (sai số -0.1%) khớp tốt với mô phỏng. Với suy giảm tự nhiên, đoạn suy giảm chỉ ~1 năm và tăng tốc (giếng chạm BHP tối thiểu khi áp suất vỉa còn giảm), nên Arps chỉ mang tính tham khảo.
6. Đây là mô hình tổng hợp: cần thay dữ liệu địa chất, PVT, SCAL, lịch sử khai thác thực tế (history matching) trước khi dùng cho đánh giá trữ lượng chính thức theo SPE-PRMS.
