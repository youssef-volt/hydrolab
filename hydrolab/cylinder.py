"""A differential-free single-rod cylinder: force, speed, stiffness and the valve that sets them.

Everything here is closed form and every constant is a plausible value for a small hydraulic press,
not a measurement. The four numbers a cylinder is chosen by:

    F = p A                    force at a pressure
    v = Q / A                  speed at a flow
    k = beta A^2 / V           the oil's own spring, with beta its bulk modulus
    w = sqrt(k / m)            the mass on it, and the frequency it rings at

and the valve, which is where the damping comes from: a critical-centre spool passes
``Q = Cd w x sqrt(2 dp / rho)``, so its flow gain is ``dQ/dx`` and the damping ratio of the load is
``c / (2 sqrt(k m))`` with ``c = dQ/dx A rho ... `` - the valve's own pressure-flow slope.
"""
import math

#: ISO VG 46 at 40 C: density and bulk modulus, both from the usual tables
RHO_KG_M3 = 850.0
BETA_PA = 1.6e9
#: and its viscosity at the same 40 C, which is what the seal's clearance works against
MU_PA_S = 0.046

#: a small press: 50 mm bore, 30 mm rod, 200 mm stroke
BORE_M = 0.050
ROD_M = 0.030
STROKE_M = 0.200


def piston_area_m2(bore_m: float = BORE_M, rod_m: float = 0.0) -> float:
    """Bore area, less the rod if the annulus side is asked for."""
    if bore_m <= 0.0:
        raise ValueError("a bore is positive")
    if rod_m < 0.0 or rod_m >= bore_m:
        raise ValueError("a rod is between nothing and the bore")
    return 0.25 * math.pi * (bore_m ** 2 - rod_m ** 2)


def rod_area_m2(bore_m: float = BORE_M, rod_m: float = ROD_M) -> float:
    """The rod's own cross-section, m2 - the area a regenerated circuit pushes on.

    It is also the difference between the two piston areas, which is why a regenerated cylinder is
    slow to push and quick to move: the oil it displaces from the annulus goes back into the bore, so
    the volume that has to be filled per millimetre of travel is the rod's, not the bore's.
    """
    if rod_m <= 0.0 or rod_m >= bore_m:
        raise ValueError("a rod is between nothing and the bore")
    return 0.25 * math.pi * rod_m ** 2


def differential_force_n(pressure_pa: float, back_pressure_pa: float,
                         bore_m: float = BORE_M, rod_m: float = ROD_M) -> float:
    """The net extending force with oil on both sides: ``p1 A1 - p2 A2``.

    The Force section sets the annulus to tank, which is one end of this and not the usual case: a
    cylinder pushing against a load through a valve or a restrictor has back pressure on the rod side,
    and it is subtracted from the area that is larger.
    """
    return (force_n(pressure_pa, piston_area_m2(bore_m, 0.0))
            - force_n(back_pressure_pa, piston_area_m2(bore_m, rod_m)))


def stall_back_pressure_pa(pressure_pa: float, bore_m: float = BORE_M,
                           rod_m: float = ROD_M) -> float:
    """The back pressure at which the net extending force is nothing: ``p1 A1 / A2``.

    It is the area ratio, so a 50 mm bore with a 30 mm rod stalls at 1.56 times its supply pressure -
    which is why a cylinder on a meter-out flow control can hold a load still with the pump running.
    """
    return pressure_pa * piston_area_m2(bore_m, 0.0) / piston_area_m2(bore_m, rod_m)


def regeneration_force_n(pressure_pa: float, bore_m: float = BORE_M,
                         rod_m: float = ROD_M) -> float:
    """Both sides on the supply: ``p (A1 - A2)``, which is the supply pressure on the rod's area."""
    return force_n(pressure_pa, rod_area_m2(bore_m, rod_m))


def regeneration_speed_m_s(flow_m3_s: float, bore_m: float = BORE_M,
                           rod_m: float = ROD_M) -> float:
    """``v = Q / A_rod``: the annulus oil joins the pump's flow, so the rod's area is what moves."""
    return speed_m_s(flow_m3_s, rod_area_m2(bore_m, rod_m))


def force_n(pressure_pa: float, area_m2: float) -> float:
    """F = p A, the whole of it."""
    return pressure_pa * area_m2


def pressure_for_n(force: float, area_m2: float) -> float:
    if area_m2 <= 0.0:
        raise ValueError("an area is positive")
    return force / area_m2


def speed_m_s(flow_m3_s: float, area_m2: float) -> float:
    """v = Q / A."""
    if area_m2 <= 0.0:
        raise ValueError("an area is positive")
    return flow_m3_s / area_m2


def flow_for_m_s(speed: float, area_m2: float) -> float:
    return speed * area_m2


def trapped_volume_m3(area_m2: float, stroke_m: float = STROKE_M, dead_m: float = 0.010) -> float:
    """Oil under pressure: the stroke's worth plus the port and the line to the valve."""
    return area_m2 * stroke_m + area_m2 * dead_m


def effective_bulk_modulus_pa(pressure_pa: float, air_fraction: float = 0.0,
                              beta_pa: float = BETA_PA) -> float:
    """The oil's bulk modulus with air entrained in it.

    Air is a gas and the oil is not. An isothermal bubble has a compressibility of ``1/p`` against the
    oil's ``1/beta``, so the mixture's compliances add in proportion to the volume each takes:

        1/beta_eff = 1/beta + air_fraction / p

    which is ``beta_eff = beta p / (p + air_fraction beta)``. At 100 bar one per cent of air by volume
    takes 1.6 GPa to 0.62 - a factor of two and a half from a per cent of something nobody put there.
    """
    if pressure_pa <= 0.0:
        raise ValueError("an absolute pressure is positive")
    if not 0.0 <= air_fraction < 1.0:
        raise ValueError("the air is a fraction of the volume")
    if air_fraction == 0.0:
        return beta_pa
    return beta_pa * pressure_pa / (pressure_pa + air_fraction * beta_pa)


def hydraulic_stiffness_n_per_m(area_m2: float, volume_m3: float, beta_pa: float = BETA_PA) -> float:
    """k = beta A^2 / V: the oil is a spring, and the area is what makes it a stiff one."""
    if volume_m3 <= 0.0:
        raise ValueError("a trapped volume is positive")
    return beta_pa * area_m2 ** 2 / volume_m3


def natural_hz(stiffness_n_per_m: float, mass_kg: float) -> float:
    """The frequency the load rings at on that spring."""
    if mass_kg <= 0.0:
        raise ValueError("a mass is positive")
    return math.sqrt(stiffness_n_per_m / mass_kg) / (2.0 * math.pi)


