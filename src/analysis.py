"""
Post-processing of the OPM Flow results.

  * In-place volumes: grid-cell volumetrics, the 7758 formula, Monte Carlo P90/P50/P10
  * Production performance (rates, cumulatives, pressure, water cut, GOR, RF)
  * Reserves at the economic limit / end of the 20-year period
  * Arps decline-curve analysis, Havlena-Odeh material balance, WOR-vs-Np trend
  * Property / saturation / pressure maps and a cross-section
  * CSV tables, results/summary.json and results/REPORT.md (Vietnamese)

Usage:  python src/analysis.py
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from opm.io.ecl import EclFile, ERst, ESmry
from scipy.optimize import curve_fit

import reservoir_model as m

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FIG = RES / "figures"
CASES = [c.name for c in m.CASES]
STB_M3 = 0.158987
MSCF_M3 = 28.3168
Q_EL_FIELD = m.ECON_MIN_ORAT * len(m.PRODUCERS)   # STB/d field economic rate

# ---------------------------------------------------------------- style
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3de"
COL = {"BASE_DEPLETION": "#2a78d6", "WATERFLOOD": "#eb6834"}
LBL = {"BASE_DEPLETION": "Suy giảm tự nhiên", "WATERFLOOD": "Bơm ép nước"}
S1, S2 = "#2a78d6", "#eb6834"
BLUES = LinearSegmentedColormap.from_list(
    "blues", ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"])
ORANGES = LinearSegmentedColormap.from_list(
    "oranges", ["#fde6db", "#f7b899", "#f08a5f", "#eb6834", "#c24e1f", "#8a3412"])


def setup_style():
    plt.rcParams.update({
        "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
        "axes.edgecolor": GRID, "axes.labelcolor": INK2, "text.color": INK,
        "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "lines.linewidth": 2.0, "font.size": 9.5,
        "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 150,
    })


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)
    return f"figures/{name}"


# ---------------------------------------------------------------- data
def load_summary(case: str) -> pd.DataFrame:
    s = ESmry(str(RES / "opm" / case / f"{case}.SMSPEC"))
    days = np.asarray(s["TIME"], dtype=float)
    data = {"days": days}
    for k in s.keys():
        if k not in ("TIME", "YEARS", "DAY", "MONTH", "YEAR", "TIMESTEP", "ELAPSED"):
            data[k] = np.asarray(s[k], dtype=float)
    df = pd.DataFrame(data)
    df["years"] = df["days"] / 365.25
    df["date"] = pd.Timestamp(m.START) + pd.to_timedelta(df["days"], unit="D")
    return df


def at_report_dates(df: pd.DataFrame) -> pd.DataFrame:
    rd = np.array([(d - m.START).days for d in m.report_dates()], dtype=float)
    idx = [int(np.argmin(np.abs(df["days"].values - x))) for x in rd]
    return df.iloc[idx].reset_index(drop=True)


def restart(case):
    return ERst(str(RES / "opm" / case / f"{case}.UNRST"))


def grid3d(a):
    return np.asarray(a, dtype=float).reshape(m.NZ, m.NY, m.NX)


# ---------------------------------------------------------------- PVT helpers (table-consistent)
PVT = m.pvt_table()


def sat_props(p):
    """Rs (scf/STB), Bo (rb/STB), Bg (rb/scf) interpolated in the simulator's tables."""
    p = np.asarray(p, dtype=float)
    ps = np.minimum(p, m.P_BUBBLE)
    rs = np.interp(ps, PVT["p"], PVT["rs"])
    bob = np.interp(ps, PVT["p"], PVT["bo"])
    bo = bob * (1.0 - m.CO * np.maximum(p - m.P_BUBBLE, 0.0))
    bg = 1.0 / np.interp(p, PVT["p"], 1.0 / PVT["bg"])
    return rs, bo, bg


# ================================================================ 1. In-place volumes
def volumetrics():
    init = EclFile(str(RES / "opm" / CASES[0] / f"{CASES[0]}.INIT"))
    porv = np.asarray(init["PORV"], dtype=float)                 # rb
    poro = np.asarray(init["PORO"], dtype=float)
    r = restart(CASES[0])
    p0 = np.asarray(r["PRESSURE", 0], dtype=float)
    sw0 = np.asarray(r["SWAT", 0], dtype=float)
    sg0 = np.asarray(r["SGAS", 0], dtype=float)
    rs0 = np.asarray(r["RS", 0], dtype=float) * 1000.0             # scf/STB
    bo0 = m.oil_props(p0)[0]
    so0 = 1 - sw0 - sg0
    stoiip_cells = porv * so0 / bo0
    bulk = m.cell_bulk_volume().ravel()

    area_ac = m.NX * m.DX * m.NY * m.DY / 43560.0
    h = m.DZ.sum()
    phi = float((poro * bulk).sum() / bulk.sum())
    sw = float((sw0 * porv).sum() / porv.sum())
    p_avg = float((p0 * porv * so0).sum() / (porv * so0).sum())
    boi = float(m.oil_props(p_avg)[0])
    n_7758 = 7758.0 * area_ac * h * phi * (1 - sw) / boi

    return {
        "area_acres": area_ac, "h_ft": h, "phi_avg": phi, "swi": sw, "p_init_avg": p_avg,
        "boi": boi, "rsi": float(rs0.mean()), "pore_volume_rb": float(porv.sum()),
        "ooip_grid_stb": float(stoiip_cells.sum()), "ooip_7758_stb": n_7758,
        "sol_gas_grid_mscf": float((stoiip_cells * rs0).sum() / 1000.0),
        "ooip_by_layer_stb": [float(x) for x in grid3d(stoiip_cells).sum(axis=(1, 2))],
    }


def monte_carlo(vol, n=50_000, seed=42):
    rng = np.random.default_rng(seed)
    a, h, phi, boi = vol["area_acres"], vol["h_ft"], vol["phi_avg"], vol["boi"]
    s = {
        "A (acre)": rng.triangular(0.85 * a, a, 1.10 * a, n),
        "h (ft)": rng.triangular(0.90 * h, h, 1.10 * h, n),
        "phi": rng.triangular(phi - 0.02, phi, phi + 0.015, n),
        "Sw": rng.triangular(0.18, 0.20, 0.25, n),
        "Boi": rng.triangular(boi - 0.02, boi, boi + 0.03, n),
    }
    ooip = 7758.0 * s["A (acre)"] * s["h (ft)"] * s["phi"] * (1 - s["Sw"]) / s["Boi"]
    p90, p50, p10 = np.percentile(ooip, [10, 50, 90])
    ranges = {k: (float(v.min()), float(np.median(v)), float(v.max())) for k, v in s.items()}
    return ooip, {"P90": float(p90), "P50": float(p50), "P10": float(p10),
                  "mean": float(ooip.mean()), "inputs": ranges, "n": n}


