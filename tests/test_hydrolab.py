"""Every check this repository runs. No pytest: python3 tests/test_hydrolab.py"""
import re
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

# --- the hose, which is the third spring ------------------------------------------------------
_v_ann = C.trapped_volume_m3(a_ann)
_hose = bench.hose_rows()
check("the hose's compliance is the thin-walled tube's dV/dp = V D (1 - nu^2) / (t E), and two "
      "metres of hose are two of it",
      abs(C.hose_compliance_m3_pa(1.0)
          - C.hose_volume_m3(1.0) * C.HOSE_BORE_M * (1.0 - C.HOSE_POISSON ** 2)
          / (C.HOSE_WALL_M * C.HOSE_MODULUS_PA)) < 1e-30
      and abs(C.hose_compliance_m3_pa(2.0) / C.hose_compliance_m3_pa(1.0) - 2.0) < 1e-12)
check("and it is the same statement as the bulk modulus: the capacitance route gives back the air "
      "section's spring to the last digit",
      all(abs(C.stiffness_from_compliance_n_per_m(a_ann, C.oil_compliance_m3_pa(_v_ann)
                                                 + C.air_compliance_m3_pa(_v_ann, 100e5, f))
              - C.hydraulic_stiffness_n_per_m(a_ann, _v_ann, C.effective_bulk_modulus_pa(100e5, f)))
          < 1e-9 * C.hydraulic_stiffness_n_per_m(a_ann, _v_ann, C.effective_bulk_modulus_pa(100e5, f))
          for f in (0.0, 0.01, 0.05)))
_rigid = bench.hose_rows(moduli_mpa=(1e12,))[0]
_stiff = bench.stiffness_rows(masses_kg=(50.0,))[0]
check("a hose stiff enough not to move gives back the oil's own spring and frequency to a part in "
      "a million, which is what makes it a control and not a second model",
      abs(_rigid["frequency_hz"] / _stiff["hz"] - 1.0) < 1e-6
      and abs(_rigid["stiffness_n_per_m"] / (_stiff["stiffness_mn_m"] * 1e6) - 1.0) < 1e-6,
      (_rigid["frequency_hz"], _stiff["hz"]))
check("a plain rubber tube is ninety times the oil's compliance and takes the axis below 8 Hz, "
      "while a braided one is under 5% of it and costs under 2% of the frequency",
      _hose[0]["ratio"] > 90.0 and _hose[0]["frequency_hz"] < 8.0
      and _hose[-1]["ratio"] < 0.05 and _hose[-1]["frequency_hz"] > 68.0,
      (_hose[0]["ratio"], _hose[0]["frequency_hz"], _hose[-1]["ratio"], _hose[-1]["frequency_hz"]))
_soft = C.hose_volume_m3(1.0) * C.HOSE_BORE_M * (1.0 - C.HOSE_POISSON ** 2) / (C.HOSE_WALL_M * C.oil_compliance_m3_pa(_v_ann))
check("the crossover, where the hose's compliance equals the oil's, is a hoop modulus of 0.97 GPa: "
      "the braid sits thirty times above it and the rubber a hundred below",
      abs(_soft - 0.965e9) < 0.005e9 and 25.0 < C.HOSE_MODULUS_PA / _soft < 35.0
      and _soft / 10e6 > 90.0, _soft)
check("length is linear and the braid's cost is small: five metres is 16% of the oil's and 64.6 Hz, "
      "where five metres of the plain tube is 483 times and 3.2 Hz",
      abs(bench.hose_rows(length_m=5.0)[-1]["ratio"] - 5.0 * _hose[-1]["ratio"]) < 1e-9
      and abs(bench.hose_rows(length_m=5.0)[-1]["frequency_hz"] - 64.6) < 0.1
      and abs(bench.hose_rows(length_m=5.0)[0]["frequency_hz"] - 3.2) < 0.1,
      (bench.hose_rows(length_m=5.0)[-1]["frequency_hz"], bench.hose_rows(length_m=5.0)[0]["frequency_hz"]))
