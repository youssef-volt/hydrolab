# Hydrolab

A cylinder and the valve that feeds it, in closed form: what it pushes, how fast it moves, how stiff
the oil makes it, and what the valve's own opening does to the damping. Nothing here was measured; the
bore, the rod, the pressure, the oil and the valve's coefficients are plausible values for a small
press, and every one of them is a number you supply.

```bash
python3 bench.py                       # every table below, and the page
python3 tests/test_hydrolab.py         # 48 checks
```

## Force

`F = p A`, and the rod is why a cylinder pulls less than it pushes: the annulus side has the rod's area
taken out of it.

```bash
python3 -c "import bench; print(bench.force_markdown(bench.force_rows()))"
```
```
<!-- force:start -->
| pressure | bore area | push | annulus area | pull | annulus over bore |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 25 bar | 19.63 cm2 | 4.91 kN | 12.57 cm2 | 3.14 kN | 0.80 |
| 50 bar | 19.63 cm2 | 9.82 kN | 12.57 cm2 | 6.28 kN | 0.80 |
| 100 bar | 19.63 cm2 | 19.63 kN | 12.57 cm2 | 12.57 kN | 0.80 |
| 160 bar | 19.63 cm2 | 31.42 kN | 12.57 cm2 | 20.11 kN | 0.80 |
<!-- force:end -->
```

At 160 bar the 50 mm bore pushes 31.4 kN and pulls 20.1 kN - the rod costs 36% of the force in that
direction, which is the trade a single-rod cylinder makes and a through-rod one does not.

## Speed

`v = Q / A`, so the same valve gives the two directions different speeds for the same reason.

```bash
python3 -c "import bench; print(bench.speed_markdown(bench.speed_rows()))"
```
```
<!-- speed:start -->
| flow | extend | retract | extend over retract |
| ---: | ---: | ---: | ---: |
| 2 L/min | 17.0 mm/s | 26.5 mm/s | 1.56 |
| 5 L/min | 42.4 mm/s | 66.3 mm/s | 1.56 |
| 10 L/min | 84.9 mm/s | 132.6 mm/s | 1.56 |
| 20 L/min | 169.8 mm/s | 265.3 mm/s | 1.56 |
<!-- speed:end -->
```

## The oil's own spring

The oil is trapped and it compresses: `k = beta A^2 / V`, with `beta` the bulk modulus. That is the
stiffness the load sees, and it is much stiffer than anything mechanical around it - which is why a
hydraulic axis rings at tens or hundreds of hertz rather than at the frequency of its frame.

```bash
python3 -c "import bench; print(bench.stiffness_markdown(bench.stiffness_rows()))"
```
```
<!-- stiffness:start -->
| mass on the rod | trapped oil | oil spring | frequency |
| ---: | ---: | ---: | ---: |
| 10 kg | 263.9 cm3 | 9.57 MN/m | 155.7 Hz |
| 50 kg | 263.9 cm3 | 9.57 MN/m | 69.6 Hz |
| 200 kg | 263.9 cm3 | 9.57 MN/m | 34.8 Hz |
<!-- stiffness:end -->
```

## The valve is the damper

Moving the piston squeezes the trapped oil, and the valve is the only way out for that pressure: it
passes `Q = G p` where `G` is its pressure-flow coefficient, so the pressure a movement makes is
`p = A v / G` and the force on the load is `A^2 v / G`. The damping coefficient is therefore `A^2 / G`
and

```
zeta = A^2 / (2 G sqrt(k m))
```

```bash
python3 -c "import bench; print(bench.damping_markdown(bench.damping_rows()))"
```
```
<!-- damping:start -->
| spool opening | pressure | flow | pressure-flow coefficient | damping ratio |
| ---: | ---: | ---: | ---: | ---: |
| 0.2 mm | 50 bar | 3.2 L/min | 5.380e-12 m3/s/Pa | 6.71 |
| 0.2 mm | 100 bar | 4.6 L/min | 3.804e-12 m3/s/Pa | 9.49 |
| 0.2 mm | 200 bar | 6.5 L/min | 2.690e-12 m3/s/Pa | 13.42 |
| 0.5 mm | 50 bar | 8.1 L/min | 1.345e-11 m3/s/Pa | 2.68 |
| 0.5 mm | 100 bar | 11.4 L/min | 9.510e-12 m3/s/Pa | 3.79 |
| 0.5 mm | 200 bar | 16.1 L/min | 6.725e-12 m3/s/Pa | 5.37 |
| 2.0 mm | 50 bar | 32.3 L/min | 5.380e-11 m3/s/Pa | 0.67 |
| 2.0 mm | 100 bar | 45.6 L/min | 3.804e-11 m3/s/Pa | 0.95 |
| 2.0 mm | 200 bar | 64.6 L/min | 2.690e-11 m3/s/Pa | 1.34 |
<!-- damping:end -->
```

