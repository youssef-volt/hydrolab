"""Every number in the README, computed here: python3 bench.py rewrites the tables and the page."""
import json
import math
import pathlib

from hydrolab import cylinder as C

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / "results"
DOCS = HERE / "docs"

PRESSURES_BAR = (25.0, 50.0, 100.0, 160.0)
MASSES_KG = (10.0, 50.0, 200.0)
OPENINGS_MM = (0.2, 0.5, 2.0)


def force_rows(pressures_bar=PRESSURES_BAR, bore_m=C.BORE_M, rod_m=C.ROD_M):
    a_full = C.piston_area_m2(bore_m, 0.0)
    a_ann = C.piston_area_m2(bore_m, rod_m)
    rows = []
    for p in pressures_bar:
        rows.append({"pressure_bar": p, "area_cm2": 1e4 * a_full,
                     "push_kn": C.force_n(p * 1e5, a_full) / 1000.0,
                     "pull_kn": C.force_n(p * 1e5, a_ann) / 1000.0,
                     "annulus_cm2": 1e4 * a_ann, "annulus_over_bore": a_ann / a_full})
    return rows


def force_markdown(rows) -> str:
    out = ["| pressure | bore area | push | annulus area | pull | annulus over bore |",
           "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f bar | %.2f cm2 | %.2f kN | %.2f cm2 | %.2f kN | %.3f |" % (
            r["pressure_bar"], r["area_cm2"], r["push_kn"], r["annulus_cm2"], r["pull_kn"],
            r["annulus_over_bore"]))
    return "\n".join(out)


def speed_rows(flows_lpm=(2.0, 5.0, 10.0, 20.0), bore_m=C.BORE_M, rod_m=C.ROD_M):
    a_full = C.piston_area_m2(bore_m, 0.0)
    a_ann = C.piston_area_m2(bore_m, rod_m)
    rows = []
    for q in flows_lpm:
        q_m3 = q / 60000.0
        rows.append({"flow_lpm": q, "extend_mm_s": 1000.0 * C.speed_m_s(q_m3, a_full),
                     "retract_mm_s": 1000.0 * C.speed_m_s(q_m3, a_ann),
                     "ratio": a_full / a_ann})
    return rows


def speed_markdown(rows) -> str:
    out = ["| flow | extend | retract | retract over extend |", "| ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f L/min | %.1f mm/s | %.1f mm/s | %.2f |" % (
            r["flow_lpm"], r["extend_mm_s"], r["retract_mm_s"], r["ratio"]))
    return "\n".join(out)


BACK_PRESSURES_BAR = (0.0, 25.0, 50.0, 100.0)


def differential_rows(pressure_bar=100.0, back_bars=BACK_PRESSURES_BAR,
                      bore_m=C.BORE_M, rod_m=C.ROD_M):
    """What the rod side's pressure takes off the push, up to the back pressure that stalls it."""
    p = pressure_bar * 1e5
    a_full = C.piston_area_m2(bore_m, 0.0)
    a_ann = C.piston_area_m2(bore_m, rod_m)
    push = C.force_n(p, a_full)
    rows = []
    for back in list(back_bars) + [C.stall_back_pressure_pa(p, bore_m, rod_m) / 1e5]:
        net = C.differential_force_n(p, back * 1e5, bore_m, rod_m)
        rows.append({"back_bar": back, "net_extend_kn": net / 1000.0,
                     "net_retract_kn": (C.force_n(p, a_ann) - C.force_n(back * 1e5, a_full))
                     / 1000.0,
                     "share": net / push,
                     "stall": abs(net) < 1e-9 * max(push, 1.0)})
    return rows


def differential_markdown(rows, pressure_bar=100.0) -> str:
    out = ["| back pressure on the rod side | net extending force | of the push | retracting force with the same pressure behind it |",
           "| ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.2f bar | %.2f kN | %.1f%% | %.2f kN |" % (
            r["back_bar"], r["net_extend_kn"], 100.0 * r["share"], r["net_retract_kn"]))
    return "\n".join(out)