# ================================================================ 2. KPIs
def kpis(case, df):
    n0 = df["FOIP"].iloc[0] + df["FOPT"].iloc[0]
    g0 = df["FGIP"].iloc[0] + df["FGPT"].iloc[0]
    producing = df["FOPR"] > 1.0
    t_last = float(df.loc[producing, "years"].iloc[-1])
    plateau = df["FOPR"] >= 0.98 * m.PROD_ORAT * len(m.PRODUCERS)
    t_plateau = float(df.loc[plateau, "years"].iloc[-1]) if plateau.any() else 0.0
    wct = df["FWCT"].values
    bt = df.loc[wct > 0.01, "years"]
    end = df.iloc[-1]
    return {
        "case": case, "ooip_sim_stb": float(n0), "sol_gas_sim_mscf": float(g0),
        "plateau_years": t_plateau, "last_production_years": t_last,
        "abandoned_before_end": bool(not producing.iloc[-1]),
        "water_breakthrough_years": float(bt.iloc[0]) if len(bt) else None,
        "np_stb": float(end["FOPT"]), "gp_mscf": float(end["FGPT"]),
        "wp_stb": float(end["FWPT"]), "wi_stb": float(end["FWIT"]),
        "rf": float(end["FOPT"] / n0), "gas_rf": float(end["FGPT"] / g0),
        "remaining_oil_stb": float(end["FOIP"]),
        "p_final_psia": float(df.loc[producing, "FPR"].iloc[-1]),
        "p_min_psia": float(df.loc[producing, "FPR"].min()),
        "wct_final": float(df.loc[producing, "FWCT"].iloc[-1]),
        "gor_max_mscf_stb": float(df["FGOR"].max()),
        "np_by_well_stb": {w.name: float(end[f"WOPT:{w.name}"]) for w in m.PRODUCERS},
    }


def annual_table(df):
    rows = []
    days = df["days"].values
    prev = {"FOPT": 0.0, "FWPT": 0.0, "FGPT": 0.0, "FWIT": 0.0, "d": 0.0}
    n0 = df["FOIP"].iloc[0] + df["FOPT"].iloc[0]
    for k in range(1, m.YEARS + 1):
        d = (date(m.START.year + k, m.START.month, m.START.day) - m.START).days
        i = int(np.argmin(np.abs(days - d)))
        r = df.iloc[i]
        dt = r["days"] - prev["d"]
        do, dw_, dg = r["FOPT"] - prev["FOPT"], r["FWPT"] - prev["FWPT"], r["FGPT"] - prev["FGPT"]
        rows.append({
            "Năm": str(m.START.year + k - 1),
            "Qo (STB/d)": do / dt,
            "Qw (STB/d)": dw_ / dt,
            "Qg (Mscf/d)": dg / dt,
            "Qwi (STB/d)": (r["FWIT"] - prev["FWIT"]) / dt,
            "P cuối năm (psia)": r["FPR"],
            "WCT": dw_ / (do + dw_) if do + dw_ > 0 else 0.0,
            "GOR (scf/STB)": 1000 * dg / do if do > 0 else 0.0,
            "Np (MMSTB)": r["FOPT"] / 1e6, "RF (%)": 100 * r["FOPT"] / n0,
        })
        prev = {"FOPT": r["FOPT"], "FWPT": r["FWPT"], "FGPT": r["FGPT"], "FWIT": r["FWIT"],
                "d": r["days"]}
    return pd.DataFrame(rows)


# ================================================================ 3. Decline-curve analysis
def arps_q(t, qi, di, b):
    return qi / (1.0 + b * di * t) ** (1.0 / b)


def arps_cum(t, qi, di, b):
    return qi / ((1.0 - b) * di) * (1.0 - (1.0 + b * di * t) ** (1.0 - 1.0 / b))


def fit_arps(t, q):
    def lnq(tt, qi, di, b):
        return np.log(arps_q(tt, qi, di, b))
    p, _ = curve_fit(lnq, t, np.log(q), p0=[q[0], 1e-3, 0.5],
                     bounds=([0.5 * q[0], 1e-6, 0.001], [2.0 * q[0], 0.1, 0.99]), maxfev=20000)
    return p


def dca(case, mdf):
    """Arps DCA on monthly field oil rate. Returns results + plotting data."""
    q = mdf["FOPR"].values
    t = mdf["days"].values
    plateau_q = m.PROD_ORAT * len(m.PRODUCERS)
    i0 = int(np.argmax(q < 0.97 * plateau_q))          # first month below plateau
    if case == "WATERFLOOD":
        # hind-cast test: fit 'history' = first 6.5 years of decline, forecast the rest
        t_hist_end = t[i0] + 6.5 * 365.25
    else:
        t_hist_end = t[-1]
    valid = (np.arange(len(q)) >= i0) & (q > Q_EL_FIELD)
    hist = valid & (t <= t_hist_end)
    tt, qq = t[hist] - t[i0], q[hist]
    qi, di, b = fit_arps(tt, qq)
    np0 = mdf["FOPT"].values[i0]
    # EUR to field economic limit q_el
    t_el = ((qi / Q_EL_FIELD) ** b - 1.0) / (b * di)
    eur = np0 + arps_cum(t_el, qi, di, b)
    out = {"qi_stb_d": float(qi), "di_per_year": float(di * 365.25), "b": float(b),
           "decline_start_years": float(t[i0] / 365.25),
           "fit_window_years": [float(t[hist][0] / 365.25), float(t[hist][-1] / 365.25)],
           "t_econ_limit_years": float((t[i0] + t_el) / 365.25),
           "eur_dca_stb": float(eur)}
    if case == "WATERFLOOD":
        t_end = t[-1] - t[i0]
        out["np_end_dca_stb"] = float(np0 + arps_cum(t_end, qi, di, b))
        out["np_end_sim_stb"] = float(mdf["FOPT"].values[-1])
    else:
        out["eur_sim_stb"] = float(mdf["FOPT"].values[-1])
    return out, (t, q, i0, hist, (qi, di, b))


# ================================================================ 4. Material balance & WOR
def havlena_odeh(df, vol):
    d = df[(df["FOPR"] > 1.0) & (df["days"] > 60)]
    p = d["FPR"].values
    pi = vol["p_init_avg"]
    rsi, boi, _ = sat_props(pi)
    rs, bo, bg = sat_props(p)
    np_, gp, wp = d["FOPT"].values, d["FGPT"].values * 1000.0, d["FWPT"].values
    rp = gp / np_
    bt = np.where(p < m.P_BUBBLE, bo + (rsi - rs) * bg, bo)
    bti = boi
    F = np_ * (bt + np.where(p < m.P_BUBBLE, (rp - rsi) * bg, 0.0)) + wp * m.BW_REF
    swi = vol["swi"]
    efw = boi * (m.CW * swi + m.CR) / (1 - swi) * (pi - p)
    et = (bt - bti) + efw
    n_mbe = float((F * et).sum() / (et ** 2).sum())
    return n_mbe, F, et, p