def valve_flow_m3_s(opening_m: float, dp_pa: float, width_m: float = 0.004,
                    cd: float = 0.62, rho: float = RHO_KG_M3) -> float:
    """Sharp-edged orifice: Q = Cd w x sqrt(2 dp / rho), with x the spool's opening."""
    if dp_pa <= 0.0 or opening_m <= 0.0:
        return 0.0
    return cd * width_m * opening_m * math.sqrt(2.0 * dp_pa / rho)


#: the spool openings the back-pressured section sweeps, m, and the pressures the circuit runs between
BACK_OPENINGS_M = (0.0002, 0.0005, 0.001, 0.002)
BACK_SUPPLY_PA = 100.0e5
BACK_TANK_PA = 0.0
#: the loads it sweeps, N: nothing, and half the stall force of the 50 mm bore at that supply
BACK_LOADS_N = (0.0, 10.0e3)


def back_pressured_speed_m_s(opening_in_m: float, opening_out_m: float, load_n: float = 0.0,
                             bore_m: float = BORE_M, rod_m: float = ROD_M,
                             supply_pa: float = BACK_SUPPLY_PA, tank_pa: float = BACK_TANK_PA,
                             width_m: float = 0.004, cd: float = 0.62,
                             rho: float = RHO_KG_M3) -> dict:
    """A cylinder with a valve on each side, solved in closed form.

    The Limits say the back-pressured circuit is missing: one valve on the inlet, so the rod side is
    whatever the return line happens to be. Put a second valve there and the two pressures are set by
    two orifices and the load at once, which is three equations in three unknowns:

        Q  = K_in  sqrt(2 (Ps - P1) / rho) = K_out sqrt(2 (P2 - Pt) / rho)
        P1 A1 - P2 A2 = F

    with ``K = cd w x``. Writing ``k = 2 K^2 / rho`` so that ``dp = Q^2 / k``, the two orifice
    equations give ``P1 = Ps - Q^2/k_in`` and ``P2 = Pt + Q^2/k_out``, and the force balance is then
    linear in ``Q^2``:

        Q = sqrt((A1 Ps - A2 Pt - F) / (A1/k_in + A2/k_out))

    The control is the open return valve: as ``k_out`` grows the second term vanishes, ``P2`` goes to
    the tank and the answer is the single-valve circuit the other sections compute.
    """
    if opening_in_m <= 0.0 or opening_out_m <= 0.0:
        raise ValueError("both valves have to be open")
    a1 = piston_area_m2(bore_m, 0.0)
    a2 = piston_area_m2(bore_m, rod_m)
    k_in = 2.0 * (cd * width_m * opening_in_m) ** 2 / rho
    k_out = 2.0 * (cd * width_m * opening_out_m) ** 2 / rho
    driving = a1 * supply_pa - a2 * tank_pa - load_n
    if driving <= 0.0:
        return {"flow_m3_s": 0.0, "speed_m_s": 0.0, "p1_pa": supply_pa, "p2_pa": tank_pa,
                "stalled": True}
    q2 = driving / (a1 / k_in + a2 / k_out)
    q = math.sqrt(q2)
    return {"flow_m3_s": q, "speed_m_s": q / a1, "p1_pa": supply_pa - q2 / k_in,
            "p2_pa": tank_pa + q2 / k_out, "stalled": False}


def back_pressured_rows(openings=BACK_OPENINGS_M, loads=BACK_LOADS_N,
                        return_opening_m: float = 0.002) -> list:
    """What a second valve costs in speed and puts back in pressure, swept over the inlet opening."""
    rows = []
    for load in loads:
        for opening in openings:
            two = back_pressured_speed_m_s(opening, return_opening_m, load)
            one = back_pressured_speed_m_s(opening, 1.0e6, load)     # a return valve that is a pipe
            rows.append({"opening_mm": 1000.0 * opening, "load_n": load,
                         "speed_mm_s": 1000.0 * two["speed_m_s"],
                         "p1_bar": two["p1_pa"] / 1e5, "p2_bar": two["p2_pa"] / 1e5,
                         "single_mm_s": 1000.0 * one["speed_m_s"],
                         "cost_pct": 100.0 * (1.0 - two["speed_m_s"] / one["speed_m_s"])
                         if one["speed_m_s"] > 0.0 else None,
                         "return_opening_mm": 1000.0 * return_opening_m})
    return rows


def back_pressured_markdown(rows) -> str:
    import textwrap
    out = ["| inlet opening (mm) | load (kN) | speed (mm/s) | inlet pressure (bar) "
           "| rod-side pressure (bar) | the same circuit with an open return (mm/s) | it costs |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.2f | %.0f | %.1f | %.1f | %.1f | %.1f | %s |"
                   % (r["opening_mm"], r["load_n"] / 1000.0, r["speed_mm_s"], r["p1_bar"],
                      r["p2_bar"], r["single_mm_s"],
                      "-" if r["cost_pct"] is None else "%.0f%%" % r["cost_pct"]))
    out.append("")
    widest = max(rows, key=lambda r: r["opening_mm"])
    out.append(textwrap.fill(
        "Two orifices in series do not halve the flow, and the table is the reason to care: the rod "
        "side is now at a pressure the load and the return valve choose between them, so the same "
        "inlet opening delivers less speed than it would against an open return - %.0f%% less at the "
        "widest opening here, with the rod side at %.0f bar where the single-valve circuit would "
        "have it at zero. The control is the closed form itself: widen the return valve towards a "
        "pipe and the rod-side pressure goes to the tank and the speed to the single-valve number, "
        "which is the check the suite holds."
        % (widest["cost_pct"] or 0.0, widest["p2_bar"]), width=92))
    return "\n".join(out)


def valve_gain_m2_s(opening_m: float, dp_pa: float, width_m: float = 0.004,
                    cd: float = 0.62, rho: float = RHO_KG_M3) -> float:
    """dQ/dx at that opening, m2/s per m of spool travel."""
    if dp_pa <= 0.0:
        return 0.0
    return cd * width_m * math.sqrt(2.0 * dp_pa / rho)


def pressure_flow_coeff_m3_s_pa(opening_m: float, dp_pa: float, width_m: float = 0.004,
                                 cd: float = 0.62, rho: float = RHO_KG_M3) -> float:
    """dQ/dp at a fixed opening: the valve's own damper, and the number the damping rides on.

    An orifice's flow goes as the square root of the pressure, so its slope is ``Q / (2 p)`` - the
    valve is a stiffer damper at low pressure and a softer one at high, which is the opposite of a
    viscous dashpot and the reason a hydraulic axis is livelier at pressure than at drain.
    """
    if dp_pa <= 0.0:
        return 0.0
    return valve_flow_m3_s(opening_m, dp_pa, width_m, cd, rho) / (2.0 * dp_pa)


