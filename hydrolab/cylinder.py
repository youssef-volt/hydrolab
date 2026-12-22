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