def wor_trend(df):
    d = df[(df["FOPR"] > 1.0)]
    wor = d["FWPR"].values / d["FOPR"].values
    npx = d["FOPT"].values
    sel = d["FWCT"].values >= 0.80          # latest straight-line portion
    a, c = np.polyfit(npx[sel], np.log(wor[sel]), 1)
    wor_lim = m.ECON_MAX_WCT / (1 - m.ECON_MAX_WCT)
    np_lim = (np.log(wor_lim) - c) / a
    return {"slope": float(a), "intercept": float(c), "wor_limit": float(wor_lim),
            "np_at_wct_limit_stb": float(np_lim),
            "fit_np_range_stb": [float(npx[sel].min()), float(npx[sel].max())],
            "wct_last": float(d["FWCT"].values[-1]), "np_last_stb": float(npx[-1])}, (npx, wor, sel)


# ================================================================ 5. Figures
def fig_static():
    poro, perm = m.generate_properties()
    fig, axs = plt.subplots(2, m.NZ, figsize=(13, 5.6), constrained_layout=True)
    for k in range(m.NZ):
        ax = axs[0, k]
        im1 = ax.imshow(perm[k], cmap=BLUES, norm=LogNorm(5, 2000), origin="upper",
                        extent=[0.5, m.NX + 0.5, m.NY + 0.5, 0.5])
        ax.set_title(f"{m.LAYER_NAMES[k]}  (kx)", fontsize=9)
        ax2 = axs[1, k]
        im2 = ax2.imshow(poro[k], cmap=BLUES, vmin=0.08, vmax=0.30, origin="upper",
                         extent=[0.5, m.NX + 0.5, m.NY + 0.5, 0.5])
        ax2.set_title(f"{m.LAYER_NAMES[k]}  (φ)", fontsize=9)
        for a in (ax, ax2):
            a.grid(False)
            a.set_xticks([1, 11, 21]); a.set_yticks([1, 11, 21])
            mark_wells(a)
    fig.colorbar(im1, ax=axs[0, :], shrink=0.85, label="Độ thấm kx (mD, thang log)")
    fig.colorbar(im2, ax=axs[1, :], shrink=0.85, label="Độ rỗng (-)")
    fig.suptitle("Hình 1 - Phân bố độ thấm và độ rỗng theo lớp (lưới 21×21×5)",
                 x=0.01, ha="left", fontweight="bold")
    return save(fig, "fig01_static_properties.png")


def mark_wells(ax, inj=True, color=INK):
    for w in m.PRODUCERS:
        ax.plot(w.i, w.j, "o", ms=6, mfc="white", mec=color, mew=1.5)
        ax.annotate(w.name, (w.i, w.j), xytext=(4, 4), textcoords="offset points",
                    fontsize=7.5, color=color)
    if inj:
        for w in m.INJECTORS:
            ax.plot(w.i, w.j, "v", ms=7, mfc=color, mec="white", mew=1.0)
            ax.annotate(w.name, (w.i, w.j), xytext=(4, 4), textcoords="offset points",
                        fontsize=7.5, color=color)


def fig_pvt_scal():
    t = PVT
    p_fine = np.linspace(14.7, 5000, 300)
    bo = m.oil_props(p_fine)[0]
    rs = m.oil_props(p_fine)[1]
    mu = m.oil_props(p_fine)[2]
    fig, axs = plt.subplots(2, 3, figsize=(12.5, 6.4), constrained_layout=True)
    for ax, y, ttl, yl in [(axs[0, 0], bo, "Hệ số thể tích dầu Bo", "rb/STB"),
                           (axs[0, 1], rs, "Tỷ số khí hòa tan Rs", "scf/STB"),
                           (axs[0, 2], mu, "Độ nhớt dầu μo", "cp")]:
        ax.plot(p_fine, y, color=S1)
        ax.axvline(m.P_BUBBLE, color=INK2, lw=1, ls="--")
        ax.annotate(f"Pb = {m.P_BUBBLE:.0f} psia", (m.P_BUBBLE, ax.get_ylim()[1]),
                    xytext=(4, -12), textcoords="offset points", fontsize=8, color=INK2)
        ax.set_title(ttl); ax.set_xlabel("Áp suất (psia)"); ax.set_ylabel(yl)
    ax = axs[1, 0]
    ax.plot(t["p"][1:], t["bg"][1:] * 1000, color=S1, marker="o", ms=4)
    ax.set_yscale("log"); ax.set_title("Hệ số thể tích khí Bg")
    ax.set_xlabel("Áp suất (psia)"); ax.set_ylabel("rb/Mscf (log)")
    sw, krw, krow = m.swof_table()
    ax = axs[1, 1]
    ax.plot(sw, krw, color=S1, label="krw"); ax.plot(sw, krow, color=S2, label="krow")
    ax.text(0.68, 0.30, "krw", color=INK, fontsize=8.5); ax.text(0.24, 0.72, "krow", color=INK, fontsize=8.5)
    ax.set_title("Độ thấm pha nước - dầu"); ax.set_xlabel("Sw"); ax.set_ylabel("kr")
    ax.legend(loc="upper center")
    sg, krg, krog = m.sgof_table()
    ax = axs[1, 2]
    ax.plot(sg, krg, color=S1, label="krg"); ax.plot(sg, krog, color=S2, label="krog")
    ax.text(0.62, 0.50, "krg", color=INK, fontsize=8.5); ax.text(0.08, 0.72, "krog", color=INK, fontsize=8.5)
    ax.set_title("Độ thấm pha khí - dầu (tại Swc)"); ax.set_xlabel("Sg"); ax.set_ylabel("kr")
    ax.legend(loc="upper center")
    fig.suptitle(f"Hình 2 - Tính chất chất lưu (dầu {m.API:.0f}°API, γg = {m.GAS_GRAVITY}, "
                 f"T = {m.T_RES:.0f}°F) và độ thấm pha (Corey)", x=0.01, ha="left", fontweight="bold")
    return save(fig, "fig02_pvt_relperm.png")


def case_lines(ax, dfs, col, scale=1.0, producing_only=False):
    for case, df in dfs.items():
        y = df[col] * scale
        if producing_only:   # ratios are undefined once the field is shut in
            y = y.where(df["FOPR"] > 1.0)
        ax.plot(df["years"], y, color=COL[case], label=LBL[case])
    ax.set_xlim(0, m.YEARS)
    ax.set_xlabel("Thời gian (năm)")