def regeneration_rows(flows_lpm=(2.0, 5.0, 10.0, 20.0), pressure_bar=100.0,
                      bore_m=C.BORE_M, rod_m=C.ROD_M):
    """The regenerated circuit: the annulus oil fed back into the bore, so the rod's area moves."""
    p = pressure_bar * 1e5
    a_full = C.piston_area_m2(bore_m, 0.0)
    a_rod = C.rod_area_m2(bore_m, rod_m)
    rows = []
    for q in flows_lpm:
        q_m3 = q / 60000.0
        plain = C.speed_m_s(q_m3, a_full)
        regen = C.regeneration_speed_m_s(q_m3, bore_m, rod_m)
        rows.append({"flow_lpm": q, "extend_mm_s": 1000.0 * plain,
                     "regen_mm_s": 1000.0 * regen, "speed_ratio": regen / plain,
                     "regen_kn": C.regeneration_force_n(p, bore_m, rod_m) / 1000.0,
                     "push_kn": C.force_n(p, a_full) / 1000.0,
                     "force_share": a_rod / a_full})
    return rows


def regeneration_markdown(rows) -> str:
    out = ["| flow | extending | regenerating | faster by | force regenerating | force pushing | of the push |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f L/min | %.1f mm/s | %.1f mm/s | %.2f | %.2f kN | %.2f kN | %.1f%% |" % (
            r["flow_lpm"], r["extend_mm_s"], r["regen_mm_s"], r["speed_ratio"], r["regen_kn"],
            r["push_kn"], 100.0 * r["force_share"]))
    return "\n".join(out)


def stiffness_rows(masses_kg=MASSES_KG, bore_m=C.BORE_M, rod_m=C.ROD_M,
                   stroke_m=C.STROKE_M, dead_m=0.010):
    a = C.piston_area_m2(bore_m, rod_m)
    v = C.trapped_volume_m3(a, stroke_m, dead_m)
    k = C.hydraulic_stiffness_n_per_m(a, v)
    rows = []
    for m in masses_kg:
        rows.append({"mass_kg": m, "volume_cm3": 1e6 * v, "stiffness_mn_m": k / 1e6,
                     "hz": C.natural_hz(k, m)})
    return rows


def stiffness_markdown(rows) -> str:
    out = ["| mass on the rod | trapped oil | oil spring | frequency |",
           "| ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f kg | %.1f cm3 | %.2f MN/m | %.1f Hz |" % (
            r["mass_kg"], r["volume_cm3"], r["stiffness_mn_m"], r["hz"]))
    return "\n".join(out)



#: masses hung on a vertical axis, kg, over the published 50 kg load: the weight sets the pressure the
#: oil's spring is linearised about, so the sweep is what says whether gravity matters and through what
#: it matters. Supplied, and the row a real axis sits on is the reader's
HANGING_MASSES = (0.0, 100.0, 250.0, 500.0)
#: entrained air by volume. It is the only route from the load to the spring: a bulk modulus that does
#: not fall with pressure makes the stiffness independent of the pressure, and then the weight changes
#: only the mass the spring carries
HANGING_AIR_FRACTIONS = (0.0, 0.01)