def damping_ratio(area_m2: float, volume_m3: float, mass_kg: float, coeff_m3_s_pa: float,
                  beta_pa: float = BETA_PA) -> float:
    """The valve is the damper, and this is the ratio it gives the load.

    Moving the piston at ``v`` squeezes the trapped oil, and the valve lets that pressure out at
    ``Q = G p``: the pressure the movement makes is ``p = A v / G`` once the oil's own lag is fast, so
    the force on the load is ``A^2 v / G`` and the coefficient is ``c = A^2 / G``. Against the oil's
    spring,

        zeta = c / (2 sqrt(k m)) = A^2 / (2 G sqrt(k m))

    with ``G`` the pressure-flow coefficient above. Note what is not in it: the spool's position, once
    the operating point is fixed. The valve sets the damping by how far open it is at that point, not
    by how fast it moves.
    """
    k = hydraulic_stiffness_n_per_m(area_m2, volume_m3, beta_pa)
    if coeff_m3_s_pa <= 0.0:
        return float("inf")
    return area_m2 ** 2 / (2.0 * coeff_m3_s_pa * math.sqrt(k * mass_kg))


def seal_leak_m3_s(pressure_pa: float, clearance_m: float, bore_m: float = BORE_M,
                   land_m: float = 0.010, mu_pa_s: float = MU_PA_S) -> float:
    """What the piston seal's clearance leaks, as laminar flow in an annulus.

    A seal is not a seal: it is a ring with a radial clearance ``h`` over a land ``L``, and the oil
    crosses it as pressure-driven flow between two parallel surfaces of width ``pi D``:

        Q = pi D h^3 dp / (12 mu L)

    The cube is the whole story - a clearance doubled leaks eight times as much - and the length is
    the only thing in the denominator a designer can spend to stop it.
    """
    if clearance_m < 0.0:
        raise ValueError("a clearance is not negative")
    if land_m <= 0.0:
        raise ValueError("a land length is positive")
    if mu_pa_s <= 0.0:
        raise ValueError("a viscosity is positive")
    return math.pi * bore_m * clearance_m ** 3 * pressure_pa / (12.0 * mu_pa_s * land_m)


def seal_coeff_m3_s_pa(clearance_m: float, bore_m: float = BORE_M, land_m: float = 0.010,
                       mu_pa_s: float = MU_PA_S) -> float:
    """The seal's own pressure-flow slope, ``dQ/dp``, in the units the valve's damping uses.

    This is the second path out of the trapped volume, and unlike the valve it is always open. The
    question the section asks is whether it can damp the load on its own, so it goes into the same
    ``damping_ratio`` as the valve does.
    """
    if land_m <= 0.0:
        raise ValueError("a land length is positive")
    if mu_pa_s <= 0.0:
        raise ValueError("a viscosity is positive")
    return math.pi * bore_m * clearance_m ** 3 / (12.0 * mu_pa_s * land_m)


# --- the hose, which is the other compliance in the circuit -------------------------------
#: the line between the valve and the cylinder: 10 mm bore, a braided wall
HOSE_BORE_M = 0.010
HOSE_WALL_M = 0.0037
#: The hoop-direction modulus of that wall, and it is the braid's rather than the rubber's: two
#: layers of 0.4 mm wire at 70% coverage on 200 GPa is an ``E t`` of 1.12e8 N/m, which over a 3.7 mm
#: wall is 30 GPa. The rubber on its own is three thousand times softer than that.
HOSE_MODULUS_PA = 30.0e9
#: rubber is very nearly incompressible
HOSE_POISSON = 0.5


def hose_volume_m3(length_m: float, bore_m: float = HOSE_BORE_M) -> float:
    """The oil the line holds, which is the volume that expands."""
    if length_m < 0.0:
        raise ValueError("a hose length is not negative")
    if bore_m <= 0.0:
        raise ValueError("a bore is positive")
    return 0.25 * math.pi * bore_m ** 2 * length_m


def line_resonance_hz(length_m: float, piston_area_m2: float, volume_m3: float,
                      mass_kg: float, beta_pa: float = BETA_PA, rho_kg_m3: float = RHO_KG_M3,
                      bore_m: float = HOSE_BORE_M) -> float:
    """The axis frequency with the hose as a line rather than a lumped capacitance.

    A lumped hose is one spring; a real one is a distributed one, and at a quarter of a wavelength it
    stops behaving like a spring at all. The line is lossless here - the same bulk modulus and density
    as the oil - so its wave speed is ``c = sqrt(beta/rho)``, its characteristic impedance is
    ``Z0 = rho c / A_h``, and the cylinder at the far end is a capacitance ``C = V/beta`` carrying the
    load ``m``:

        Z_L = j (omega m / A^2 - 1 / (omega C))

    The valve end is a pressure node, so the axis is where the input impedance of the line vanishes,

        tan(k L) = -(omega m / A^2 - 1 / (omega C)) / Z0,     k = omega / c

    which is transcendental and is solved here by a bisection below the quarter wave. The lumped model
    is the same circuit with the line replaced by ``V_h D (1 - nu^2) / (t E)``, and the two agree only
    while the line is short compared with a wavelength.
    """
    if length_m <= 0.0 or mass_kg <= 0.0:
        raise ValueError("a line needs a length and a load")
    c = math.sqrt(beta_pa / rho_kg_m3)
    hose_area = math.pi * (0.5 * bore_m) ** 2
    z0 = rho_kg_m3 * c / hose_area
    cap = volume_m3 / beta_pa

    def f(omega):
        k = omega / c
        return (math.tan(k * length_m)
                + (omega * mass_kg / piston_area_m2 ** 2 - 1.0 / (omega * cap)) / z0)

    # the first pole of tan is the quarter wave, where the line is a short; the axis sits below it
    lo = 1e-6
    hi = math.pi * c / (2.0 * length_m) * 0.999
    if f(lo) * f(hi) > 0.0:
        raise ValueError("no axis below the quarter wave")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(lo) * f(mid) <= 0.0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi) / (2.0 * math.pi)


def hose_compliance_m3_pa(length_m: float, bore_m: float = HOSE_BORE_M,
                          wall_m: float = HOSE_WALL_M, modulus_pa: float = HOSE_MODULUS_PA,
                          poisson: float = HOSE_POISSON) -> float:
    """How much volume a hose gains per pascal: its wall is a spring in the same circuit.

    A thin-walled tube held axially at its fittings carries a hoop strain of
    ``p D (1 - nu^2) / (2 t E)``, the bore grows with it, and the volume goes as the square of the
    bore:

        dV/dp = V_h D (1 - nu^2) / (t E)

    which is a capacitance in the same units as the oil's ``V / beta``, so the two simply add. The
    wall modulus is what decides the number, and on a braided hose that modulus is the braid's.
    """
    if wall_m <= 0.0:
        raise ValueError("a wall thickness is positive")
    if modulus_pa <= 0.0:
        raise ValueError("a wall modulus is positive")
    if not 0.0 <= poisson <= 0.5:
        raise ValueError("a wall's Poisson ratio is between nothing and a half")
    volume = hose_volume_m3(length_m, bore_m)
    return volume * bore_m * (1.0 - poisson ** 2) / (wall_m * modulus_pa)


