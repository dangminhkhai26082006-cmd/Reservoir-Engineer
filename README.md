# Reservoir Engineer – Mô phỏng vỉa dầu (CMG IMEX / OPM Flow)

Dự án mô phỏng một **vỉa cát kết phân lớp (mô hình tổng hợp)** bằng mô hình black-oil 3 pha, nhằm:

* đánh giá **trữ lượng dầu tại chỗ (OOIP)** bằng phương pháp thể tích, Monte Carlo, mô phỏng số và cân bằng vật chất;
* dự báo **lưu lượng khai thác** dầu/khí/nước, áp suất, độ ngập nước, GOR trong 20 năm;
* xác định **trữ lượng thu hồi và hệ số thu hồi (RF)** cho 2 phương án: *suy giảm tự nhiên* và *bơm ép nước*;
* kiểm chứng bằng **đường cong suy giảm Arps (DCA)**, **Havlena-Odeh** và **xu thế WOR**.

Mô hình được mô tả **một lần** trong `src/reservoir_model.py`. Từ đó sinh ra **deck CMG IMEX** (`cmg/*.dat`)
và **deck tương đương định dạng ECLIPSE** (`opm/*.DATA`) chạy bằng **OPM Flow** – bộ mô phỏng black-oil
mã nguồn mở cùng loại với IMEX/ECLIPSE. Toàn bộ kết quả trong `results/` được tính bằng OPM Flow.

> CMG là phần mềm thương mại (Windows + license) nên **không chạy được trong môi trường đám mây này**.
> Deck `cmg/*.dat` đã sinh sẵn để bạn chạy trên máy có CMG; nó chưa được chạy thử bằng IMEX.
> Nếu Builder/IMEX báo lỗi cú pháp, hãy sửa trong `src/build_decks.py` rồi sinh lại.

## Kết quả chính

| Chỉ tiêu | Suy giảm tự nhiên | Bơm ép nước |
|---|---:|---:|
| OOIP, MMSTB (triệu m³) | 44,53 (7,08) | 44,53 (7,08) |
| Thời gian ổn định 6 000 STB/d | 3,9 năm | 6,5 năm |
| Dầu thu hồi Np sau 20 năm, MMSTB (triệu m³) | **9,82** (1,56) | **24,78** (3,94) |
| Hệ số thu hồi RF | **22,1 %** | **55,6 %** |
| Ngừng khai thác (giới hạn kinh tế) | năm 5,5 | > 20 năm |

OOIP kiểm chứng: thể tích theo ô lưới 44,47 · công thức 7758 44,47 · cân bằng vật chất 44,65 ·
Monte Carlo P90/P50/P10 = 38,3 / 42,7 / 47,1 MMSTB.

Chi tiết, bảng sản lượng theo năm và 12 hình: **[results/REPORT.md](results/REPORT.md)**.

![Lưu lượng khai thác](results/figures/fig03_field_rates.png)
![Áp suất, WCT, GOR, RF](results/figures/fig04_pressure_wct_gor_rf.png)

## Cấu trúc thư mục

```
src/
  reservoir_model.py   # TOÀN BỘ thông số: lưới, độ rỗng/độ thấm, PVT, SCAL, giếng, lịch khai thác
  build_decks.py       # sinh cmg/*.dat (CMG IMEX) và opm/*.DATA (OPM Flow)
  run_simulation.py    # chạy OPM Flow, kết quả vào results/opm/<CASE>/
  analysis.py          # trữ lượng, DCA, MBE, biểu đồ, CSV, results/REPORT.md
cmg/
  BASE_DEPLETION.dat   # IMEX: khai thác suy giảm tự nhiên
  WATERFLOOD.dat       # IMEX: bơm ép nước mô hình 5 điểm ngược từ 2028-01-01
  include/             # por.inc, permi.inc
opm/                   # deck ECLIPSE tương đương + include (PVT, SCAL, PORO, PERMX)
results/
  REPORT.md            # báo cáo (tiếng Việt)
  summary.json         # toàn bộ số liệu tổng hợp
  field_monthly_*.csv  # số liệu toàn mỏ theo tháng
  well_monthly_*.csv   # số liệu từng giếng theo tháng
  annual_*.csv         # bảng sản lượng theo năm
  figures/             # hình
  opm/<CASE>/          # file kết quả gốc (EGRID, INIT, UNRST, SMSPEC/UNSMRY, PRT) – mở được bằng ResInsight
```

## Chạy trên CMG (Windows)

1. Mở **CMG Launcher**, kéo thả `cmg/WATERFLOOD.dat` (hoặc `BASE_DEPLETION.dat`) vào cửa sổ dự án.
   Giữ nguyên thư mục `cmg/include/` cạnh file `.dat` (deck dùng `*INCLUDE 'include/...'`).
2. Chuột phải → **Run with IMEX** (hoặc mở bằng **Builder** để kiểm tra deck rồi Validate/Run).
3. Xem kết quả `.sr3` bằng **Results** (Graph: Oil Rate SC, Water Cut SC, Ave Pres POVO, Cumulative Oil SC…;
   3D: Pressure, Oil/Water/Gas Saturation).
4. So sánh với `results/field_monthly_*.csv` (cùng thông số mô hình, đơn vị FIELD).

## Chạy lại bằng Python + OPM Flow (Linux / WSL)

```bash
pip install -r requirements.txt
```

```bash
cd src && python build_decks.py && python run_simulation.py && python analysis.py
```

Mỗi case chạy khoảng 7 giây. Muốn thay đổi mô hình (lưới, PVT, độ thấm, vị trí/lưu lượng giếng,
thời điểm bơm ép, giới hạn kinh tế…) chỉ cần sửa `src/reservoir_model.py` rồi chạy lại 3 lệnh trên –
cả deck CMG và deck OPM được sinh lại đồng bộ.

## Mô hình tóm tắt

* Lưới 21×21×5 (ΔX = ΔY = 200 ft), diện tích 405 acre, nóc vỉa 8 000 ft, dày 120 ft, 5 lớp
  (k trung bình hình học 150 / 60 / 400 / 15 / 220 mD, phân bố log-normal có tương quan), kv/kh = 0,1.
* Pi = 4 000 psia, Pb = 2 500 psia, dầu 35°API, Rsi ≈ 581 scf/STB, Boi ≈ 1,31 rb/STB, T = 200°F.
* PVT theo Standing / Beggs-Robinson / Hall-Yarborough / Lee; độ thấm pha Corey, mô hình 3 pha Stone II.
* 4 giếng khai thác ở góc (1 500 STB/d dầu, ≤ 2 500 STB/d lỏng, BHP ≥ 1 000 psia), 1 giếng bơm ép ở tâm
  (10 000 STB/d, BHP ≤ 5 000 psia). Đóng giếng khi Qo < 100 STB/d hoặc WCT > 95 %.

Đây là mô hình tổng hợp để học tập/nghiên cứu. Khi có dữ liệu thật (bản đồ cấu tạo, log, PVT, SCAL,
lịch sử khai thác), thay vào `src/reservoir_model.py` và tiến hành history matching trước khi dùng
cho đánh giá trữ lượng chính thức.