def fig_field_rates(dfs):
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.2), constrained_layout=True)
    specs = [(axs[0, 0], "FOPR", 1, "Lưu lượng khai thác dầu", "STB/d"),
             (axs[0, 1], "FWPR", 1, "Lưu lượng khai thác nước", "STB/d"),
             (axs[1, 0], "FGPR", 1, "Lưu lượng khai thác khí", "Mscf/d"),
             (axs[1, 1], "FWIR", 1, "Lưu lượng bơm ép nước", "STB/d")]
    for ax, col, sc, ttl, unit in specs:
        case_lines(ax, dfs, col, sc)
        ax.set_title(ttl); ax.set_ylabel(unit); ax.set_ylim(bottom=0)
    axs[0, 0].legend(loc="upper right")
    fig.suptitle("Hình 3 - Lưu lượng khai thác toàn mỏ (OPM Flow)", x=0.01, ha="left",
                 fontweight="bold")
    return save(fig, "fig03_field_rates.png")


def fig_pressure_etc(dfs):
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.2), constrained_layout=True)
    case_lines(axs[0, 0], dfs, "FPR")
    axs[0, 0].axhline(m.P_BUBBLE, color=INK2, lw=1, ls="--")
    axs[0, 0].annotate("Áp suất bão hòa Pb", (13.0, m.P_BUBBLE), xytext=(0, 4),
                       textcoords="offset points", fontsize=8, color=INK2)
    axs[0, 0].set_title("Áp suất vỉa trung bình (FPR)"); axs[0, 0].set_ylabel("psia")
    case_lines(axs[0, 1], dfs, "FWCT", 100, producing_only=True)
    axs[0, 1].set_title("Độ ngập nước (water cut)"); axs[0, 1].set_ylabel("%")
    case_lines(axs[1, 0], dfs, "FGOR", 1000, producing_only=True)
    axs[1, 0].set_title("Tỷ số khí - dầu GOR"); axs[1, 0].set_ylabel("scf/STB")
    for case, df in dfs.items():
        n0 = df["FOIP"].iloc[0] + df["FOPT"].iloc[0]
        axs[1, 1].plot(df["years"], 100 * df["FOPT"] / n0, color=COL[case], label=LBL[case])
        axs[1, 1].annotate(f"{100 * df['FOPT'].iloc[-1] / n0:.1f}%",
                           (df["years"].iloc[-1], 100 * df["FOPT"].iloc[-1] / n0),
                           xytext=(-34, 6), textcoords="offset points", fontsize=8.5, color=INK)
    axs[1, 1].set_xlim(0, m.YEARS); axs[1, 1].set_xlabel("Thời gian (năm)")
    axs[1, 1].set_title("Hệ số thu hồi dầu RF = Np / OOIP"); axs[1, 1].set_ylabel("%")
    axs[0, 0].legend(loc="upper right")
    fig.suptitle("Hình 4 - Áp suất, độ ngập nước, GOR và hệ số thu hồi", x=0.01, ha="left",
                 fontweight="bold")
    return save(fig, "fig04_pressure_wct_gor_rf.png")


def fig_wells(dfs):
    fig, axs = plt.subplots(2, 2, figsize=(12, 7), sharex=True, sharey=True,
                            constrained_layout=True)
    for ax, w in zip(axs.ravel(), m.PRODUCERS):
        for case, df in dfs.items():
            ax.plot(df["years"], df[f"WOPR:{w.name}"], color=COL[case], label=LBL[case])
        ax.set_title(f"Giếng {w.name}  (ô I={w.i}, J={w.j})")
        ax.set_ylabel("Qo (STB/d)"); ax.set_xlim(0, m.YEARS); ax.set_ylim(bottom=0)
    for ax in axs[1]:
        ax.set_xlabel("Thời gian (năm)")
    axs[0, 0].legend(loc="upper right")
    fig.suptitle("Hình 5 - Lưu lượng dầu từng giếng khai thác", x=0.01, ha="left",
                 fontweight="bold")
    return save(fig, "fig05_well_oil_rates.png")


def fig_mc(ooip, mc, vol):
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.4), constrained_layout=True)
    x = ooip / 1e6
    axs[0].hist(x, bins=60, color=S1, edgecolor=SURF, linewidth=0.6)
    axs[0].set_title("Phân bố OOIP (Monte Carlo, 50 000 lần thử)")
    axs[0].set_xlabel("OOIP (MMSTB)"); axs[0].set_ylabel("Số lần")
    xs = np.sort(x); ex = 1 - np.arange(1, len(xs) + 1) / len(xs)
    axs[1].plot(xs, 100 * ex, color=S1)
    for key, pct in (("P90", 90), ("P50", 50), ("P10", 10)):
        v = mc[key] / 1e6
        axs[1].plot(v, pct, "o", ms=8, color=S1, mec=SURF, mew=2)
        axs[1].annotate(f"{key} = {v:.1f}", (v, pct), xytext=(8, 2), textcoords="offset points",
                        fontsize=9, color=INK)
        axs[0].axvline(v, color=INK2, lw=1, ls="--")
    axs[1].axvline(vol["ooip_grid_stb"] / 1e6, color=INK2, lw=1, ls=":")
    axs[1].annotate("Mô hình lưới", (vol["ooip_grid_stb"] / 1e6, 75), xytext=(4, 0),
                    textcoords="offset points", fontsize=8, color=INK2)
    axs[1].set_title("Đường cong xác suất vượt"); axs[1].set_xlabel("OOIP (MMSTB)")
    axs[1].set_ylabel("Xác suất ≥ giá trị (%)")
    fig.suptitle("Hình 6 - Trữ lượng dầu tại chỗ theo phương pháp thể tích (xác suất)",
                 x=0.01, ha="left", fontweight="bold")
    return save(fig, "fig06_volumetric_montecarlo.png")


def fig_dca(dca_res):
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6), constrained_layout=True)
    for ax, (case, (res, (t, q, i0, hist, prm))) in zip(axs, dca_res.items()):
        yrs = t / 365.25
        ax.semilogy(yrs[q > 1], q[q > 1], color=COL[case], label="Mô phỏng (OPM Flow)")
        tf = np.linspace(0, (res["t_econ_limit_years"] - yrs[i0]) * 365.25, 300)
        ax.semilogy(yrs[i0] + tf / 365.25, arps_q(tf, *prm), color=INK2, ls="--",
                    label=f"Arps: b ≈ {prm[2]:.2f}, Di = {prm[1] * 365.25:.2f}/năm")
        lo, hi = res["fit_window_years"]
        ax.axvspan(lo, hi, color=GRID, alpha=0.6, lw=0)
        ax.annotate("cửa sổ khớp", (lo, 7600), xytext=(3, 0),
                    textcoords="offset points", fontsize=8, color=INK2)
        ax.axhline(Q_EL_FIELD, color=INK2, lw=1, ls=":")
        ax.annotate(f"giới hạn kinh tế {Q_EL_FIELD:.0f} STB/d", (0.2, Q_EL_FIELD),
                    xytext=(0, -11), textcoords="offset points", fontsize=8, color=INK2)
        ax.set_ylim(150, 10000)
        ax.set_xlim(0, max(m.YEARS, res["t_econ_limit_years"] + 0.5) if case == "WATERFLOOD" else 8)
        ax.set_title(f"{LBL[case]}"); ax.set_xlabel("Thời gian (năm)"); ax.set_ylabel("Qo (STB/d, log)")
        ax.legend(loc="lower left")
    fig.suptitle("Hình 7 - Phân tích đường cong suy giảm Arps (lưu lượng dầu toàn mỏ)",
                 x=0.01, ha="left", fontweight="bold")
    return save(fig, "fig07_decline_curve.png")