def oil_compliance_m3_pa(volume_m3: float, beta_pa: float = BETA_PA) -> float:
    """``V / beta``: what the oil itself gives per pascal."""
    if volume_m3 <= 0.0:
        raise ValueError("a trapped volume is positive")
    if beta_pa <= 0.0:
        raise ValueError("a bulk modulus is positive")
    return volume_m3 / beta_pa


def air_compliance_m3_pa(volume_m3: float, pressure_pa: float, air_fraction: float) -> float:
    """``air_fraction V / p``: the bubble's share, in the same units as the oil's.

    This is the same statement as ``1/beta_eff = 1/beta + air_fraction/p`` written as a capacitance
    instead of a modulus, which is what makes it add to the hose's without a second formula.
    """
    if pressure_pa <= 0.0:
        raise ValueError("an absolute pressure is positive")
    if not 0.0 <= air_fraction < 1.0:
        raise ValueError("the air is a fraction of the volume")
    return volume_m3 * air_fraction / pressure_pa


def stiffness_from_compliance_n_per_m(area_m2: float, compliance_m3_pa: float) -> float:
    """``k = A^2 / C``: the oil's own spring, with every compliance that adds to it."""
    if area_m2 <= 0.0:
        raise ValueError("an area is positive")
    if compliance_m3_pa <= 0.0:
        raise ValueError("a compliance is positive")
    return area_m2 ** 2 / compliance_m3_pa


def equivalent_bulk_modulus_pa(volume_m3: float, compliance_m3_pa: float) -> float:
    """The modulus the trapped volume would need on its own to give that stiffness.

    A hose does not have a bulk modulus - it has a compliance - so the honest number for a table is
    the modulus the cylinder's own volume would have to have to be as soft as the pair of them.
    """
    if compliance_m3_pa <= 0.0:
        raise ValueError("a compliance is positive")
    return volume_m3 / compliance_m3_pa


def line_quarter_wave_hz(length_m: float, beta_pa: float = BETA_PA,
                         rho: float = RHO_KG_M3) -> float:
    """Where a lumped capacitance stops being one: ``c / (4 L)`` with ``c = sqrt(beta / rho)``.

    The hose is a capacitance in this file, which is true while the line is short against the
    wavelength. Past a quarter wave the line's own inertia and compliance take over and the pressure
    at the cylinder is no longer the pressure at the valve.
    """
    if length_m <= 0.0:
        raise ValueError("a line length is positive")
    if beta_pa <= 0.0 or rho <= 0.0:
        raise ValueError("a modulus and a density are positive")
    return math.sqrt(beta_pa / rho) / (4.0 * length_m)


def two_volume_stiffness_n_per_m(x_m: float, beta_pa: float = BETA_PA, bore_m: float = BORE_M,
                                 rod_m: float = ROD_M, stroke_m: float = STROKE_M,
                                 dead_m: float = 0.010, rod_side_open: bool = False) -> float:
    """The axis's spring with both sides of the piston trapped, at this position.

    A differential cylinder has oil on both faces, and moving the piston squeezes one volume and
    stretches the other. Both resist the same displacement, so the springs are in parallel:

        k = beta A_b^2 / V_b + beta A_r^2 / V_r

    and because each volume is the area times a length, each term collapses to ``beta A / length`` -
    the stiffness of a side is set by its area and by how much oil is left in it, not by the square of
    the area. That is why the axis is position-dependent: at one end of the stroke the volume behind
    the piston is the dead volume alone and that side is very stiff, at the other end the annulus is,
    and in the middle neither is. ``rod_side_open`` ports the annulus to tank, which is the control: it
    leaves ``beta A_b^2 / V_b`` alone and every other number here is the one-volume model's.
    """
    if not 0.0 <= x_m <= stroke_m:
        raise ValueError("the piston is inside the stroke")
    a_b = piston_area_m2(bore_m, 0.0)
    a_r = piston_area_m2(bore_m, rod_m)
    k = beta_pa * a_b ** 2 / (a_b * (x_m + dead_m))
    if not rod_side_open:
        k += beta_pa * a_r ** 2 / (a_r * (stroke_m - x_m + dead_m))
    return k


#: spool laps the section walks, as a fraction of the spool's own travel. An open-centre valve has
#: none; a closed-centre one has a few per cent of overlap on each land so that the ports are shut at
#: centre, which is what a load-holding circuit wants and what a positioning loop pays for.
LAP_FRACTIONS = (0.0, 0.01, 0.02, 0.05, 0.10)

#: the spool's usable travel each way from centre, m - supplied, not measured
SPOOL_TRAVEL_M = 0.005


def lap_rows(laps=LAP_FRACTIONS, travel_m: float = SPOOL_TRAVEL_M, width_m: float = 0.004,
             cd: float = 0.62, dp_pa: float = 100e5, rho: float = RHO_KG_M3,
             demand_lpm: float = 20.0) -> list:
    """What an overlapped spool costs: the travel that moves nothing, and the gain inside it.

    The Limits say the valve is a linearised orifice with "no spool dynamics, no lap, no dead band".
    A lap is the cheapest of those to add and the one a reader can act on, because it is a machining
    tolerance: a closed-centre spool's lands overlap the ports by a few per cent of travel, so the
    ports stay shut through a band either side of centre, the gain there is zero rather than the
    linearised slope, and a controller with an integrator winds up across it.

    The lap enters twice. It adds its own width to the travel needed for a given flow, and inside the
    band the flow is exactly zero - not small, zero - because the port is not open. What it does not
    do is change the slope once the port is open, which is why the zero-lap row is the control: it has
    to reproduce ``valve_flow_m3_s`` and the linearised gain to the last bit.
    """
    demand = demand_lpm / 60000.0
    per_m = cd * width_m * math.sqrt(2.0 * dp_pa / rho)  # m3/s per m of uncovered port
    rows = []
    for lap in laps:
        lap_m = lap * travel_m
        travel_needed = lap_m + demand / per_m
        rows.append({
            "lap_frac": lap,
            "lap_mm": 1000.0 * lap_m,
            "dead_band_mm": 1000.0 * lap_m,
            "dead_band_pct": 100.0 * lap,
            "travel_for_demand_mm": 1000.0 * travel_needed,
            "travel_lost_pct": 100.0 * lap_m / travel_needed if travel_needed > 0.0 else 0.0,
            "gain_at_centre": per_m if lap == 0.0 else 0.0,
            "gain_open": per_m,
            "flow_at_half_travel_lpm": 60000.0 * valve_flow_m3_s(
                max(0.0, 0.5 * travel_m - lap_m), dp_pa, width_m, cd, rho),
            "flow_no_lap_lpm": 60000.0 * valve_flow_m3_s(0.5 * travel_m, dp_pa, width_m, cd, rho),
        })
    return rows