check("the line's quarter wave is 343 Hz at a metre and 213 Hz with one per cent of air, so a lumped "
      "capacitance is honest at this axis's frequency and not above it",
      abs(C.line_quarter_wave_hz(1.0) - 343.0) < 0.5
      and abs(C.line_quarter_wave_hz(1.0, C.effective_bulk_modulus_pa(100e5, 0.01)) - 213.0) < 0.5
      and C.line_quarter_wave_hz(1.0) > 4.0 * _hose[-1]["frequency_hz"])
check("the README quotes the hose table",
      all(line in readme for line in bench.hose_markdown(_hose).splitlines() if line.startswith("|")))

# --- the hose as a line ---------------------------------------------------------------------
_line = bench.hose_line_rows()
check("a line short enough for its oil not to weigh anything agrees with the lumped capacitance",
      abs(_line[0]["lumped_over_line"] - 1.0) < 0.10, _line[0]["lumped_over_line"])
check("the line is always the softer of the two, because a series inertance lowers the axis",
      all(r["lumped_over_line"] > 1.0 for r in _line),
      [round(r["lumped_over_line"], 3) for r in _line])
check("and the disagreement grows with the length, monotonically",
      all(b["lumped_over_line"] > a["lumped_over_line"] for a, b in zip(_line, _line[1:])),
      [round(r["lumped_over_line"], 3) for r in _line])
check("the quarter wave at a metre is the 343 Hz the hose section quotes",
      abs(_line[1]["quarter_wave_hz"] - 343.0) < 1.0, _line[1]["quarter_wave_hz"])
check("with no length the line and the lumped model are the same circuit",
      abs(bench.hose_line_rows(lengths=(1e-4,))[0]["lumped_over_line"] - 1.0) < 0.01)
check("the README quotes the hose-line table, row for row",
      all(ln in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                  "README.md")).read()
          for ln in bench.hose_line_markdown(_line).splitlines() if ln.startswith("|")))

# the two ratio columns say what they are: the area ratio the force follows, and which way round
# the speed ratio is
check("the force table's annulus-over-bore is the area ratio, not the diameter one",
      all(abs(r["annulus_over_bore"]
              - C.piston_area_m2(C.BORE_M, C.ROD_M) / C.piston_area_m2(C.BORE_M, 0.0)) < 1e-12
          for r in bench.force_rows()))
check("the speed table's ratio is retract over extend, which is what the number is",
      all(abs(r["ratio"] - r["retract_mm_s"] / r["extend_mm_s"]) < 1e-12
          for r in bench.speed_rows()))

# the other side of the piston: back pressure, the stall it causes, and regeneration
_diff = bench.differential_rows()
check("with the rod side at tank the net force is the push the Force table prints",
      abs(_diff[0]["net_extend_kn"] - bench.force_rows()[2]["push_kn"]) < 1e-12,
      (_diff[0]["net_extend_kn"], bench.force_rows()[2]["push_kn"]))
check("the back pressure that stalls the cylinder leaves nothing of the force",
      abs(_diff[-1]["net_extend_kn"]) < 1e-12, _diff[-1]["net_extend_kn"])
check("the stalling back pressure is the area ratio times the supply",
      abs(C.stall_back_pressure_pa(100e5)
          - 100e5 * C.piston_area_m2(C.BORE_M, 0.0) / C.piston_area_m2(C.BORE_M, C.ROD_M)) < 1e-6)
check("regeneration is the same equation with both sides on the supply",
      abs(C.regeneration_force_n(100e5)
          - C.differential_force_n(100e5, 100e5)) < 1e-9)
_regen = bench.regeneration_rows()
check("the regenerated speed is the plain one times the bore over the rod",
      all(abs(r["speed_ratio"] - C.piston_area_m2(C.BORE_M, 0.0) / C.rod_area_m2(C.BORE_M, C.ROD_M))
          < 1e-12 for r in _regen))