Two things fall out of it that are worth saying out loud, because both are the opposite of the
intuition. The damping *falls* as the valve opens: a wide-open valve lets the load move with the oil
barely rising in pressure, and a nearly closed one locks it. And the damping *falls* as the pressure
rises, because an orifice's slope goes as `Q / 2p` - a valve is a stiffer damper at low pressure than
at high, which no viscous dashpot does.

## Air in the oil, which is worth more than the oil

The Limits say a real oil's bulk modulus falls with entrained air, that the effect is worth a factor
of two, and that it is not in here at all. It is in now. Air is a gas and the oil is not: an
isothermal bubble has a compressibility of `1/p` against the oil's `1/beta`, so the two compliances
add in proportion to the volume each takes,

```
1 / beta_eff = 1 / beta + air_fraction / p
```

and everything downstream of the bulk modulus moves with it.

```bash
python3 -c "import bench; print(bench.air_markdown(bench.air_rows()))"
```
```
<!-- air:start -->
| air in the oil, by volume | effective bulk modulus | oil spring | frequency | damping ratio |
| ---: | ---: | ---: | ---: | ---: |
| 0.0% | 1.60 GPa | 9.57 MN/m | 69.6 Hz | 0.95 |
| 0.5% | 0.89 GPa | 5.32 MN/m | 51.9 Hz | 1.27 |
| 1.0% | 0.62 GPa | 3.68 MN/m | 43.2 Hz | 1.53 |
| 2.0% | 0.38 GPa | 2.28 MN/m | 34.0 Hz | 1.94 |
| 5.0% | 0.18 GPa | 1.06 MN/m | 23.2 Hz | 2.85 |
<!-- air:end -->
```

One per cent of air by volume - a figure a real system reaches after a badly bled fill, and which
nobody can see - takes 1.6 GPa to 0.62 at 100 bar, so the oil's spring falls from 9.57 to 3.68 MN/m
and the 50 kg on it rings at 43.2 Hz instead of 69.6. That is the factor of two the Limits were
pointing at, and it is a factor on the frequency too, because the frequency is the square root of the
same spring.

The damping goes the other way, and that is the part worth noticing: the valve's coefficient does not
change with the air, so a softer oil makes the same valve a relatively stronger damper - 0.95 to 1.53
at a 2 mm spool. So air in the oil does not simply soften the axis, it changes where it sits between
underdamped and locked, and it does it without touching the valve.

## Limits
## Limits

- **A model, not a machine.** No cylinder, valve or oil was measured. The bore, rod, stroke, pressure,
  bulk modulus and valve coefficients are all supplied values, and a real oil's bulk modulus falls with
  pressure and with temperature, and entrained air is in now (`effective_bulk_modulus_pa`, the
  section above): one per cent by volume takes 1.6 GPa to 0.62 at 100 bar, the oil's spring from 9.57
  to 3.68 MN/m, the frequency from 69.6 to 43.2 Hz and the damping ratio from 0.95 to 1.53. What is
  not modelled is air that comes out of solution at a different rate than it goes back in, and a bulk
  modulus that falls with pressure in the oil itself rather than only through the gas.
- **One volume, one pressure.** The two sides of the piston are separate volumes at different
  pressures and this treats one of them. No differential cylinder, no regeneration, no hose
  capacitance, and no leakage past the piston seal.
- **The valve is a linearised orifice.** `Q = Cd w x sqrt(2 dp / rho)` and its slope at an operating
  point; no spool dynamics, no lap, no dead band, no flow forces, and no pressure override.
- **The load is a mass on a spring.** No friction, no gravity, no structural compliance, and no
  external force. The frequency is the oil's and the mass's, and nothing else.
- **Steady state and small signal.** Force, speed and stiffness are algebraic; the damping ratio is a
  linearisation about one opening and one pressure, not a simulation.

## Layout

```
hydrolab/cylinder.py   the closed forms: force, speed, stiffness, valve, damping
bench.py               every table in this file, and the page
tests/test_hydrolab.py the checks, no pytest needed
docs/index.html        the page bench.py writes
```