def fig_mbe_wor(mbe, wor):
    n_mbe, F, et, p = mbe
    wres, (npx, worv, sel) = wor
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.6), constrained_layout=True)
    ax = axs[0]
    ax.plot(et, F / 1e6, "o", ms=5, color=COL["BASE_DEPLETION"], mec=SURF, mew=1,
            label="Điểm tính từ dữ liệu khai thác")
    xx = np.linspace(0, et.max() * 1.05, 50)
    ax.plot(xx, n_mbe * xx / 1e6, color=INK2, ls="--", label=f"F = N·Et,  N = {n_mbe / 1e6:.1f} MMSTB")
    ax.set_xlabel("Et = Eo + Efw (rb/STB)"); ax.set_ylabel("F (triệu rb)")
    ax.set_title("Cân bằng vật chất Havlena-Odeh (suy giảm tự nhiên)")
    ax.legend(loc="upper left")
    ax = axs[1]
    ax.semilogy(npx / 1e6, worv, color=COL["WATERFLOOD"], label="Mô phỏng")
    xx = np.linspace(wres["fit_np_range_stb"][0], wres["np_at_wct_limit_stb"], 50)
    ax.semilogy(xx / 1e6, np.exp(wres["slope"] * xx + wres["intercept"]), color=INK2, ls="--",
                label="Xu thế tuyến tính ln(WOR) - Np")
    ax.axhline(wres["wor_limit"], color=INK2, lw=1, ls=":")
    ax.annotate(f"WOR = {wres['wor_limit']:.0f} (WCT 95%)", (10.5, wres["wor_limit"]),
                xytext=(0, 4), textcoords="offset points", fontsize=8, color=INK2)
    ax.set_ylim(0.01, 40); ax.set_xlim(9, 26.5)
    ax.set_xlabel("Np (MMSTB)"); ax.set_ylabel("WOR (log)")
    ax.set_title("Xu thế WOR theo Np (bơm ép nước)")
    ax.legend(loc="lower right")
    fig.suptitle("Hình 8 - Kiểm chứng trữ lượng bằng phương pháp giải tích", x=0.01, ha="left",
                 fontweight="bold")
    return save(fig, "fig08_mbe_wor.png")


def pv_avg_map(arr, porv):
    a = grid3d(arr); w = grid3d(porv)
    return (a * w).sum(axis=0) / w.sum(axis=0)


def fig_maps(case, var, years, cmap, vmin, vmax, title, cbar, name, inj=True):
    r = restart(case)
    porv = np.asarray(EclFile(str(RES / "opm" / case / f"{case}.INIT"))["PORV"], dtype=float)
    fig, axs = plt.subplots(1, len(years), figsize=(3.1 * len(years) + 1, 3.6),
                            constrained_layout=True)
    for ax, y in zip(axs, years):
        a = pv_avg_map(r[var, 12 * y], porv)
        im = ax.imshow(a, cmap=cmap, vmin=vmin, vmax=vmax, origin="upper",
                       extent=[0.5, m.NX + 0.5, m.NY + 0.5, 0.5])
        ax.set_title(f"Năm {y} ({m.START.year + y}-01)", fontsize=9.5)
        ax.grid(False); ax.set_xticks([1, 11, 21]); ax.set_yticks([1, 11, 21])
        mark_wells(ax, inj=inj)
    fig.colorbar(im, ax=axs, shrink=0.9, label=cbar)
    fig.suptitle(title, x=0.01, ha="left", fontweight="bold")
    return save(fig, name)


def fig_xsection(case="WATERFLOOD", years=(3, 6, 10, 20)):
    r = restart(case)
    diag = [(i, i) for i in range(m.NX)]
    tops = m.TOP_DEPTH + np.concatenate([[0.0], np.cumsum(m.DZ)])
    xedges = np.arange(m.NX + 1) * np.hypot(m.DX, m.DY)
    fig, axs = plt.subplots(len(years), 1, figsize=(11, 1.9 * len(years) + 0.8), sharex=True,
                            constrained_layout=True)
    for ax, y in zip(axs, years):
        sw = grid3d(r["SWAT", 12 * y])
        sec = np.array([[sw[k, j, i] for (i, j) in diag] for k in range(m.NZ)])
        im = ax.pcolormesh(xedges, tops, sec, cmap=BLUES, vmin=0.2, vmax=0.75)
        ax.invert_yaxis(); ax.grid(False)
        ax.set_ylabel("Độ sâu (ft)")
        ax.set_title(f"Năm {y}", fontsize=9.5)
        for w in (m.PRODUCERS[0], m.INJECTORS[0], m.PRODUCERS[3]):
            x = (w.i - 0.5) * np.hypot(m.DX, m.DY)
            ax.axvline(x, color=INK, lw=1)
            ax.annotate(w.name, (x, tops[0]), xytext=(3, 8), textcoords="offset points",
                        fontsize=8, color=INK)
    axs[-1].set_xlabel("Khoảng cách theo đường chéo P1 → I1 → P4 (ft)")
    fig.colorbar(im, ax=axs, shrink=0.8, label="Độ bão hòa nước Sw")
    fig.suptitle("Hình 11 - Mặt cắt độ bão hòa nước qua P1-I1-P4 (bơm ép nước): nước đi "
                 "trước theo lớp L3 độ thấm cao", x=0.01, ha="left", fontweight="bold")
    return save(fig, "fig11_cross_section_sw.png")


# ================================================================ 6. Report
def fmt(x, nd=2):
    return f"{x:,.{nd}f}"