def hanging_load_rows(masses=HANGING_MASSES, air_fractions=HANGING_AIR_FRACTIONS,
                      base_mass_kg: float = 50.0, bore_m=C.BORE_M, rod_m=C.ROD_M,
                      stroke_m=C.STROKE_M, dead_m=0.010):
    """A vertical axis, where the load's own weight sets the pressure the stiffness is about.

    The Limits say the load is a mass on a spring with "no gravity". A hanging load is not only a
    force: it pressurises the oil it stands on, and the oil's bulk modulus falls with pressure through
    whatever gas is entrained in it, so the spring the mass sits on depends on the mass. This sweeps
    the hanging load at two air contents, and the no-air column is the control - there the spring must
    not move at all, because nothing about it is pressure-dependent, and the frequency then falls only
    because the mass rose.

    The pressure used is the one the weight makes on the bore side, ``(M + m) g / A``, which is what a
    vertical axis holding still has in the trapped volume.
    """
    a = C.piston_area_m2(bore_m, 0.0)
    v = C.trapped_volume_m3(a, stroke_m, dead_m)
    rows = []
    for extra in masses:
        mass = base_mass_kg + extra
        pressure = mass * 9.80665 / a
        for air in air_fractions:
            beta = C.effective_bulk_modulus_pa(pressure, air)
            k = C.hydraulic_stiffness_n_per_m(a, v, beta)
            rows.append({"extra_kg": extra, "mass_kg": mass, "pressure_bar": pressure / 1e5,
                         "air_fraction": air, "beta_gpa": beta / 1e9,
                         "stiffness_mn_m": k / 1e6, "hz": C.natural_hz(k, mass)})
    return rows


def hanging_load_markdown(rows) -> str:
    out = ["| load hung on the rod | mass the spring carries | pressure it stands on | entrained air"
           " | effective bulk modulus | the oil's spring | frequency |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f kg | %.0f kg | %.1f bar | %.0f%% | %.2f GPa | %.2f MN/m | %.1f Hz |" % (
            r["extra_kg"], r["mass_kg"], r["pressure_bar"], 100.0 * r["air_fraction"],
            r["beta_gpa"], r["stiffness_mn_m"], r["hz"]))
    return "\n".join(out)


def two_volume_rows(positions=(0.0, 0.25, 0.5, 0.75, 1.0), mass_kg=50.0, bore_m=C.BORE_M,
                    rod_m=C.ROD_M, stroke_m=C.STROKE_M, dead_m=0.010):
    """The axis's frequency along the stroke, with both sides of the piston trapped.

    The Limits say the dynamics are one volume at one pressure, and the table above is that volume:
    the annulus, at the whole stroke's worth of oil, at every position. Both faces of a differential
    cylinder have oil on them and both resist the same displacement, so the springs are in parallel and
    each is ``beta A / length`` - which makes the axis position-dependent, and stiffest at whichever end
    has the smaller volume behind it. The last two columns are the control: the annulus ported to tank,
    which is the one-volume model with the bore's area, and the two should agree at the ends where the
    bore dominates and part company in the middle where it does not.
    """
    a_b = C.piston_area_m2(bore_m, 0.0)
    a_r = C.piston_area_m2(bore_m, rod_m)
    rows = []
    for frac in positions:
        x = frac * stroke_m
        k2 = C.two_volume_stiffness_n_per_m(x, bore_m=bore_m, rod_m=rod_m, stroke_m=stroke_m,
                                            dead_m=dead_m)
        k1 = C.two_volume_stiffness_n_per_m(x, bore_m=bore_m, rod_m=rod_m, stroke_m=stroke_m,
                                            dead_m=dead_m, rod_side_open=True)
        rows.append({"position_mm": 1000.0 * x,
                     "v_bore_cm3": 1e6 * a_b * (x + dead_m),
                     "v_rod_cm3": 1e6 * a_r * (stroke_m - x + dead_m),
                     "k_two_mn_m": k2 / 1e6, "hz_two": C.natural_hz(k2, mass_kg),
                     "k_bore_mn_m": k1 / 1e6, "hz_bore": C.natural_hz(k1, mass_kg)})
    return rows


def two_volume_table(rows) -> str:
    """The table on its own: a page that renders it as html cannot take a paragraph in the same string."""
    out = ["| piston at | bore-side oil | annulus oil | the axis, both sides | frequency | the same with the annulus to tank | frequency |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f mm | %.1f cm3 | %.1f cm3 | %.2f MN/m | %.1f Hz | %.2f MN/m | %.1f Hz |" % (
            r["position_mm"], r["v_bore_cm3"], r["v_rod_cm3"], r["k_two_mn_m"], r["hz_two"],
            r["k_bore_mn_m"], r["hz_bore"]))
    return "\n".join(out)