check("the regenerated force is the push times the rod over the bore, so the trade is the same ratio",
      all(abs(r["force_share"] - 1.0 / r["speed_ratio"]) < 1e-12 for r in _regen))
check("the README quotes the differential and regeneration tables",
      all(line in readme
          for line in (bench.differential_markdown(_diff) + "\n\n"
                       + bench.regeneration_markdown(_regen)).splitlines() if line.startswith("|")))

# the page is html built from those same tables: a paragraph inside a table's markdown turns into rows
_page = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "docs", "index.html")).read()
_widths = [r.count("<td>") + r.count("<th>") for r in _page.split("<tr>")[1:]]
check("every row on the page is a row of a table, not a paragraph that landed in one",
      all(w > 1 for w in _widths), sorted(set(_widths)))
check("the page carries the differential and the regeneration tables",
      "The other side of the piston" in _page and "156.25 bar" in _page)

# --- both sides of the piston ------------------------------------------------------------------
_two = bench.two_volume_rows()
_hz = [r["hz_two"] for r in _two]
check("the axis is softest at mid-stroke and stiffest at the ends",
      min(_hz) == _two[2]["hz_two"] and _hz[0] > 2.0 * min(_hz) and _hz[-1] > 2.0 * min(_hz),
      [round(v, 1) for v in _hz])
check("and the two-volume model is stiffer than either side alone at every position",
      all(r["k_two_mn_m"] > r["k_bore_mn_m"] for r in _two),
      [(round(r["k_two_mn_m"], 2), round(r["k_bore_mn_m"], 2)) for r in _two])
# the control: porting the annulus to tank is the one-volume model with the bore's area, exactly
_a_b = C.piston_area_m2(C.BORE_M, 0.0)
_x = 0.5 * C.STROKE_M
check("with the annulus to tank the model is beta A_b^2 / V_b and nothing else",
      abs(C.two_volume_stiffness_n_per_m(_x, rod_side_open=True)
          - C.hydraulic_stiffness_n_per_m(_a_b, _a_b * (_x + 0.010))) < 1e-6,
      C.two_volume_stiffness_n_per_m(_x, rod_side_open=True))
# and with no rod the two ends are the same cylinder, so the frequency must be symmetric
check("a rodless cylinder's two ends give the same frequency, to the last digit",
      abs(C.two_volume_stiffness_n_per_m(0.0, rod_m=0.0)
          - C.two_volume_stiffness_n_per_m(C.STROKE_M, rod_m=0.0)) < 1e-6)
check("the README quotes the two-volume table and the paragraph that reads it",
      bench.two_volume_markdown(_two) in readme)
check("and the Limits names the side the single-volume numbers are, which it used to get wrong",
      "are the annulus at the whole stroke's worth of" in readme)

# --- a hanging load, which reaches the spring only through the gas ---------------------------------
_hang = bench.hanging_load_rows()
_no_air = [r for r in _hang if r["air_fraction"] == 0.0]
_air = [r for r in _hang if r["air_fraction"] > 0.0]
check("with no air the oil's spring does not move with the load at all",
      max(r["stiffness_mn_m"] for r in _no_air) - min(r["stiffness_mn_m"] for r in _no_air) < 1e-12,
      [r["stiffness_mn_m"] for r in _no_air])
check("and the frequency then falls as the mass rises, which is 1/sqrt(m) and nothing else",
      all(a["hz"] > b["hz"] for a, b in zip(_no_air, _no_air[1:])),
      [r["hz"] for r in _no_air])
check("with air the spring stiffens as the weight pressurises it",
      all(a["stiffness_mn_m"] < b["stiffness_mn_m"] for a, b in zip(_air, _air[1:])),
      [r["stiffness_mn_m"] for r in _air])
check("so the frequency barely moves, which is the finding and not the control",
      _air[-1]["hz"] / _air[0]["hz"] > 0.9,
      (_air[0]["hz"], _air[-1]["hz"]))