def md_table(df: pd.DataFrame, floatfmt=None):
    floatfmt = floatfmt or {}
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---:" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append(f"{v:,.{floatfmt.get(c, 0)}f}")
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def write_report(vol, mc, k, dres, mbe_n, wres, figs, annual):
    kd, kw = k["BASE_DEPLETION"], k["WATERFLOOD"]
    dd, dw = dres["BASE_DEPLETION"], dres["WATERFLOOD"]
    n = kd["ooip_sim_stb"]

    def mm(x):
        return f"{x / 1e6:,.2f}"

    def mm3(x):
        return f"{x * STB_M3 / 1e6:,.2f}"

    lines = [
        "# Báo cáo mô phỏng vỉa - Vỉa cát kết phân lớp (mô hình tổng hợp)",
        "",
        f"*Sinh tự động bởi `src/analysis.py`. Bộ mô phỏng: OPM Flow 2026.04 (black-oil, ẩn hoàn toàn). "
        f"Deck CMG IMEX tương đương nằm trong `cmg/`.*",
        "",
        "## 1. Tóm tắt",
        "",
        "| Chỉ tiêu | Suy giảm tự nhiên | Bơm ép nước |",
        "|---|---:|---:|",
        f"| OOIP (mô phỏng), MMSTB | {mm(n)} | {mm(kw['ooip_sim_stb'])} |",
        f"| Thời gian giữ ổn định 6 000 STB/d, năm | {kd['plateau_years']:.1f} | {kw['plateau_years']:.1f} |",
        f"| Thời điểm ngừng khai thác, năm | {_stop(kd)} | {_stop(kw)} |",
        f"| Dầu thu hồi Np (trữ lượng thu hồi), MMSTB | **{mm(kd['np_stb'])}** | **{mm(kw['np_stb'])}** |",
        f"| Np, triệu m³ | {mm3(kd['np_stb'])} | {mm3(kw['np_stb'])} |",
        f"| Hệ số thu hồi dầu RF | **{100 * kd['rf']:.1f} %** | **{100 * kw['rf']:.1f} %** |",
        f"| Khí thu hồi Gp, Bscf | {kd['gp_mscf'] / 1e6:,.2f} | {kw['gp_mscf'] / 1e6:,.2f} |",
        f"| Nước khai thác Wp, MMSTB | {mm(kd['wp_stb'])} | {mm(kw['wp_stb'])} |",
        f"| Nước bơm ép Wi, MMSTB | {mm(kd['wi_stb'])} | {mm(kw['wi_stb'])} |",
        f"| Áp suất vỉa cuối, psia | {kd['p_final_psia']:,.0f} | {kw['p_final_psia']:,.0f} |",
        f"| Độ ngập nước cuối | {100 * kd['wct_final']:.1f} % | {100 * kw['wct_final']:.1f} % |",
        f"| GOR lớn nhất, scf/STB | {1000 * kd['gor_max_mscf_stb']:,.0f} | {1000 * kw['gor_max_mscf_stb']:,.0f} |",
        f"| Dầu còn lại trong vỉa, MMSTB | {mm(kd['remaining_oil_stb'])} | {mm(kw['remaining_oil_stb'])} |",
        "",
        f"Bơm ép nước tăng trữ lượng thu hồi thêm **{mm(kw['np_stb'] - kd['np_stb'])} MMSTB** "
        f"(+{100 * (kw['rf'] - kd['rf']):.1f} điểm % RF) so với khai thác suy giảm tự nhiên.",
        "",
        "## 2. Mô hình vỉa",
        "",
        f"* Lưới Cartesian {m.NX}×{m.NY}×{m.NZ} = {m.NCELL} ô, ΔX = ΔY = {m.DX:.0f} ft; "
        f"diện tích {vol['area_acres']:.0f} acre ({vol['area_acres'] * 0.404686:.0f} ha); "
        f"nóc vỉa {m.TOP_DEPTH:.0f} ft; tổng chiều dày {m.DZ.sum():.0f} ft.",
        "* 5 lớp, độ thấm log-normal có tương quan không gian (seed cố định), "
        "kv/kh = 0,1; độ rỗng theo quan hệ φ = 0,05 + 0,03·ln(k).",
        f"* Áp suất ban đầu {m.P_INIT:.0f} psia tại {m.DATUM_DEPTH:.0f} ft, Pb = {m.P_BUBBLE:.0f} psia "
        f"(dầu chưa bão hòa), ranh giới dầu-nước {m.OWC_DEPTH:.0f} ft (dưới đáy vỉa), không có mũ khí.",
        f"* PVT: Standing (Rs, Bo), Beggs-Robinson (μo), Hall-Yarborough (z), Lee-Gonzalez-Eakin (μg). "
        f"Boi = {vol['boi']:.4f} rb/STB, Rsi = {vol['rsi']:.0f} scf/STB.",
        f"* Độ thấm pha Corey: Swc = {m.SWC}, Sorw = {m.SORW}, Sgc = {m.SGC}, Sorg = {m.SORG}; mô hình 3 pha Stone II.",
        f"* Giếng: 4 giếng khai thác ở 4 góc (P1-P4), 1 giếng bơm ép ở tâm (I1, mô hình 5 điểm ngược), "
        f"mở vỉa cả 5 lớp, rw = {m.RW} ft.",
        f"* Điều khiển: Qo ≤ {m.PROD_ORAT:.0f} STB/d/giếng, Qliquid ≤ {m.PROD_LRAT_MAX:.0f} STB/d/giếng, "
        f"BHP ≥ {m.PROD_BHP_MIN:.0f} psia. Bơm ép từ {m.INJ_START.isoformat()}: "
        f"Qwi ≤ {m.INJ_WRAT:.0f} STB/d, BHP ≤ {m.INJ_BHP_MAX:.0f} psia.",
        f"* Giới hạn kinh tế mỗi giếng: Qo < {m.ECON_MIN_ORAT:.0f} STB/d hoặc WCT > {100 * m.ECON_MAX_WCT:.0f}% "
        f"thì đóng giếng. Thời gian dự báo {m.YEARS} năm ({m.START.year}-{m.START.year + m.YEARS}).",
        "",
        f"![]({figs['static']})", "", f"![]({figs['pvt']})", "",
        "## 3. Trữ lượng dầu tại chỗ (OOIP)",
        "",
        "| Phương pháp | OOIP (MMSTB) | OOIP (triệu m³) |",
        "|---|---:|---:|",
        f"| Thể tích theo từng ô lưới (Σ PV·So/Bo) | {mm(vol['ooip_grid_stb'])} | {mm3(vol['ooip_grid_stb'])} |",
        f"| Công thức 7758·A·h·φ·(1-Swi)/Boi | {mm(vol['ooip_7758_stb'])} | {mm3(vol['ooip_7758_stb'])} |",
        f"| Bộ mô phỏng OPM Flow (FOIP ban đầu) | {mm(n)} | {mm3(n)} |",
        f"| Cân bằng vật chất Havlena-Odeh (từ dữ liệu khai thác) | {mm(mbe_n)} | {mm3(mbe_n)} |",
        f"| Monte Carlo P90 / P50 / P10 | {mm(mc['P90'])} / {mm(mc['P50'])} / {mm(mc['P10'])} | "
        f"{mm3(mc['P90'])} / {mm3(mc['P50'])} / {mm3(mc['P10'])} |",
        "",
        f"Thông số trung bình: A = {vol['area_acres']:.1f} acre, h = {vol['h_ft']:.0f} ft, "
        f"φ = {vol['phi_avg']:.4f}, Swi = {vol['swi']:.3f}, Boi = {vol['boi']:.4f} rb/STB. "
        f"Khí hòa tan ban đầu ≈ {vol['sol_gas_grid_mscf'] / 1e6:.2f} Bscf.",
        "",
        "Phân bố OOIP theo lớp: " + ", ".join(
            f"{m.LAYER_NAMES[i]} {x / 1e6:.2f} MMSTB" for i, x in enumerate(vol["ooip_by_layer_stb"])) + ".",
        "",
        "Monte Carlo (50 000 lần thử, phân bố tam giác): A ∈ [-15%, +10%], h ∈ ±10%, "
        "φ ∈ [-0,02; +0,015], Sw ∈ [0,18; 0,25], Boi ∈ [-0,02; +0,03].",
        "",
        "Trữ lượng thu hồi theo xác suất (OOIP × RF mô phỏng, đơn giản hóa):",
        "",
        "| Kịch bản | Thấp (P90), MMSTB | Cơ sở (P50), MMSTB | Cao (P10), MMSTB |",
        "|---|---:|---:|---:|",
        f"| Suy giảm tự nhiên | {mm(mc['P90'] * kd['rf'])} | {mm(mc['P50'] * kd['rf'])} | {mm(mc['P10'] * kd['rf'])} |",
        f"| Bơm ép nước | {mm(mc['P90'] * kw['rf'])} | {mm(mc['P50'] * kw['rf'])} | {mm(mc['P10'] * kw['rf'])} |",
        "",
        f"![]({figs['mc']})",
        "",
        "## 4. Động thái khai thác",
        "",
        f"![]({figs['rates']})", "", f"![]({figs['pres']})", "", f"![]({figs['wells']})", "",
        "**Suy giảm tự nhiên.** Áp suất giảm nhanh từ 4 000 psia xuống dưới Pb sau khoảng "
        f"{_t_below_pb(kd):s}; khí tách ra, khi Sg vượt Sgc thì GOR tăng mạnh (tối đa "
        f"{1000 * kd['gor_max_mscf_stb']:,.0f} scf/STB). Giếng chạm giới hạn BHP {m.PROD_BHP_MIN:.0f} psia, "
        f"lưu lượng sụt nhanh và toàn bộ giếng bị đóng theo giới hạn kinh tế sau ~{kd['last_production_years']:.1f} năm. "
        f"RF = {100 * kd['rf']:.1f}% - điển hình cho cơ chế khí hòa tan.",
        "",
        f"**Bơm ép nước.** Sau 1 năm suy giảm, I1 bơm ép giúp áp suất hồi phục lên ~{_pmax(kw):s} psia, "
        f"GOR giữ quanh Rsi. Nước xâm nhập giếng khai thác ở năm ~{kw['water_breakthrough_years']:.1f}; "
        f"ổn định sản lượng kéo dài {kw['plateau_years']:.1f} năm. Đến năm 20, WCT = "
        f"{100 * kw['wct_final']:.1f}%, RF = {100 * kw['rf']:.1f}%.",
        "",
        "### Bảng sản lượng theo năm - Suy giảm tự nhiên",
        "",
        md_table(annual["BASE_DEPLETION"].head(7), {"WCT": 3, "Np (MMSTB)": 2, "RF (%)": 1}),
        "",
        "### Bảng sản lượng theo năm - Bơm ép nước",
        "",
        md_table(annual["WATERFLOOD"], {"WCT": 3, "Np (MMSTB)": 2, "RF (%)": 1}),
        "",
        "## 5. Kiểm chứng trữ lượng bằng phương pháp giải tích",
        "",
        "### 5.1 Đường cong suy giảm Arps",
        "",
        "| Kịch bản | qi (STB/d) | Di (1/năm) | b | Cửa sổ khớp (năm) | Kết quả |",
        "|---|---:|---:|---:|---|---|",
        f"| Suy giảm tự nhiên | {dd['qi_stb_d']:,.0f} | {dd['di_per_year']:.2f} | {_b(dd['b'])} | "
        f"{dd['fit_window_years'][0]:.1f}-{dd['fit_window_years'][1]:.1f} | EUR (DCA) = {mm(dd['eur_dca_stb'])} MMSTB "
        f"so với mô phỏng {mm(dd['eur_sim_stb'])} ({_err(dd['eur_dca_stb'], dd['eur_sim_stb'])}) |",
        f"| Bơm ép nước | {dw['qi_stb_d']:,.0f} | {dw['di_per_year']:.2f} | {_b(dw['b'])} | "
        f"{dw['fit_window_years'][0]:.1f}-{dw['fit_window_years'][1]:.1f} | Dự báo Np năm 20 = {mm(dw['np_end_dca_stb'])} MMSTB "
        f"so với mô phỏng {mm(dw['np_end_sim_stb'])} ({_err(dw['np_end_dca_stb'], dw['np_end_sim_stb'])}); "
        f"EUR tới {Q_EL_FIELD:.0f} STB/d = {mm(dw['eur_dca_stb'])} MMSTB (năm {dw['t_econ_limit_years']:.1f}) |",
        "",
        f"![]({figs['dca']})",
        "",
        "### 5.2 Cân bằng vật chất và xu thế WOR",
        "",
        f"* Havlena-Odeh (F = N·(Eo + Efw)) từ Np, Gp, FPR của kịch bản suy giảm cho N = **{mm(mbe_n)} MMSTB**, "
        f"sai khác {_err(mbe_n, n)} so với OOIP của mô hình.",
        f"* Xu thế ln(WOR) - Np (bơm ép nước, khớp đoạn thẳng cuối WCT ≥ 80%) ngoại suy tới WOR = {wres['wor_limit']:.0f} "
        f"(WCT 95%) cho Np ≈ **{mm(wres['np_at_wct_limit_stb'])} MMSTB** "
        f"(mô phỏng: {mm(kw['np_stb'])} MMSTB tại năm 20, WCT {100 * kw['wct_final']:.1f}%).",
        "",
        f"![]({figs['mbe']})",
        "",
        "## 6. Phân bố áp suất và độ bão hòa",
        "",
        f"![]({figs['sg']})", "", f"![]({figs['p_dep']})", "", f"![]({figs['sw']})", "",
        f"![]({figs['xs']})",
        "",
        "## 7. Nhận xét",
        "",
        "1. Cơ chế khí hòa tan cho thu hồi thấp và cạn nhanh: khí tự do thoát ra và bị khai thác "
        f"(GOR tăng ~{kd['gor_max_mscf_stb'] / (vol['rsi'] / 1000):.0f} lần so với Rsi), năng lượng vỉa "
        "mất đi, áp suất xuống ~1 000 psia (bằng BHP tối thiểu) nên giếng ngừng chảy.",
        "2. Duy trì áp suất bằng bơm ép nước tăng mạnh hệ số thu hồi "
        f"(RF {100 * kd['rf']:.0f}% → {100 * kw['rf']:.0f}%) và kéo dài thời gian ổn định sản lượng.",
        "3. Lớp L3 (k ≈ 400 mD) dẫn nước đi trước (Hình 11) - ứng viên cho xử lý định hướng dòng "
        "(conformance control) hoặc đóng mở vỉa chọn lọc để tăng hiệu quả quét.",
        f"4. Ở giai đoạn cuối bơm ép (từ ~{_t_below_pb_late(kw)}), các giếng khai thác chạy ở giới hạn lỏng "
        f"{len(m.PRODUCERS)} × {m.PROD_LRAT_MAX:.0f} STB/d; thể tích rút ra ở điều kiện vỉa (dầu Bo ≈ 1,3) "
        f"lớn hơn {m.INJ_WRAT:.0f} STB/d nước bơm ép (VRR < 1) nên áp suất tụt dưới Pb. "
        "Nên tăng lưu lượng bơm ép (VRR ≥ 1) hoặc thêm giếng bơm ép để giữ P > Pb.",
        "5. Cân bằng vật chất (sai số "
        f"{_err(mbe_n, n)}) và DCA cho bơm ép nước (sai số {_err(dw['np_end_dca_stb'], dw['np_end_sim_stb'])}) "
        "khớp tốt với mô phỏng. Với suy giảm tự nhiên, đoạn suy giảm chỉ ~1 năm và tăng tốc (giếng chạm BHP "
        "tối thiểu khi áp suất vỉa còn giảm), nên Arps chỉ mang tính tham khảo.",
        "6. Đây là mô hình tổng hợp: cần thay dữ liệu địa chất, PVT, SCAL, lịch sử khai thác thực tế "
        "(history matching) trước khi dùng cho đánh giá trữ lượng chính thức theo SPE-PRMS.",
        "",
    ]
    (RES / "REPORT.md").write_text("\n".join(lines))


