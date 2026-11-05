"""
Reservoir model definition (FIELD units).

Every number that describes the reservoir lives here, so the CMG IMEX deck and
the OPM Flow deck are generated from the same source and stay consistent.

Units: ft, psia, degF, mD, STB, scf, rb, cp, lb/ft3.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import numpy as np
from scipy.ndimage import gaussian_filter

# --------------------------------------------------------------------------
# Grid
# --------------------------------------------------------------------------
NX, NY, NZ = 21, 21, 5
DX = DY = 200.0                                   # ft
DZ = np.array([20.0, 30.0, 25.0, 15.0, 30.0])     # ft, layer 1 = top
TOP_DEPTH = 8000.0                                # ft, flat top
NCELL = NX * NY * NZ

# Layer description (geometric-mean horizontal permeability, mD)
LAYER_NAMES = ["L1 sand", "L2 shaly sand", "L3 clean sand", "L4 tight sand", "L5 sand"]
LAYER_KMEAN = np.array([150.0, 60.0, 400.0, 15.0, 220.0])
SIGMA_LNK = 0.6          # std-dev of ln(k) within a layer
CORR_LEN_CELLS = 3.0     # gaussian smoothing length (cells) for spatial correlation
KV_KH = 0.1
SEED = 2026

# --------------------------------------------------------------------------
# Initial conditions
# --------------------------------------------------------------------------
DATUM_DEPTH = 8000.0     # ft
P_INIT = 4000.0          # psia at datum
P_BUBBLE = 2500.0        # psia, uniform
OWC_DEPTH = 8200.0       # ft (below reservoir base 8120 ft -> no free water)
GOC_DEPTH = 7900.0       # ft (above reservoir top -> no gas cap)

# --------------------------------------------------------------------------
# Fluid data (black oil)
# --------------------------------------------------------------------------
API = 35.0
GAS_GRAVITY = 0.75       # air = 1
T_RES = 200.0            # degF
CO = 1.2e-5              # 1/psi, undersaturated oil compressibility
CVO = 6.0e-5             # cp/psi, undersaturated oil viscosity slope
BW_REF = 1.03            # rb/STB at P_REF_W
CW = 3.0e-6              # 1/psi
MU_W = 0.32              # cp
P_REF_W = 4000.0         # psia
RHO_W_SC = 63.0          # lb/ft3 (brine)
CR = 4.0e-6              # 1/psi rock compressibility
P_REF_ROCK = 4000.0      # psia

GAMMA_O = 141.5 / (131.5 + API)
RHO_O_SC = GAMMA_O * 62.428          # lb/ft3
RHO_G_SC = GAMMA_G_SC = GAS_GRAVITY * 0.0764  # lb/ft3

# Pressure nodes for the PVT table (must contain P_BUBBLE)
PVT_PRESSURES = np.array([14.7, 250, 500, 750, 1000, 1250, 1500, 1750, 2000, 2250,
                          2500, 2750, 3000, 3500, 4000, 4500, 5000, 5500, 6000, 7000.0])
P_MAX_UNDERSAT = 9000.0

# --------------------------------------------------------------------------
# Relative permeability (Corey)
# --------------------------------------------------------------------------
SWC = 0.20     # connate water
SORW = 0.25    # residual oil to water
SGC = 0.05     # critical gas
SORG = 0.20    # residual oil to gas
KRW_MAX = 0.35
KRO_MAX = 0.85
KRG_MAX = 0.70
NW, NOW, NG, NOG = 3.0, 2.5, 2.0, 2.5

# --------------------------------------------------------------------------
# Wells and schedule
# --------------------------------------------------------------------------
START = date(2027, 1, 1)
YEARS = 20
RW = 0.25                 # ft wellbore radius
PROD_ORAT = 1500.0        # STB/d per producer target
PROD_LRAT_MAX = 2500.0    # STB/d per producer liquid-handling limit
PROD_BHP_MIN = 1000.0     # psia
INJ_WRAT = 10000.0        # STB/d water injection target (VRR ~1, see README)
INJ_BHP_MAX = 5000.0      # psia (below fracture pressure ~0.7 psi/ft * 8000 ft)
INJ_START = date(2028, 1, 1)
ECON_MIN_ORAT = 100.0     # STB/d per well -> shut-in
ECON_MAX_WCT = 0.95       # -> shut-in


@dataclass
class Well:
    name: str
    i: int          # 1-based
    j: int          # 1-based
    kind: str       # "PROD" | "INJ"
    k1: int = 1
    k2: int = NZ


PRODUCERS = [Well("P1", 4, 4, "PROD"), Well("P2", 18, 4, "PROD"),
             Well("P3", 4, 18, "PROD"), Well("P4", 18, 18, "PROD")]
INJECTORS = [Well("I1", 11, 11, "INJ")]


@dataclass
class Case:
    name: str
    title: str
    wells: list = field(default_factory=list)
    inj_start: date | None = None


CASES = [
    Case("BASE_DEPLETION", "Primary depletion (solution-gas drive)", PRODUCERS),
    Case("WATERFLOOD", "Inverted 5-spot waterflood from 2028-01-01",
         PRODUCERS + INJECTORS, INJ_START),
]


def report_dates() -> list[date]:
    """Monthly report dates after START, for YEARS years."""
    out = []
    y, m = START.year, START.month
    for _ in range(YEARS * 12):
        m += 1
        if m > 12:
            m, y = 1, y + 1
        out.append(date(y, m, 1))
    return out


# --------------------------------------------------------------------------
# Static properties
# --------------------------------------------------------------------------
def generate_properties():
    """Return (poro, permx) as arrays of shape (NZ, NY, NX)."""
    rng = np.random.default_rng(SEED)
    lnk = np.empty((NZ, NY, NX))
    for k in range(NZ):
        z = gaussian_filter(rng.standard_normal((NY, NX)), CORR_LEN_CELLS, mode="reflect")
        z = (z - z.mean()) / z.std()
        lnk[k] = np.log(LAYER_KMEAN[k]) + SIGMA_LNK * z
    permx = np.exp(lnk)
    # Poro-perm transform (typical clastic trend)
    poro = np.clip(0.05 + 0.03 * lnk, 0.08, 0.30)
    return np.round(poro, 4), np.round(permx, 2)


def cell_depths() -> np.ndarray:
    """Cell-centre depth, shape (NZ, NY, NX)."""
    tops = TOP_DEPTH + np.concatenate([[0.0], np.cumsum(DZ)[:-1]])
    centres = tops + DZ / 2
    return np.broadcast_to(centres[:, None, None], (NZ, NY, NX)).copy()


def cell_bulk_volume() -> np.ndarray:
    return np.broadcast_to((DX * DY * DZ)[:, None, None], (NZ, NY, NX)).copy()


# --------------------------------------------------------------------------
# PVT correlations
# --------------------------------------------------------------------------
def rs_standing(p):
    """Solution GOR, scf/STB (Standing)."""
    x = 0.0125 * API - 0.00091 * T_RES
    return GAS_GRAVITY * ((np.asarray(p) / 18.2 + 1.4) * 10.0 ** x) ** 1.2048


def bo_standing(rs):
    """Saturated oil FVF, rb/STB (Standing)."""
    f = np.asarray(rs) * np.sqrt(GAS_GRAVITY / GAMMA_O) + 1.25 * T_RES
    return 0.9759 + 0.00012 * f ** 1.2


def muo_beggs_robinson(rs):
    """Saturated (live) oil viscosity, cp (Beggs-Robinson)."""
    z = 3.0324 - 0.02023 * API
    x = 10.0 ** z * T_RES ** (-1.163)
    mu_od = 10.0 ** x - 1.0
    a = 10.715 * (np.asarray(rs) + 100.0) ** (-0.515)
    b = 5.44 * (np.asarray(rs) + 150.0) ** (-0.338)
    return a * mu_od ** b


def z_factor(p):
    """Gas z-factor, Hall-Yarborough with Sutton pseudo-criticals."""
    tpc = 169.2 + 349.5 * GAS_GRAVITY - 74.0 * GAS_GRAVITY ** 2
    ppc = 756.8 - 131.0 * GAS_GRAVITY - 3.6 * GAS_GRAVITY ** 2
    tpr = (T_RES + 459.67) / tpc
    t = 1.0 / tpr
    a = 0.06125 * t * np.exp(-1.2 * (1 - t) ** 2)
    b = t * (14.76 - 9.76 * t + 4.58 * t ** 2)
    c = t * (90.7 - 242.2 * t + 42.4 * t ** 2)
    d = 2.18 + 2.82 * t
    out = []
    for pi in np.atleast_1d(p):
        ppr = pi / ppc
        y = 0.001
        for _ in range(100):
            f = (-a * ppr + (y + y ** 2 + y ** 3 - y ** 4) / (1 - y) ** 3
                 - b * y ** 2 + c * y ** d)
            df = ((1 + 4 * y + 4 * y ** 2 - 4 * y ** 3 + y ** 4) / (1 - y) ** 4
                  - 2 * b * y + c * d * y ** (d - 1))
            dy = f / df
            y -= dy
            if abs(dy) < 1e-12:
                break
        out.append(a * ppr / y)
    return np.array(out)


def bg_rb_per_scf(p):
    """Gas FVF, rb/scf."""
    p = np.asarray(p, dtype=float)
    return 0.0050350 * z_factor(p) * (T_RES + 459.67) / p


def mug_lee(p):
    """Gas viscosity, cp (Lee-Gonzalez-Eakin)."""
    p = np.asarray(p, dtype=float)
    tr = T_RES + 459.67
    m = 28.97 * GAS_GRAVITY
    rho = p * m / (z_factor(p) * 10.732 * tr) / 62.428  # g/cc
    k = (9.4 + 0.02 * m) * tr ** 1.5 / (209.0 + 19.0 * m + tr)
    x = 3.5 + 986.0 / tr + 0.01 * m
    y = 2.4 - 0.2 * x
    return 1e-4 * k * np.exp(x * rho ** y)


def pvt_table():
    """Saturated black-oil table: dict of arrays keyed p, rs, bo, bg, muo, mug."""
    p = PVT_PRESSURES.astype(float)
    rs = rs_standing(p)
    return {"p": p, "rs": rs, "bo": bo_standing(rs), "bg": bg_rb_per_scf(p),
            "muo": muo_beggs_robinson(rs), "mug": mug_lee(p)}


def oil_props(p, pb=P_BUBBLE):
    """Bo, Rs, mu_o at pressure p for an oil with bubble point pb (undersat. above pb)."""
    p = np.asarray(p, dtype=float)
    ps = np.minimum(p, pb)
    rs = rs_standing(ps)
    bob = bo_standing(rs)
    mub = muo_beggs_robinson(rs)
    dp = np.maximum(p - pb, 0.0)
    return bob * (1.0 - CO * dp), rs, mub + CVO * dp


# --------------------------------------------------------------------------
# Relative permeability tables
# --------------------------------------------------------------------------
def swof_table():
    sw = np.unique(np.concatenate([np.linspace(SWC, 1 - SORW, 12), [0.80, 0.90, 1.0]]))
    swn = np.clip((sw - SWC) / (1 - SWC - SORW), 0, 1)
    krw = KRW_MAX * swn ** NW
    krw[sw > 1 - SORW] = KRW_MAX + (1.0 - KRW_MAX) * ((sw[sw > 1 - SORW] - (1 - SORW)) / SORW) ** 2
    son = np.clip((1 - sw - SORW) / (1 - SWC - SORW), 0, 1)
    krow = KRO_MAX * son ** NOW
    return sw, krw, krow


def sgof_table():
    sg = np.unique(np.concatenate([[0.0, SGC], np.linspace(SGC, 1 - SWC - SORG, 10),
                                   [0.65, 0.70, 0.75, 1 - SWC]]))
    sgn = np.clip((sg - SGC) / (1 - SWC - SGC), 0, 1)
    krg = KRG_MAX * sgn ** NG
    son = np.clip((1 - SWC - SORG - sg) / (1 - SWC - SORG), 0, 1)
    krog = KRO_MAX * son ** NOG
    return sg, krg, krog


if __name__ == "__main__":
    poro, perm = generate_properties()
    print("poro mean %.3f  min %.3f  max %.3f" % (poro.mean(), poro.min(), poro.max()))
    for k in range(NZ):
        print(f"layer {k+1}: phi={poro[k].mean():.3f}  k_geo={np.exp(np.log(perm[k]).mean()):7.1f} mD")
    t = pvt_table()
    for i in range(len(t["p"])):
        print(" ".join(f"{t[c][i]:10.5g}" for c in ("p", "rs", "bo", "bg", "muo", "mug")))