#: the spool's own response times, s: a first-order lag on the position, swept because no valve here
#: is a part. 0 is the instantaneous spool the rest of the file assumes.
SPOOL_TAUS_S = (0.0, 0.0005, 0.001, 0.002, 0.005, 0.010)

#: the opening and pressure the axis is damped at, and the lap the transit is timed across
SPOOL_OPENING_MM = 2.0
SPOOL_PRESSURE_BAR = 100.0


def spool_lag_rows(taus_s=SPOOL_TAUS_S, mass_kg: float = 50.0, bore_m: float = BORE_M,
                   rod_m: float = ROD_M, opening_mm: float = SPOOL_OPENING_MM,
                   pressure_bar: float = SPOOL_PRESSURE_BAR, lap_frac: float = 0.10,
                   travel_m: float = SPOOL_TRAVEL_M) -> list:
    """What the spool's own lag costs the axis, which the lap section says is not modelled.

    The Limits say the valve is a linearised orifice with no spool dynamics, and the lap section ends
    by saying the lap is a static dead band rather than the lag a real spool has on its way through
    one. A spool is a mass on a pilot pressure: it arrives with a time constant, and this prices the
    two things that time constant costs.

    The first is the axis's damping. The valve sets the damping through its pressure-flow coefficient
    ``G``, and a spool with a lag sits in series with it: at a frequency ``w`` the coefficient the oil
    sees is ``G / (1 + j w tau)``, so the part of the damping that is in phase with velocity falls as
    ``1 / (1 + (w tau)^2)`` and the rest turns into a spring. At the axis's own frequency a 2 ms spool
    is a whole radian of phase, and the damping ratio it leaves is ``zeta / (1 + (w tau)^2)`` - so
    the frequency the table above quotes is only the axis's if the spool is fast against it.

    The second is the lap. A lap is a distance, and a spool that takes time to travel turns it into a
    time: the flow starts when the spool has crossed the lap, which is ``-tau ln(1 - lap / travel)``
    after the command, and that is the dead time a controller sees rather than the distance.

    The control is the zero row: no lag, no phase, the damping ratio the tables above quote to the
    last digit, and a lap crossed in no time at all.
    """
    area = piston_area_m2(bore_m, rod_m)
    volume = trapped_volume_m3(area)
    k = hydraulic_stiffness_n_per_m(area, volume)
    w = 2.0 * math.pi * natural_hz(k, mass_kg)
    g = pressure_flow_coeff_m3_s_pa(opening_mm / 1000.0, pressure_bar * 1e5)
    zeta = damping_ratio(area, volume, mass_kg, g)
    lap_m = lap_frac * travel_m
    rows = []
    for tau in taus_s:
        wr = w * tau
        phase = math.degrees(math.atan(wr))
        rows.append({"tau_s": tau, "phase_deg": phase,
                     "magnitude": 1.0 / math.sqrt(1.0 + wr * wr),
                     "zeta": zeta, "zeta_eff": zeta / (1.0 + wr * wr),
                     "lap_s": (-tau * math.log(1.0 - lap_m / travel_m)) if tau > 0.0 else 0.0,
                     "lap_mm": 1000.0 * lap_m, "axis_hz": natural_hz(k, mass_kg),
                     "opening_mm": opening_mm, "pressure_bar": pressure_bar})
    return rows


def spool_lag_markdown(rows) -> str:
    import textwrap
    out = ["| the spool's time constant | the phase it adds at the axis | of its flow it delivers there "
           "| the axis's damping ratio | the lap, as a time |",
           "| ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.1f ms | %.1f deg | %.2f | %.2f | %.2f ms |" % (
            1000.0 * r["tau_s"], r["phase_deg"], r["magnitude"], r["zeta_eff"],
            1000.0 * r["lap_s"]))
    out.append("")
    first = rows[0]
    half = next((r for r in rows if r["zeta_eff"] < 0.5 * first["zeta"]), rows[-1])
    worst = rows[-1]
    out.append(textwrap.fill(
        "The zero row is the control: no lag, no phase, the damping ratio %.2f the tables above quote, "
        "and a lap that is a distance rather than a time. The damping halves at 1 / w = %.1f ms, which "
        "is where the spool's time constant reaches a radian at the axis's own %.0f Hz - the 2 ms row "
        "is %.2f, just above half, and by %.1f ms it is %.2f against %.2f, with %.0f degrees of phase "
        "in series with the valve. That is the "
        "statement the lap section could not make: a lap costs travel, and a lap plus a spool costs "
        "damping, because the spool crosses it late and slowly rather than instantly. The last column "
        "is the same fact in the units a controller sees: the %.0f%% lap, which is %.2f mm on a %.0f mm "
        "spool, is a %.2f ms dead time at the slowest spool here and no dead time at all at the fastest."
        % (first["zeta"], 1000.0 / (2.0 * math.pi * first["axis_hz"]), first["axis_hz"],
           [r["zeta_eff"] for r in rows if abs(r["tau_s"] - 0.002) < 1e-9][0],
           1000.0 * worst["tau_s"], worst["zeta_eff"], first["zeta"], worst["phase_deg"],
           100.0 * 0.10,
           first["lap_mm"], 1000.0 * SPOOL_TRAVEL_M, 1000.0 * worst["lap_s"]), width=92))
    return "\n".join(out)


def lap_table(rows) -> str:
    """The table on its own, for the page."""
    return "\n".join([ln for ln in lap_markdown(rows).splitlines() if ln.startswith("|")])


def lap_markdown(rows) -> str:
    import textwrap
    out = ["| lap, per cent of travel | dead band each side | travel for a 20 L/min demand | of which the lap | gain at centre | flow at half travel | the same with no lap |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f%% | %.3f mm | %.3f mm | %.0f%% | %.2f | %.1f L/min | %.1f L/min |" % (
            100.0 * r["lap_frac"], r["dead_band_mm"], r["travel_for_demand_mm"],
            r["travel_lost_pct"], r["gain_at_centre"], r["flow_at_half_travel_lpm"],
            r["flow_no_lap_lpm"]))
    out.append("")
    last = rows[-1]
    out.append(textwrap.fill(
        "The zero-lap row is the control: it has no dead band, its gain at centre is the linearised "
        "slope %.4f m2/s, and its flow at half travel is the orifice's own. A %0.f%% lap - %.2f mm each side of "
        "centre on a %.0f mm spool - shuts the port through that band, so the gain there is exactly "
        "zero and a 20 L/min demand takes %.2f mm of travel of which the lap is %.0f%%. At half travel "
        "the same valve passes %.1f L/min against the open valve's %.1f - the lap is a fixed offset on "
        "the opening, so it costs that share of the flow at every travel, not only at the ends. What "
        "it adds to that is the first %.1f mm of every move, and it hands it to a controller as a dead "
        "zone with no gain in it, which is what an integrator winds up across and what a positioning "
        "loop limit-cycles around." % (
            rows[0]["gain_open"], 100.0 * last["lap_frac"], last["dead_band_mm"], 1000.0 * SPOOL_TRAVEL_M,
            last["travel_for_demand_mm"], last["travel_lost_pct"],
            last["flow_at_half_travel_lpm"], last["flow_no_lap_lpm"], last["dead_band_mm"]),
        width=92))
    return "\n".join(out)