check("the README quotes the hanging-load table, row for row",
      all(line in readme for line in bench.hanging_load_markdown(_hang).splitlines()
          if line.startswith("|")),
      bench.hanging_load_markdown(_hang).splitlines()[2:3])

lap = C.lap_rows()
check("the zero-lap row is the valve the rest of the file already had",
      abs(lap[0]["gain_open"] - C.valve_gain_m2_s(0.001, 100e5)) < 1e-12
      and abs(lap[0]["flow_at_half_travel_lpm"]
              - 60000.0 * C.valve_flow_m3_s(0.5 * C.SPOOL_TRAVEL_M, 100e5)) < 1e-12
      and lap[0]["dead_band_mm"] == 0.0)
check("a lap shuts the port through its own width and the gain there is zero",
      all(r["dead_band_mm"] == r["lap_mm"] and r["gain_at_centre"] == 0.0 for r in lap[1:]))
check("the travel a demand needs is the lap plus the open-port travel",
      all(abs(r["travel_for_demand_mm"] - (r["lap_mm"] + 1000.0 * (20.0 / 60000.0) / r["gain_open"])) < 1e-9
          for r in lap))
check("the lap costs the same share of the flow at half travel as of the opening",
      abs(lap[-1]["flow_at_half_travel_lpm"] / lap[0]["flow_no_lap_lpm"]
          - (0.5 * C.SPOOL_TRAVEL_M - lap[-1]["lap_mm"] / 1000.0) / (0.5 * C.SPOOL_TRAVEL_M)) < 1e-9)
check("the README quotes the lap table the code prints",
      all(ln in readme for ln in C.lap_table(lap).splitlines()))

spool = C.spool_lag_rows()
check("the spool's zero row is the damping the tables above quote, with no phase and no lag",
      abs(spool[0]["zeta_eff"] - spool[0]["zeta"]) < 1e-12 and spool[0]["phase_deg"] == 0.0
      and spool[0]["lap_s"] == 0.0, spool[0])
check("and the phase it adds is atan(w tau) at the axis's own frequency",
      all(abs(r["phase_deg"]
              - math.degrees(math.atan(2.0 * math.pi * r["axis_hz"] * r["tau_s"]))) < 1e-9
          for r in spool))
check("so the damping the valve gives falls as 1 / (1 + (w tau)^2), which halves at 1 / w",
      all(abs(r["zeta_eff"] - r["zeta"] / (1.0 + (2.0 * math.pi * r["axis_hz"] * r["tau_s"]) ** 2))
          < 1e-12 for r in spool)
      and any(abs(r["tau_s"] - 1.0 / (2.0 * math.pi * spool[0]["axis_hz"])) < 0.0005 for r in spool)
      and min(abs(r["zeta_eff"] - 0.5 * r["zeta"]) for r in spool) < 0.1)
check("and the lap becomes a time, -tau ln(1 - lap / travel), rather than a distance",
      all(abs(r["lap_s"] + r["tau_s"] * math.log(1.0 - r["lap_mm"] / 1000.0 / C.SPOOL_TRAVEL_M))
          < 1e-12 for r in spool), [(r["tau_s"], r["lap_s"]) for r in spool])
check("the README quotes the spool-lag table and the paragraph that reads it",
      C.spool_lag_markdown(C.spool_lag_rows()) in readme)

# --- the flow force as a spring ------------------------------------------------------------
_sg = C.spool_stability_rows()
check("zero pressure is zero gradient, and the gradient is the slope of the steady force",
      C.flow_force_gradient_n_per_m(0.0) == 0.0
      and abs(C.flow_force_gradient_n_per_m(100e5)
              - 2.0 * 0.62 * C.PORT_WIDTH_M * 100e5 * math.cos(math.radians(69.0))) < 1e-9)
#: the closed form against the steady force's own finite difference: the same model, two routes. The
#: flow has to be the orifice's own flow at each opening - holding it fixed instead would differentiate
#: the other branch and give the wrong sign
def _force_at_opening(x_m, dp_pa=100e5):
    area = C.PORT_WIDTH_M * x_m
    q = 0.62 * area * math.sqrt(2.0 * dp_pa / 850.0)
    return C.flow_force_n(q, area)