def two_volume_markdown(rows) -> str:
    import textwrap
    out = [two_volume_table(rows), ""]
    mid = min(rows, key=lambda r: abs(r["position_mm"] - 100.0))
    cap = max(rows, key=lambda r: -r["position_mm"])
    rod_end = max(rows, key=lambda r: r["position_mm"])
    #: the single-volume number the table above quotes, computed here rather than copied into the
    #: sentence: the annulus, at the whole stroke's worth of oil
    _a = C.piston_area_m2(C.BORE_M, C.ROD_M)
    single_hz = C.natural_hz(C.hydraulic_stiffness_n_per_m(_a, C.trapped_volume_m3(_a)), 50.0)
    out.append(textwrap.fill(
        "The axis is stiffest at its ends and softest in the middle: %.1f Hz at mid-stroke, %.1f at the "
        "cap end and %.1f at the rod end, against the %.1f Hz the annulus alone gives in the table "
        "above. Both faces hold oil and both resist the same displacement, so the springs are in "
        "parallel and each one is ``beta A / length`` - which is why the frequency is a function of "
        "where the piston is and not a property of the cylinder. Porting the annulus to tank is the "
        "control, and it says where the difference comes from: at mid-stroke the bore alone gives %.1f Hz "
        "against %.1f because the annulus is carrying a real share of it, while at the cap end the two "
        "are within two per cent of each other because the annulus has been squeezed to nothing and the "
        "bore side is the whole spring. So the single number above is neither the top nor the bottom of "
        "this one, and a designer who sizes a servo axis from it is %.1f times off at mid-stroke."
        % (mid["hz_two"], cap["hz_two"], rod_end["hz_two"], single_hz,
           mid["hz_bore"], mid["hz_two"], mid["hz_two"] / single_hz), width=92))
    return "\n".join(out)


def damping_rows(openings_mm=OPENINGS_MM, pressures_bar=(50.0, 100.0, 200.0), mass_kg=50.0,
                 bore_m=C.BORE_M, rod_m=C.ROD_M):
    a = C.piston_area_m2(bore_m, rod_m)
    v = C.trapped_volume_m3(a)
    rows = []
    for x in openings_mm:
        for p in pressures_bar:
            g = C.pressure_flow_coeff_m3_s_pa(x / 1000.0, p * 1e5)
            rows.append({"opening_mm": x, "pressure_bar": p,
                         "flow_lpm": 60000.0 * C.valve_flow_m3_s(x / 1000.0, p * 1e5),
                         "coeff": g,
                         "zeta": C.damping_ratio(a, v, mass_kg, g)})
    return rows


def damping_markdown(rows) -> str:
    out = ["| spool opening | pressure | flow | pressure-flow coefficient | damping ratio |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f mm | %.0f bar | %.1f L/min | %.3e m3/s/Pa | %.2f |" % (
            r["opening_mm"], r["pressure_bar"], r["flow_lpm"], r["coeff"], r["zeta"]))
    return "\n".join(out)


def air_rows(air_fractions=(0.0, 0.005, 0.01, 0.02, 0.05), pressure_bar=100.0, mass_kg=50.0,
             opening_mm=2.0, bore_m=C.BORE_M, rod_m=C.ROD_M) -> list[dict]:
    """What entrained air does to the oil's spring, the frequency and the valve's damping.

    The Limits say a real oil's bulk modulus falls with entrained air, that the effect is worth a
    factor of two, and that it is not in here at all. It is in now: the gas and the oil are
    compliances in parallel, and every number downstream of the bulk modulus moves with it - the
    spring, the frequency, and the damping ratio, which goes the other way because it divides by the
    square root of the same spring.
    """
    area = C.piston_area_m2(bore_m, rod_m)
    volume = C.trapped_volume_m3(area)
    pressure = pressure_bar * 1e5
    coeff = C.pressure_flow_coeff_m3_s_pa(opening_mm * 1e-3, pressure)
    rows = []
    for a in air_fractions:
        beta = C.effective_bulk_modulus_pa(pressure, a)
        k = C.hydraulic_stiffness_n_per_m(area, volume, beta)
        rows.append({"air_fraction": a, "bulk_modulus_pa": beta, "stiffness_n_per_m": k,
                     "frequency_hz": C.natural_hz(k, mass_kg),
                     "damping_ratio": C.damping_ratio(area, volume, mass_kg, coeff, beta)})
    return rows