#: the angle the jet leaves a sharp-edged port at, degrees from the spool's axis - supplied, because
#: no port here was measured. A right-angled jet (90) pushes nothing along the axis; a jet turned back
#: toward the spool (60) pushes harder
JET_ANGLES_DEG = (60.0, 69.0, 80.0, 90.0)

#: the port areas the sweep walks, m2: a spool's opening is its land width times its travel, and a
#: 4 mm land at part travel is a few square millimetres
PORT_AREAS_M2 = (2e-6, 5e-6, 10e-6, 20e-6)


def flow_force_n(flow_m3_s: float, area_m2: float, cd: float = 0.62,
                 jet_angle_deg: float = 69.0, rho: float = RHO_KG_M3) -> float:
    """The steady flow force on a spool: ``rho Q v cos(theta)`` with ``v = Q / (Cd A)``, N.

    Oil that turns a corner to leave a port carries momentum with it, and the spool feels the reaction:
    the force pushes the spool toward closing the port, which is why a valve's solenoid has to hold
    against the flow it is passing and not only against its spring. Written with the jet's own velocity
    it is ``rho Q v cos(theta)``; written with the pressure drop it is ``2 Cd A dp cos(theta)``, and the
    two agree when ``Q`` is the flow that drop drives through that area - which the check does.
    """
    if flow_m3_s < 0.0 or area_m2 <= 0.0:
        raise ValueError("a non-negative flow through a positive area")
    if not 0.0 < jet_angle_deg <= 90.0:
        raise ValueError("a jet angle between zero and ninety degrees")
    velocity = flow_m3_s / (cd * area_m2)
    return rho * flow_m3_s * velocity * math.cos(math.radians(jet_angle_deg))


def pressure_override_pa(flow_m3_s: float, area_m2: float, cd: float = 0.62,
                         rho: float = RHO_KG_M3) -> float:
    """How far above its setting a valve's pressure rises to pass a flow, Pa: ``rho v^2 / 2``.

    A relief valve cracks at its set pressure with no flow. Passing a flow needs a pressure drop across
    its port, so the pressure it holds is the setting plus that drop - the override - and the drop goes
    as the square of the flow, because the flow goes as the square root of the drop.
    """
    if flow_m3_s < 0.0 or area_m2 <= 0.0:
        raise ValueError("a non-negative flow through a positive area")
    velocity = flow_m3_s / (cd * area_m2)
    return 0.5 * rho * velocity ** 2


def flow_force_rows(flows_lpm=(5.0, 10.0, 20.0, 40.0), areas_m2=PORT_AREAS_M2,
                    set_pa: float = 100e5, cd: float = 0.62, rho: float = RHO_KG_M3,
                    jet_angle_deg: float = 69.0) -> list:
    """The flow force and the pressure override, per port area and flow.

    Both come off the same jet velocity, so the table is one sweep read two ways: the override is what
    the circuit sees above its setting, and the force is what the solenoid has to hold.
    """
    rows = []
    for area in areas_m2:
        for lpm in flows_lpm:
            q = lpm / 60000.0
            override = pressure_override_pa(q, area, cd, rho)
            rows.append({"area_mm2": 1e6 * area, "flow_lpm": lpm,
                         "override_bar": override / 1e5,
                         "override_pct": 100.0 * override / set_pa,
                         "force_n": flow_force_n(q, area, cd, jet_angle_deg, rho)})
    return rows


def flow_force_markdown(rows) -> str:
    """The matrix: a row per port, a column per flow, each cell the override over the force."""
    import textwrap
    areas = sorted({r["area_mm2"] for r in rows})
    flows = sorted({r["flow_lpm"] for r in rows})
    by = {(r["area_mm2"], r["flow_lpm"]): r for r in rows}
    out = ["| port area | " + " | ".join("%.0f L/min" % f for f in flows) + " |",
           "| ---: | " + " | ".join("---:" for _ in flows) + " |"]
    for area in areas:
        cells = []
        for flow in flows:
            r = by[(area, flow)]
            cells.append("%.1f bar, %.1f N" % (r["override_bar"], r["force_n"]))
        out.append("| %.0f mm2 | " % area + " | ".join(cells) + " |")
    out.append("")
    small = [r for r in rows if r["area_mm2"] == min(areas)]
    big = [r for r in rows if r["area_mm2"] == max(areas)]
    worst, best = small[-1], big[-1]
    out.append(textwrap.fill(
        "Each cell is the pressure the circuit sees above its setting, and the force the solenoid has "
        "to hold, off the same jet. At the smallest port and the largest flow the override is %.0f bar "
        "- %.0f%% of the setting - and the flow force is %.1f N, a solenoid's worth of force spent "
        "holding a spool against its own flow. At %.0f mm2 the same flow costs %.1f bar and %.1f N. "
        "Both go as the square of the flow, but they fall differently with the port: doubling the area "
        "quarters the override and only halves the force, so the port is sized on the override and the "
        "solenoid on the force. The 2 mm2 rows are not a valve at all - at 20 L/min that port needs "
        "307%% of the setting across itself, which is a restrictor wearing a relief valve's name." % (
            worst["override_bar"], worst["override_pct"], worst["force_n"],
            best["area_mm2"], best["override_bar"], best["force_n"]), width=92))
    return chr(10).join(out)


#: spool centring springs, N/mm - supplied, because no valve here is a part. A solenoid valve's
#: centring spring is usually a few newtons per millimetre and the flow force is the same order
SPRING_RATES_N_PER_MM = (5.0, 10.0, 20.0, 40.0)

#: the land width the port opens along, m - the same 4 mm the lap section uses
PORT_WIDTH_M = 0.004