_h = 1e-7
_fd = (_force_at_opening(0.001 + _h) - _force_at_opening(0.001)) / _h
check("the gradient is the finite difference of the steady force, with the orifice's own flow at "
      "each opening",
      abs(_fd / C.flow_force_gradient_n_per_m(100e5) - 1.0) < 1e-5,
      (_fd, C.flow_force_gradient_n_per_m(100e5)))
check("a spring stiffer than the gradient is stable and one weaker is not",
      all(r["stable"] == (r["spring_n_mm"] * 1000.0 > C.flow_force_gradient_n_per_m(r["pressure_bar"] * 1e5))
          for r in _sg), [(r["spring_n_mm"], r["pressure_bar"], r["stable"]) for r in _sg])
check("the gradient is set by the pressure alone and not by the spring",
      len({round(r["gradient_n_mm"], 9) for r in _sg if r["pressure_bar"] == 100.0}) == 1)
check("the README quotes the gradient table and the paragraph that reads it",
      C.spool_stability_markdown(_sg) in readme)

# --- the flow force and the override -----------------------------------------------------
_ff = C.flow_force_rows()
check("zero flow is zero force and zero override",
      C.flow_force_n(0.0, 5e-6) == 0.0 and C.pressure_override_pa(0.0, 5e-6) == 0.0)
_q_own = 0.62 * 5e-6 * math.sqrt(2.0 * 100e5 / 850.0)
check("the two forms of the flow force are the same expression at the orifice's own flow",
      abs(C.flow_force_n(_q_own, 5e-6) - 2.0 * 0.62 * 5e-6 * 100e5 * math.cos(math.radians(69.0)))
      < 1e-12, (C.flow_force_n(_q_own, 5e-6), 2.0 * 0.62 * 5e-6 * 100e5))
#: cos(90 degrees) is 6.1e-17 in floating point rather than zero, so the tolerance is a nanonewton
#: and not zero - the control is that the force is nothing, not that the arithmetic is exact
check("a jet at ninety degrees to the axis pushes nothing along it",
      abs(C.flow_force_n(20.0 / 60000.0, 5e-6, jet_angle_deg=90.0)) < 1e-9,
      C.flow_force_n(20.0 / 60000.0, 5e-6, jet_angle_deg=90.0))
check("both the override and the force go as the square of the flow",
      abs(C.pressure_override_pa(2 * 20.0 / 60000.0, 5e-6)
          / C.pressure_override_pa(20.0 / 60000.0, 5e-6) - 4.0) < 1e-12
      and abs(C.flow_force_n(2 * 20.0 / 60000.0, 5e-6)
              / C.flow_force_n(20.0 / 60000.0, 5e-6) - 4.0) < 1e-12)
check("doubling the port quarters the override and halves the force",
      abs(C.pressure_override_pa(20.0 / 60000.0, 10e-6)
          / C.pressure_override_pa(20.0 / 60000.0, 5e-6) - 0.25) < 1e-12
      and abs(C.flow_force_n(20.0 / 60000.0, 10e-6)
              / C.flow_force_n(20.0 / 60000.0, 5e-6) - 0.5) < 1e-12)
check("the README quotes the flow-force table and the paragraph that reads it",
      C.flow_force_markdown(_ff) in readme)

# --- the regenerated circuit ----------------------------------------------------------------
_rg = C.regenerative_rows()
check("the regenerated spring is beta A^2 / V with the rod's area and both sides' oil",
      all(abs(r["k_regen_mn_m"] * 1e6 - C.BETA_PA * C.rod_area_m2() ** 2
              / (C.piston_area_m2(0.050, 0.0) * (r["position_mm"] / 1000.0 + 0.010)
                 + C.piston_area_m2(0.050, 0.030) * (0.200 - r["position_mm"] / 1000.0 + 0.010)))
          < 1e-6 for r in _rg))