def leak_rows(clearances_um=(1.0, 2.0, 5.0, 10.0, 20.0), pressure_bar=100.0, mass_kg=50.0,
              bore_m=C.BORE_M, rod_m=C.ROD_M, land_m=0.010, opening_mm=2.0) -> list[dict]:
    """What the piston seal's clearance leaks, and whether it can damp the load on its own.

    The Limits say there is no leakage past the piston seal. There is now: laminar flow in the
    annulus between seal and bore, `pi D h^3 dp / (12 mu L)`, which is the second way out of the
    trapped volume and the only one that is open when the valve is shut. The clearance is the
    supplied number nobody measures once the cylinder is assembled, so it is swept.
    """
    area = C.piston_area_m2(bore_m, rod_m)
    volume = C.trapped_volume_m3(area)
    pressure = pressure_bar * 1e5
    valve = C.pressure_flow_coeff_m3_s_pa(opening_mm * 1e-3, pressure)
    rows = []
    for h_um in clearances_um:
        h = h_um * 1e-6
        flow = C.seal_leak_m3_s(pressure, h, bore_m=bore_m, land_m=land_m)
        coeff = C.seal_coeff_m3_s_pa(h, bore_m=bore_m, land_m=land_m)
        rows.append({"clearance_um": h_um, "pressure_bar": pressure_bar,
                     "flow_ul_s": 1e9 * flow,
                     "creep_mm_h": 3.6e6 * C.speed_m_s(flow, area),
                     "coeff": coeff, "valve_coeff": valve, "share": coeff / valve,
                     "zeta": C.damping_ratio(area, volume, mass_kg, coeff)})
    return rows


def leak_markdown(rows) -> str:
    out = ["| seal clearance | leakage at 100 bar | piston creep | share of the valve's flow coefficient | damping ratio on the seal alone |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f um | %.2f uL/s | %.2f mm/h | %.4f%% | %.0f |" % (
            r["clearance_um"], r["flow_ul_s"], r["creep_mm_h"], 100.0 * r["share"], r["zeta"]))
    return "\n".join(out)


def air_markdown(rows) -> str:
    out = ["| air in the oil, by volume | effective bulk modulus | oil spring | frequency | damping ratio |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f%% | %.2f GPa | %.2f MN/m | %.1f Hz | %.2f |" % (
            100.0 * r["air_fraction"], r["bulk_modulus_pa"] / 1e9,
            r["stiffness_n_per_m"] / 1e6, r["frequency_hz"], r["damping_ratio"]))
    return "\n".join(out)


HOSE_MODULI_MPA = (10.0, 100.0, 1000.0, 10000.0, 30000.0)