def flow_force_gradient_n_per_m(dp_pa: float, width_m: float = PORT_WIDTH_M, cd: float = 0.62,
                                jet_angle_deg: float = 69.0) -> float:
    """How fast the steady flow force grows as the port opens: ``2 Cd w dp cos(theta)``, N/m.

    The force is proportional to the open area, and the area is the land width times the travel, so the
    force has a gradient with respect to the spool's own position - a stiffness. It pushes the spool
    further open (the force acts to close the port, so it resists the opening the solenoid commanded),
    which means it subtracts from whatever spring holds the spool at centre. A gradient larger than the
    spring's leaves the spool with no stable position between its stops.
    """
    if dp_pa < 0.0 or width_m <= 0.0:
        raise ValueError("a non-negative pressure over a positive width")
    return 2.0 * cd * width_m * dp_pa * math.cos(math.radians(jet_angle_deg))


def spool_stability_rows(pressures_bar=(20.0, 50.0, 100.0, 200.0),
                         springs=SPRING_RATES_N_PER_MM, width_m: float = PORT_WIDTH_M,
                         cd: float = 0.62, jet_angle_deg: float = 69.0) -> list:
    """The flow force's stiffness against the spring's, and which of them wins.

    The net stiffness at an opening is ``k_spring - dF/dx``: the spring pulls the spool back to centre
    and the flow force pushes it open, so the flow force is a negative spring. When the gradient is the
    larger of the two the net is negative and the spool has no equilibrium inside its travel - it runs
    to a stop, and the valve is on or off rather than proportional.
    """
    rows = []
    for spring in springs:
        k_spring = spring * 1000.0
        for pressure in pressures_bar:
            grad = flow_force_gradient_n_per_m(pressure * 1e5, width_m, cd, jet_angle_deg)
            rows.append({"spring_n_mm": spring, "pressure_bar": pressure,
                         "gradient_n_mm": grad / 1000.0,
                         "net_n_mm": (k_spring - grad) / 1000.0,
                         "stable": bool(k_spring > grad),
                         "ratio": grad / k_spring})
    return rows


def spool_stability_markdown(rows) -> str:
    import textwrap
    out = ["| centring spring | supply pressure | the flow force's gradient | net stiffness | stable |",
           "| ---: | ---: | ---: | ---: | :---: |"]
    for r in rows:
        out.append("| %.0f N/mm | %.0f bar | %.1f N/mm | %+.1f N/mm | %s |" % (
            r["spring_n_mm"], r["pressure_bar"], r["gradient_n_mm"], r["net_n_mm"],
            "yes" if r["stable"] else "no"))
    out.append("")
    weak = [r for r in rows if r["spring_n_mm"] == min(x["spring_n_mm"] for x in rows)]
    strong = [r for r in rows if r["spring_n_mm"] == max(x["spring_n_mm"] for x in rows)]
    worst = max(rows, key=lambda r: r["ratio"])
    out.append(textwrap.fill(
        "The gradient does not depend on the spool's velocity at all - it is the slope of the steady "
        "force against opening - so a moving spool feels it as a spring and not as a drag, which is why "
        "it is the one part of the transient that can be priced without a dynamic model. At %.0f bar "
        "it is %.1f N/mm, so a %.0f N/mm centring spring has %.1f N/mm of net stiffness left and a "
        "%.0f N/mm one has lost the argument entirely: the ratio is %.2f, the net is negative, and the "
        "spool has no equilibrium between its stops. The stiffest spring in the table only wins at the "
        "lowest pressure. What is not here is the added mass of the oil in the port, which is a "
        "velocity-dependent term and needs a dynamic model this file does not carry." % (
            worst["pressure_bar"], worst["gradient_n_mm"], weak[0]["spring_n_mm"],
            weak[0]["net_n_mm"], strong[0]["spring_n_mm"], worst["ratio"]), width=92))
    return "\n".join(out)


#: the piston positions the regenerated-circuit table walks, as a fraction of the stroke
REGEN_POSITIONS = (0.0, 0.25, 0.5, 0.75, 1.0)
#: the valve the two circuits are compared at: the damping table's own middle row, so the coefficient
#: in the comparison is one the file already prints
REGEN_OPENING_MM = 2.0
REGEN_PRESSURE_BAR = 100.0


def regenerative_stiffness_n_per_m(x_m: float, beta_pa: float = BETA_PA, bore_m: float = BORE_M,
                                   rod_m: float = ROD_M, stroke_m: float = STROKE_M,
                                   dead_m: float = 0.010) -> float:
    """The axis's spring with the annulus discharging into the bore side, at this position.

    A regenerated circuit connects the two sides: the oil the annulus pushes out goes into the bore
    side instead of to tank, so the two volumes are one volume at one pressure. Moving the piston by
    ``dx`` grows the bore side by ``A_b dx`` and shrinks the annulus by ``A_r dx``, so the connected
    pair holds ``A_b - A_r = A_rod`` more oil per millimetre - the rod's area, which is also the area
    the pressure pushes on - and

        k = beta A_rod^2 / (V_b + V_r)

    Nothing new: it is the same ``beta A^2 / V`` the whole file is built on, with the area that moves
    and the volume that moves it. It is much softer than the plain circuit, because the rod's area is
    smaller than the bore's and the volume is larger by the annulus's whole share.

    The two sides are not at exactly the same pressure - the valve between them takes the annulus
    flow, and its drop is carried in ``regenerative_damping_ratio`` below - but the spring is the
    static one, where that drop is a constant and not a stiffness.
    """
    if not 0.0 <= x_m <= stroke_m:
        raise ValueError("the piston is inside the stroke")
    a_b = piston_area_m2(bore_m, 0.0)
    a_r = piston_area_m2(bore_m, rod_m)
    a_rod = rod_area_m2(bore_m, rod_m)
    shared = a_b * (x_m + dead_m) + a_r * (stroke_m - x_m + dead_m)
    return beta_pa * a_rod ** 2 / shared


def regenerative_damping_ratio(x_m: float, opening_m: float, dp_pa: float, mass_kg: float = 50.0,
                               beta_pa: float = BETA_PA, bore_m: float = BORE_M,
                               rod_m: float = ROD_M, stroke_m: float = STROKE_M,
                               dead_m: float = 0.010) -> float:
    """The regenerated circuit's damping ratio, which is the plain one with the annulus's area in it.

    In regeneration the annulus discharges through the valve into the bore side, so the valve carries
    ``A_r v`` and the drop it makes is ``A_r v / G``, on the annulus side: the annulus is upstream of
    the bore, because the oil is leaving it. The force on the rod is ``p_b A_b - p_r A_r`` with
    ``p_r = p_b + drop``, which is ``p_b A_rod - drop A_r``, so the velocity-dependent part is
    ``A_r^2 v / G`` and

        zeta = A_r^2 / (2 G sqrt(k m))

    against the plain circuit's ``A_b^2 / G``. The area is smaller and the spring is smaller, and the
    spring falls further: at mid-stroke the regenerated axis is the more damped of the two.
    """
    if dp_pa <= 0.0:
        return float("inf")
    g = pressure_flow_coeff_m3_s_pa(opening_m, dp_pa)
    a_r = piston_area_m2(bore_m, rod_m)
    k = regenerative_stiffness_n_per_m(x_m, beta_pa, bore_m, rod_m, stroke_m, dead_m)
    return a_r ** 2 / (2.0 * g * math.sqrt(k * mass_kg))