check("the plain column is the two-volume table's own annulus-to-tank number, row for row",
      all(abs(r["k_plain_mn_m"] * 1e6 - C.two_volume_stiffness_n_per_m(
              r["position_mm"] / 1000.0, rod_side_open=True)) < 1e-9 for r in _rg))
check("the regenerated circuit holds the rod's share of the force and pushes at the bore's",
      all(abs(r["force_regen_kn"] / r["force_plain_kn"]
              - C.rod_area_m2() / C.piston_area_m2(0.050, 0.0)) < 1e-12 for r in _rg))
check("the oil the two sides share grows by exactly the rod's area times the stroke",
      abs((_rg[-1]["shared_cm3"] - _rg[0]["shared_cm3"]) - 1e6 * C.rod_area_m2() * 0.200) < 1e-9)
check("the regenerated axis is softer everywhere, and least so at the rod end",
      all(r["softer"] > 1.0 for r in _rg)
      and all(b["softer"] < a["softer"] for a, b in zip(_rg, _rg[1:])))
check("its frequency barely moves while the plain one's moves four and a half times",
      _rg[0]["hz_regen"] / _rg[-1]["hz_regen"] < 1.3
      and _rg[0]["hz_plain"] / _rg[-1]["hz_plain"] > 4.0,
      (_rg[0]["hz_regen"] / _rg[-1]["hz_regen"], _rg[0]["hz_plain"] / _rg[-1]["hz_plain"]))
check("the same valve on the softer spring is the better damped axis, at every position",
      all(r["zeta_regen"] > r["zeta_plain"] for r in _rg))
check("with no rod there is no regenerated circuit: the spring and the force both go to nothing",
      C.regenerative_stiffness_n_per_m(0.1, rod_m=1e-7) < 1e-6
      and C.regeneration_force_n(100e5, rod_m=1e-7) < 1e-6)
check("the README quotes the regenerated table and the paragraphs that read it",
      C.regenerative_markdown(_rg) in readme)

#: the back-pressured circuit: the closed form has to satisfy the equations it was solved from
_back = C.back_pressured_speed_m_s(0.001, 0.002, 5000.0)
_a1 = C.piston_area_m2()
_a2 = C.piston_area_m2(rod_m=C.ROD_M)
check("both orifice equations hold on the closed-form answer, and so does the force balance",
      abs(_back["flow_m3_s"] - C.valve_flow_m3_s(0.001, C.BACK_SUPPLY_PA - _back["p1_pa"])) < 1e-12
      and abs(_back["flow_m3_s"] - C.valve_flow_m3_s(0.002, _back["p2_pa"] - C.BACK_TANK_PA)) < 1e-12
      and abs(_a1 * _back["p1_pa"] - _a2 * _back["p2_pa"] - 5000.0) < 1e-6,
      (_back["flow_m3_s"], _back["p1_pa"], _back["p2_pa"]))
_open = C.back_pressured_speed_m_s(0.001, 1.0, 5000.0)
check("a return valve opened towards a pipe takes the rod side to the tank and the speed with it",
      _open["p2_pa"] < 100.0 and abs(_open["speed_m_s"] / _back["speed_m_s"] - 1.0) < 0.30,
      (_open["p2_pa"], _open["speed_m_s"], _back["speed_m_s"]))
_stall = C.back_pressured_speed_m_s(0.001, 0.002, 1.0e6)
check("a load past the stall force is refused as a stall rather than answered with a speed",
      _stall["stalled"] and _stall["speed_m_s"] == 0.0, _stall)

#: every count the README states, not one string: the README carries one today, and a second one
#: added later would otherwise sit unchecked while this one kept matching.
_quoted = [int(m) for m in re.findall(r"(\d+) checks", readme)]
check("every count of checks the README states is the number this file runs",
      bool(_quoted) and all(q == ran[0] + 1 for q in _quoted), _quoted)

print("all %d checks passed" % ran[0])