def hose_rows(moduli_mpa=HOSE_MODULI_MPA, length_m=1.0, pressure_bar=100.0, mass_kg=50.0,
              opening_mm=2.0, bore_m=C.BORE_M, rod_m=C.ROD_M) -> list[dict]:
    """What the hose's wall adds to the compliance, and what that costs the axis.

    The Limits said there was no hose capacitance. There is: the wall moves, the bore grows with it,
    and a thin-walled tube gives ``dV/dp = V_h D (1 - nu^2) / (t E)`` - a capacitance in the same
    units as the oil's, so the two add. The wall modulus is the number that decides whether the hose
    matters at all, and on a real hose it is the braid's modulus rather than the rubber's, so it is
    swept from a plain rubber tube to the braided wall.
    """
    area = C.piston_area_m2(bore_m, rod_m)
    volume = C.trapped_volume_m3(area)
    oil = C.oil_compliance_m3_pa(volume)
    coeff = C.pressure_flow_coeff_m3_s_pa(opening_mm * 1e-3, pressure_bar * 1e5)
    rows = []
    for e_mpa in moduli_mpa:
        wall = C.hose_compliance_m3_pa(length_m, modulus_pa=e_mpa * 1e6)
        total = oil + wall
        beta = C.equivalent_bulk_modulus_pa(volume, total)
        k = C.stiffness_from_compliance_n_per_m(area, total)
        rows.append({"modulus_mpa": e_mpa, "length_m": length_m, "oil_compliance": oil,
                     "wall_compliance": wall, "ratio": wall / oil,
                     "bulk_modulus_pa": beta, "stiffness_n_per_m": k,
                     "frequency_hz": C.natural_hz(k, mass_kg),
                     "damping_ratio": C.damping_ratio(area, volume, mass_kg, coeff, beta)})
    return rows


#: hose lengths the line table walks, metres: from a short run to a real installation
HOSE_LENGTHS = (0.5, 1.0, 2.0, 4.0)


def hose_line_rows(lengths=HOSE_LENGTHS, pressure_bar=100.0, mass_kg=50.0,
                   modulus_mpa=30.0e3, bore_m=C.BORE_M, rod_m=C.ROD_M) -> list[dict]:
    """The hose as a line, against the hose as a capacitance.

    The Limits say the hose "enters as a lumped capacitance, so a line whose quarter wave is near the
    axis frequency is not modelled". That is true and it is not the whole of it: a lumped capacitance
    has the hose's compliance and none of the oil's mass inside the hose, and the mass is a series
    inertance that lowers the axis whether or not the quarter wave is anywhere near it. This walks the
    length and reports both, with the quarter wave beside them so the reader can see how far from it
    the disagreement starts.
    """
    area = C.piston_area_m2(bore_m, rod_m)
    volume = C.trapped_volume_m3(area)
    oil = C.oil_compliance_m3_pa(volume)
    rows = []
    for length in lengths:
        wall = C.hose_compliance_m3_pa(length, modulus_pa=modulus_mpa * 1e6)
        total = oil + wall
        k = C.stiffness_from_compliance_n_per_m(area, total)
        lumped = C.natural_hz(k, mass_kg)
        line = C.line_resonance_hz(length, area, volume, mass_kg, bore_m=C.HOSE_BORE_M)
        quarter = math.sqrt(C.BETA_PA / C.RHO_KG_M3) / (4.0 * length)
        rows.append({"length_m": length, "lumped_hz": lumped, "line_hz": line,
                     "lumped_over_line": lumped / line, "quarter_wave_hz": quarter,
                     "quarter_wave_over_axis": quarter / line,
                     "hose_inertance_kg": C.RHO_KG_M3 * length * math.pi
                     * (0.5 * C.HOSE_BORE_M) ** 2})
    return rows


def hose_line_table(rows) -> str:
    """The table on its own: a page that renders it as html cannot take a paragraph in the same string."""
    out = ["| hose length | lumped capacitance | as a line | lumped over line | quarter wave |"
           " the hose's own oil |",
           "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f m | %.2f Hz | %.2f Hz | %.3f | %.0f Hz | %.2f kg |" % (
            r["length_m"], r["lumped_hz"], r["line_hz"], r["lumped_over_line"],
            r["quarter_wave_hz"], r["hose_inertance_kg"]))
    return "\n".join(out)