def _stop(k):
    if k["abandoned_before_end"]:
        return f"{k['last_production_years']:.1f}"
    return f"> {m.YEARS} (vẫn khai thác)"


def _b(b):
    return f"{b:.2f}" + (" (≈ hàm mũ)" if b < 0.05 else "")


def _err(a, b):
    return f"{100 * (a - b) / b:+.1f}%"


_DFS: dict = {}


def _t_below_pb(k):
    df = _DFS[k["case"]]
    below = df.loc[df["FPR"] < m.P_BUBBLE, "days"]
    return f"{below.iloc[0]:.0f} ngày" if len(below) else "không"


def _t_below_pb_late(k):
    df = _DFS[k["case"]]
    after = df[(df["years"] > 3) & (df["FOPR"] > 1) & (df["FPR"] < m.P_BUBBLE)]
    return f"năm {m.START.year + int(after['years'].iloc[0])}" if len(after) else "không"


def _pmax(k):
    df = _DFS[k["case"]]
    return f"{df.loc[df['FOPR'] > 1, 'FPR'].max():,.0f}"


# ================================================================ main
def main():
    setup_style()
    RES.mkdir(exist_ok=True)
    dfs = {c: load_summary(c) for c in CASES}
    _DFS.update(dfs)
    monthly = {c: at_report_dates(df) for c, df in dfs.items()}

    vol = volumetrics()
    ooip_samples, mc = monte_carlo(vol)
    k = {c: kpis(c, dfs[c]) for c in CASES}
    annual = {c: annual_table(dfs[c]) for c in CASES}
    dres_full = {c: dca(c, monthly[c]) for c in CASES}
    dres = {c: v[0] for c, v in dres_full.items()}
    mbe = havlena_odeh(monthly["BASE_DEPLETION"], vol)
    wor = wor_trend(monthly["WATERFLOOD"])

    figs = {
        "static": fig_static(), "pvt": fig_pvt_scal(), "rates": fig_field_rates(dfs),
        "pres": fig_pressure_etc(dfs), "wells": fig_wells(dfs),
        "mc": fig_mc(ooip_samples, mc, vol), "dca": fig_dca(dres_full),
        "mbe": fig_mbe_wor(mbe, wor),
        "sg": fig_maps("BASE_DEPLETION", "SGAS", [1, 3, 4, 5], ORANGES, 0, 0.3,
                       "Hình 9 - Độ bão hòa khí trung bình theo chiều dày (suy giảm tự nhiên)",
                       "Sg", "fig09_depletion_sgas_maps.png", inj=False),
        "p_dep": fig_maps("BASE_DEPLETION", "PRESSURE", [1, 3, 4, 5], BLUES, 1000, 4000,
                          "Hình 10a - Áp suất vỉa trung bình theo chiều dày (suy giảm tự nhiên)",
                          "Áp suất (psia)", "fig10a_depletion_pressure_maps.png", inj=False),
        "sw": fig_maps("WATERFLOOD", "SWAT", [1, 5, 10, 20], BLUES, 0.2, 0.75,
                       "Hình 10b - Độ bão hòa nước trung bình theo chiều dày (bơm ép nước)",
                       "Sw", "fig10b_waterflood_swat_maps.png"),
        "xs": fig_xsection(),
    }

    # ---- tables
    for c in CASES:
        cols = ["date", "years", "FOPR", "FWPR", "FGPR", "FWIR", "FPR", "FWCT", "FGOR",
                "FOPT", "FWPT", "FGPT", "FWIT", "FOIP", "FOE"]
        monthly[c][cols].to_csv(RES / f"field_monthly_{c}.csv", index=False, float_format="%.4f")
        wcols = ["date"] + [f"{v}:{w.name}" for w in m.PRODUCERS for v in
                            ("WOPR", "WWPR", "WGPR", "WBHP", "WWCT", "WOPT")]
        if c == "WATERFLOOD":
            wcols += ["WWIR:I1", "WBHP:I1"]
        monthly[c][wcols].to_csv(RES / f"well_monthly_{c}.csv", index=False, float_format="%.4f")
        annual[c].to_csv(RES / f"annual_{c}.csv", index=False, float_format="%.4f")

    n_mbe = mbe[0]
    summary = {"volumetrics": vol, "monte_carlo": {kk: v for kk, v in mc.items()},
               "kpi": k, "dca": dres, "material_balance_ooip_stb": n_mbe, "wor_trend": wor[0]}
    (RES / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    write_report(vol, mc, k, dres, n_mbe, wor[0], figs, annual)

    # ---- console summary
    print(f"OOIP grid {vol['ooip_grid_stb']/1e6:.2f} | 7758 {vol['ooip_7758_stb']/1e6:.2f} | "
          f"sim {k[CASES[0]]['ooip_sim_stb']/1e6:.2f} | MBE {n_mbe/1e6:.2f} | "
          f"MC P90/P50/P10 {mc['P90']/1e6:.2f}/{mc['P50']/1e6:.2f}/{mc['P10']/1e6:.2f} MMSTB")
    for c in CASES:
        kk = k[c]
        print(f"{c:15s} Np {kk['np_stb']/1e6:6.2f} MMSTB  RF {100*kk['rf']:5.1f}%  plateau "
              f"{kk['plateau_years']:.1f} y  last prod {kk['last_production_years']:.1f} y  DCA {dres[c]}")
    print("WOR trend:", wor[0])


if __name__ == "__main__":
    main()
