"""Every check this repository runs. No pytest: python3 tests/test_hydrolab.py"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bench
from hydrolab import cylinder as C

ran = [0]


def check(name, cond, detail=""):
    ran[0] += 1
    if not cond:
        raise SystemExit("FAIL %s %s" % (name, detail))
    print("ok  ", name)


readme = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "README.md")).read()

# --- force and speed are the two multiplications they claim to be
a_full = C.piston_area_m2(0.050, 0.0)
a_ann = C.piston_area_m2(0.050, 0.030)
check("the bore area is pi d^2 / 4 and the annulus is that less the rod",
      abs(a_full - math.pi * 0.05 ** 2 / 4.0) < 1e-15
      and abs(a_ann - (a_full - math.pi * 0.03 ** 2 / 4.0)) < 1e-15)
check("force is pressure times area, and pressure is force over area, exactly",
      abs(C.force_n(100e5, a_full) - 100e5 * a_full) < 1e-12
      and abs(C.pressure_for_n(C.force_n(100e5, a_full), a_full) - 100e5) < 1e-6)
check("speed is flow over area and the two directions differ by the area ratio alone",
      abs(C.speed_m_s(1e-4, a_full) - 1e-4 / a_full) < 1e-15
      and abs((C.speed_m_s(1e-4, a_ann) / C.speed_m_s(1e-4, a_full)) - a_full / a_ann) < 1e-12)
try:
    C.piston_area_m2(0.050, 0.050)
    check("a rod as wide as the bore is refused", False)
except ValueError:
    check("a rod as wide as the bore is refused", True)

# --- the oil's spring
v = C.trapped_volume_m3(a_full)
k = C.hydraulic_stiffness_n_per_m(a_full, v)
check("the oil spring is beta A^2 / V and the frequency is sqrt(k/m) over 2 pi",
      abs(k - C.BETA_PA * a_full ** 2 / v) < 1e-9
      and abs(C.natural_hz(k, 50.0) - math.sqrt(k / 50.0) / (2.0 * math.pi)) < 1e-12)
check("twice the volume is half the spring and twice the mass is 1/sqrt(2) the frequency",
      abs(C.hydraulic_stiffness_n_per_m(a_full, 2 * v) / k - 0.5) < 1e-12
      and abs(C.natural_hz(k, 100.0) / C.natural_hz(k, 50.0) - 1.0 / math.sqrt(2.0)) < 1e-12)
check("and a longer stroke is a softer spring, which is the whole reason a big cylinder is slow",
      C.hydraulic_stiffness_n_per_m(a_full, C.trapped_volume_m3(a_full, 0.4)) < k)

# --- the valve
check("the valve's flow is the orifice law, so four times the opening is four times the flow",
      abs(C.valve_flow_m3_s(4e-3, 100e5) / C.valve_flow_m3_s(1e-3, 100e5) - 4.0) < 1e-12)
check("and four times the pressure is twice the flow, which is why its slope falls with pressure",
      abs(C.valve_flow_m3_s(1e-3, 400e5) / C.valve_flow_m3_s(1e-3, 100e5) - 2.0) < 1e-12)
check("the pressure-flow coefficient is Q / 2p by construction",
      abs(C.pressure_flow_coeff_m3_s_pa(1e-3, 100e5)
          - C.valve_flow_m3_s(1e-3, 100e5) / (2.0 * 100e5)) < 1e-18)
check("no pressure and no opening pass nothing, and neither has a slope",
      C.valve_flow_m3_s(0.0, 100e5) == 0.0 and C.valve_flow_m3_s(1e-3, 0.0) == 0.0
      and C.pressure_flow_coeff_m3_s_pa(1e-3, 0.0) == 0.0)

# --- damping: the valve is the damper, and it damps less the more open it is
check("the damping coefficient is A^2 over the pressure-flow coefficient",
      abs(C.damping_ratio(a_full, v, 50.0, C.pressure_flow_coeff_m3_s_pa(1e-3, 100e5))
          - a_full ** 2 / (2.0 * C.pressure_flow_coeff_m3_s_pa(1e-3, 100e5) * math.sqrt(k * 50.0)))
      < 1e-12)
_damp = bench.damping_rows()
check("a wider opening damps less, at every pressure",
      all(b["zeta"] < a["zeta"] for a, b in zip(_damp, _damp[1::3]))
      if False else all(
          [r for r in _damp if r["pressure_bar"] == p][0]["zeta"]
          > [r for r in _damp if r["pressure_bar"] == p][1]["zeta"]
          > [r for r in _damp if r["pressure_bar"] == p][2]["zeta"]
          for p in (50.0, 100.0, 200.0)))
check("and a higher pressure damps less at a fixed opening, because the slope goes as 1/p",
      all([r for r in _damp if r["opening_mm"] == x][0]["zeta"]
          < [r for r in _damp if r["opening_mm"] == x][-1]["zeta"] for x in (0.2, 0.5, 2.0)))
check("a closed valve is an infinite damper and an open one is a finite number",
      C.damping_ratio(a_full, v, 50.0, 0.0) == float("inf")
      and 0.0 < C.damping_ratio(a_full, v, 50.0, 1e-11) < float("inf"))

# --- the README carries the tables the code produces
for _name, _block in (("force", bench.force_markdown(bench.force_rows())),
                      ("speed", bench.speed_markdown(bench.speed_rows())),
                      ("stiffness", bench.stiffness_markdown(bench.stiffness_rows())),
                      ("damping", bench.damping_markdown(bench.damping_rows()))):
    for _line in _block.splitlines():
        if _line.startswith("|"):
            check("the README quotes the %s table" % _name, _line in readme, _line)

# --- air in the oil, which is worth more than the oil --------------------------------------
_air = bench.air_rows()
check("no air is the oil's own bulk modulus, and every number downstream of it is unchanged",
      abs(_air[0]["bulk_modulus_pa"] - C.BETA_PA) < 1e-6
      and abs(_air[0]["frequency_hz"] - C.natural_hz(
          C.hydraulic_stiffness_n_per_m(C.piston_area_m2(C.BORE_M, C.ROD_M),
                                        C.trapped_volume_m3(C.piston_area_m2(C.BORE_M, C.ROD_M))),
          50.0)) < 1e-9, _air[0])
check("one per cent of air at 100 bar takes the bulk modulus below 0.7 GPa",
      _air[2]["air_fraction"] == 0.01 and _air[2]["bulk_modulus_pa"] < 0.7e9, _air[2])
check("so the spring, the frequency and the damping all move with it, monotonically",
      all(a["frequency_hz"] > b["frequency_hz"] and a["damping_ratio"] < b["damping_ratio"]
          for a, b in zip(_air, _air[1:])),
      [(r["frequency_hz"], r["damping_ratio"]) for r in _air])
check("the README quotes the air table",
      all(line in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                    "README.md")).read()
          for line in bench.air_markdown(_air).splitlines() if line.startswith("|")))

_leak = bench.leak_rows()
check("the seal's leakage is the annulus, pi D h^3 dp / (12 mu L), against the bore",
      abs(_leak[0]["flow_ul_s"] - 1e9 * 3.141592653589793 * 0.050 * (1e-6) ** 3 * 100e5
          / (12 * 0.046 * 0.010)) < 1e-12, _leak[0]["flow_ul_s"])
check("and it goes with the cube of the clearance: five times the gap is 125 times the leak",
      abs(_leak[2]["flow_ul_s"] / _leak[0]["flow_ul_s"] - 125.0) < 1e-9,
      _leak[2]["flow_ul_s"] / _leak[0]["flow_ul_s"])
check("a machinable clearance leaks and drifts but cannot damp against the valve: even 20 um is "
      "under one per cent of the valve's flow coefficient, and alone it over-damps the load",
      _leak[-1]["share"] < 0.01 and _leak[-1]["zeta"] > 100.0,
      (_leak[-1]["share"], _leak[-1]["zeta"]))
check("the README quotes the leak table",
      all(line in readme for line in bench.leak_markdown(_leak).splitlines() if line.startswith("|")))

check("the README states the number of checks this file runs",
      ("%d checks" % (ran[0] + 1)) in readme, ran[0] + 1)

print("all %d checks passed" % ran[0])