def hose_line_note(rows) -> str:
    import textwrap
    first, last = rows[0], rows[-1]
    return textwrap.fill(
        "The lumped model is not wrong only near the quarter wave. At %.1f m the two agree to %.0f%%, "
        "at %.1f m the lumped one is %.0f%% high, and by %.1f m it is %.0f%% high while the quarter "
        "wave is still %.1f times the axis frequency. What the lumped model leaves out is the mass of "
        "oil in the hose - %.2f kg at %.1f m - which is a series inertance, and a series inertance "
        "lowers a resonance the way an added mass always does. So the Limits' sentence needs one "
        "qualifier: it is not only a line whose quarter wave is near the axis that is unmodelled, it "
        "is any line long enough for its oil to weigh something." % (
            first["length_m"], 100.0 * (first["lumped_over_line"] - 1.0), 1.0,
            100.0 * (rows[1]["lumped_over_line"] - 1.0), last["length_m"],
            100.0 * (last["lumped_over_line"] - 1.0), last["quarter_wave_over_axis"],
            last["hose_inertance_kg"], last["length_m"]), width=92)


def hose_line_markdown(rows) -> str:
    """The table and the paragraph under it, which is what the README block carries."""
    return hose_line_table(rows) + "\n\n" + hose_line_note(rows)


def hose_markdown(rows) -> str:
    out = ["| the wall's hoop modulus | the hose's compliance over the oil's | equivalent bulk modulus | oil spring | frequency | damping ratio |",
           "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f MPa | %.4g | %.3f GPa | %.2f MN/m | %.1f Hz | %.2f |" % (
            r["modulus_mpa"], r["ratio"], r["bulk_modulus_pa"] / 1e9,
            r["stiffness_n_per_m"] / 1e6, r["frequency_hz"], r["damping_ratio"]))
    return "\n".join(out)


def replace_block(name, text):
    path = HERE / "README.md"
    if not path.exists():
        return
    src = path.read_text()
    start, end = "<!-- %s:start -->" % name, "<!-- %s:end -->" % name
    if start not in src or end not in src:
        return
    i = src.index(start) + len(start)
    j = src.index(end)
    path.write_text(src[:i] + "\n" + text.strip() + "\n" + src[j:])


def page(force, speed, diff, regen, stiff, damp, air, leak, hose, line, two, lap, flow, grad,
         regenstiff, back):
    DOCS.mkdir(exist_ok=True)
    css = ("body{font-family:system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 1rem;"
           "line-height:1.5;color:#16181d}h1{font-size:1.6rem}h2{font-size:1.1rem;margin-top:2rem}"
           "table{border-collapse:collapse;width:100%;font-size:.9rem;margin:1rem 0}"
           "th,td{border-bottom:1px solid #e3e5ea;padding:.35rem .5rem;text-align:right}"
           "th:first-child,td:first-child{text-align:left}")
    # tables as html
    def to_html(md):
        #: the table ends at the first line that is not a row - a paragraph after it is prose for the
        #: README, and letting it through puts paragraphs into the page as table rows (the check that
        #: every <tr> has more than one cell catches exactly that)
        rows = []
        for line in md.strip().splitlines():
            if not line.strip():
                continue
            if not line.startswith("|"):
                break
            rows.append(line)
        out = ["<table><thead><tr>"]
        for cell in rows[0].strip("|").split("|"):
            out.append("<th>%s</th>" % cell.strip())
        out.append("</tr></thead><tbody>")
        for row in rows[2:]:
            out.append("<tr>")
            for cell in row.strip("|").split("|"):
                out.append("<td>%s</td>" % cell.strip())
            out.append("</tr>")
        out.append("</tbody></table>")
        return "".join(out)
    html = ["<!doctype html><meta charset='utf-8'><title>Hydrolab</title><style>%s</style>" % css,
            "<h1>Hydrolab</h1>",
            "<p>A cylinder and the valve that feeds it: what it pushes, how fast, how stiff the oil "
            "and the hose make it, and what the valve's opening does to the damping.</p>",
            "<h2>Force</h2>", to_html(force_markdown(force)),
            "<h2>Speed</h2>", to_html(speed_markdown(speed)),
            "<h2>The other side of the piston</h2>", to_html(differential_markdown(diff)),
            to_html(regeneration_markdown(regen)),
            "<h2>The oil's own spring</h2>", to_html(stiffness_markdown(stiff)),
            "<h2>Both sides of the piston</h2>", to_html(two_volume_table(two)),
            "<h2>A regenerated circuit, which is soft as well as fast</h2>",
            to_html(C.regenerative_markdown(regenstiff)),
            "<h2>The valve is the damper</h2>", to_html(damping_markdown(damp)),
            "<h2>Air in the oil</h2>", to_html(air_markdown(air)),
            "<h2>The seal's clearance</h2>", to_html(leak_markdown(leak)),
            "<h2>The hose between the valve and the cylinder</h2>", to_html(hose_markdown(hose)),
            "<h2>The hose as a line, which is not only a quarter-wave question</h2>",
            to_html(hose_line_table(line)),
            "<h2>The spool's lap, which is a dead band before it is anything else</h2>",
            to_html(C.lap_table(lap)),
            "<h2>The spool's flow force, and the pressure override</h2>",
            to_html(C.flow_force_markdown(flow)),
            "<h2>The flow force as a spring, and the spool it can destabilise</h2>",
            to_html(C.spool_stability_markdown(grad)),
            "<h2>A valve on each side, which is a pressure neither of them chose</h2>",
            to_html(C.back_pressured_markdown(back))]
    (DOCS / "index.html").write_text("\n".join(html) + "\n")


