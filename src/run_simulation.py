"""
Run the OPM Flow black-oil simulator on the decks in opm/.

Each case runs in its own subprocess (the simulator keeps global MPI state).
Output (UNSMRY/SMSPEC/UNRST/INIT/PRT) is moved to results/opm/<CASE>/.

Usage:  python src/run_simulation.py [CASE ...]
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import reservoir_model as m

ROOT = Path(__file__).resolve().parents[1]


def run_case(name: str) -> int:
    deck = ROOT / "opm" / f"{name}.DATA"
    out = ROOT / "results" / "opm" / name
    out.mkdir(parents=True, exist_ok=True)
    code = (
        "from opm.simulators import BlackOilSimulator\n"
        f"sim = BlackOilSimulator({str(deck)!r})\n"
        "raise SystemExit(sim.run())\n"
    )
    t0 = time.time()
    log = out / "run.log"
    with log.open("w") as fh:
        rc = subprocess.call([sys.executable, "-c", code], stdout=fh, stderr=subprocess.STDOUT,
                             cwd=deck.parent)
    # The Python binding writes next to the deck; move results to results/opm/<CASE>/
    for f in deck.parent.glob(f"{name}.*"):
        if f.suffix != ".DATA":
            f.replace(out / f.name)
    print(f"{name:16s} exit={rc}  {time.time() - t0:6.1f} s   log: {log.relative_to(ROOT)}")
    return rc


if __name__ == "__main__":
    names = sys.argv[1:] or [c.name for c in m.CASES]
    sys.exit(max(run_case(n) for n in names))