def regenerative_rows(positions=REGEN_POSITIONS, mass_kg: float = 50.0,
                      pressure_bar: float = REGEN_PRESSURE_BAR, opening_mm: float = REGEN_OPENING_MM,
                      bore_m: float = BORE_M, rod_m: float = ROD_M, stroke_m: float = STROKE_M,
                      dead_m: float = 0.010) -> list:
    """The regenerated circuit's spring beside the plain one, along the stroke.

    The Limits say a regenerated circuit is not modelled because "the two sides' pressures are set by
    the circuit and not by the oil's compression alone". This is that circuit's spring and its
    frequency, at the same valve and the same pressure the damping table uses. The plain column is the
    control: it is ``two_volume_stiffness_n_per_m`` with the annulus ported to tank, the number the
    table above prints, and it has to come out identical.
    """
    a_b = piston_area_m2(bore_m, 0.0)
    a_r = piston_area_m2(bore_m, rod_m)
    a_rod = rod_area_m2(bore_m, rod_m)
    g = pressure_flow_coeff_m3_s_pa(opening_mm / 1000.0, pressure_bar * 1e5)
    rows = []
    for frac in positions:
        x = frac * stroke_m
        v_b = a_b * (x + dead_m)
        v_r = a_r * (stroke_m - x + dead_m)
        k_plain = two_volume_stiffness_n_per_m(x, bore_m=bore_m, rod_m=rod_m, stroke_m=stroke_m,
                                              dead_m=dead_m, rod_side_open=True)
        k_regen = regenerative_stiffness_n_per_m(x, bore_m=bore_m, rod_m=rod_m,
                                                 stroke_m=stroke_m, dead_m=dead_m)
        rows.append({
            "position_mm": 1000.0 * x,
            "shared_cm3": 1e6 * (v_b + v_r),
            "k_plain_mn_m": k_plain / 1e6, "k_regen_mn_m": k_regen / 1e6,
            "softer": k_plain / k_regen,
            "hz_plain": natural_hz(k_plain, mass_kg), "hz_regen": natural_hz(k_regen, mass_kg),
            "zeta_plain": damping_ratio(a_b, v_b, mass_kg, g),
            "zeta_regen": regenerative_damping_ratio(x, opening_mm / 1000.0, pressure_bar * 1e5,
                                                     mass_kg, bore_m=bore_m, rod_m=rod_m,
                                                     stroke_m=stroke_m, dead_m=dead_m),
            "force_plain_kn": force_n(pressure_bar * 1e5, a_b) / 1e3,
            "force_regen_kn": force_n(pressure_bar * 1e5, a_rod) / 1e3})
    return rows


def regenerative_markdown(rows) -> str:
    import textwrap
    out = ["| piston at | plain extending | regenerating | softer by | frequency, plain "
           "| frequency, regenerating | damping ratio, regenerating |",
           "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in rows:
        out.append("| %.0f mm | %.2f MN/m | %.2f MN/m | %.1f | %.1f Hz | %.1f Hz | %.2f |" % (
            r["position_mm"], r["k_plain_mn_m"], r["k_regen_mn_m"], r["softer"],
            r["hz_plain"], r["hz_regen"], r["zeta_regen"]))
    out.append("")
    mid = rows[len(rows) // 2]
    first, last = rows[0], rows[-1]
    a_b = piston_area_m2()
    a_rod = rod_area_m2()
    k_two = two_volume_stiffness_n_per_m(0.5 * STROKE_M)
    v_b0 = 1e6 * a_b * 0.010
    v_b1 = 1e6 * a_b * (STROKE_M + 0.010)
    out.append(textwrap.fill(
        "The plain column is the control and it is the table above's own annulus-to-tank number: "
        "%.2f MN/m at mid-stroke, against %.2f for the same axis with both faces trapped. The "
        "regenerated circuit connects the two sides, so the oil it holds is the two volumes together - "
        "%.0f cm3 at mid-stroke - and the area it pushes on is the rod's, %.2f cm2 against the bore's "
        "%.2f. The same cylinder is therefore %.1f times softer there, and it holds %.2f kN where the "
        "plain circuit holds %.2f: the force table's %.0f%% in another currency. The frequency comes "
        "with it, %.1f Hz against %.1f, so a press on its approach rings at a third of the frequency it "
        "rings at once it has switched to the full area."
        % (mid["k_plain_mn_m"], k_two / 1e6, mid["shared_cm3"], 1e4 * a_rod, 1e4 * a_b,
           mid["softer"], mid["force_regen_kn"], mid["force_plain_kn"],
           100.0 * mid["force_regen_kn"] / mid["force_plain_kn"], mid["hz_regen"], mid["hz_plain"]),
        width=92))
    out.append("")
    out.append(textwrap.fill(
        "The second thing in the table is how little the regenerated axis moves with position: %.1f Hz "
        "at the cap end and %.1f at the rod end, a factor of %.2f, against %.1f and %.1f on the plain "
        "circuit, a factor of %.2f. The reason is the volume. The oil the two sides share goes from "
        "%.0f to %.0f cm3 over the stroke, because the bore gains exactly what the annulus loses and "
        "the difference is the rod's area, while the bore side alone goes from %.1f to %.0f cm3. So "
        "the plain axis is stiffest exactly where the regenerated one is not - %.0f times stiffer at "
        "the cap end, where its whole spring is the dead volume behind the piston."
        % (first["hz_regen"], last["hz_regen"], first["hz_regen"] / last["hz_regen"],
           first["hz_plain"], last["hz_plain"], first["hz_plain"] / last["hz_plain"],
           first["shared_cm3"], last["shared_cm3"], v_b0, v_b1, first["softer"]), width=92))
    out.append("")
    out.append(textwrap.fill(
        "The damping goes the other way, and it is the air section's result again: the valve is the "
        "same valve, so a softer spring makes it a relatively stronger damper. In regeneration the "
        "coefficient is ``A_r^2 / G`` against the plain circuit's ``A_b^2 / G``, and the spring falls "
        "further than the area does, so it rises from the plain circuit's %.2f to %.2f at mid-stroke. The plain "
        "column's numbers are the bore side at its own volume and not the annulus at full stroke that "
        "the damping table above quotes - the same formula on a different volume, which is why %.2f is "
        "not 0.95. What follows is that a regenerated circuit is not only fast and weak: it is soft, "
        "and it is the better damped of the two, and the number a servo loop is sized on - the "
        "frequency - is the one that moved most."
        % (mid["zeta_plain"], mid["zeta_regen"], mid["zeta_plain"]), width=92))
    return "\n".join(out)