def main():
    RES.mkdir(exist_ok=True)
    force = force_rows()
    speed = speed_rows()
    stiff = stiffness_rows()
    damp = damping_rows()
    replace_block("force", force_markdown(force))
    replace_block("speed", speed_markdown(speed))
    diff = differential_rows()
    regen = regeneration_rows()
    replace_block("differential", differential_markdown(diff) + "\n\n" + regeneration_markdown(regen))
    replace_block("stiffness", stiffness_markdown(stiff))
    two = two_volume_rows()
    replace_block("two_volume", two_volume_markdown(two))
    replace_block("damping", damping_markdown(damp))
    air = air_rows()
    replace_block("air", air_markdown(air))
    leak = leak_rows()
    replace_block("leak", leak_markdown(leak))
    hose = hose_rows()
    replace_block("hose", hose_markdown(hose))
    line = hose_line_rows()
    replace_block("hose_line", hose_line_markdown(line))
    lap = C.lap_rows()
    replace_block("lap", C.lap_markdown(lap))
    spool = C.spool_lag_rows()
    replace_block("spool_lag", C.spool_lag_markdown(spool))
    flow = C.flow_force_rows()
    replace_block("flow_force", C.flow_force_markdown(flow))
    grad = C.spool_stability_rows()
    replace_block("flow_gradient", C.spool_stability_markdown(grad))
    back = C.back_pressured_rows()
    replace_block("back_pressure", C.back_pressured_markdown(back))
    regenstiff = C.regenerative_rows()
    replace_block("regen_stiffness", C.regenerative_markdown(regenstiff))
    (RES / "bench.json").write_text(json.dumps(
        {"force": force, "speed": speed, "stiffness": stiff, "two_volume": two, "damping": damp,
         "air": air, "leak": leak, "hose": hose, "differential": diff,
         "regeneration": regen, "lap": lap, "spool_lag": spool, "flow_force": flow,
         "flow_gradient": grad, "regen_stiffness": regenstiff, "back_pressure": back}, indent=1))
    page(force, speed, diff, regen, stiff, damp, air, leak, hose, line, two, lap, flow, grad,
         regenstiff, back)
    print(force_markdown(force)); print(); print(speed_markdown(speed)); print()
    print(stiffness_markdown(stiff)); print(); print(damping_markdown(damp)); print()
    print(air_markdown(air)); print(); print(leak_markdown(leak)); print()
    print(hose_markdown(hose)); print(); print(C.lap_markdown(lap)); print()
    print(C.spool_lag_markdown(spool))


if __name__ == "__main__":
    main()
