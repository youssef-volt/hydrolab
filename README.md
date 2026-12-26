# Hydrolab

<p align="center">
  <img alt="ci" src="https://github.com/youssef-volt/hydrolab/actions/workflows/ci.yml/badge.svg">
</p>

A cylinder and the valve that feeds it, in closed form: what it pushes, how fast it moves, how stiff
the oil and the hose make it, and what the valve's own opening does to the damping. Nothing here was measured; the
bore, the rod, the pressure, the oil and the valve's coefficients are plausible values for a small
press, and every one of them is a number you supply.

```bash
python3 bench.py                       # every table below, and the page
python3 tests/test_hydrolab.py         # 121 checks
```

The workflow in `.github/workflows/ci.yml` runs both of those on every push - it deletes `results/`
and `docs/`, regenerates them, and requires the README and the page back byte for byte and
`results/bench.json` back to a relative 1e-9 - so the badge is the check rather than a claim about it.
There is nothing to install: the bench and the checks are standard library only.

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
| 25 bar | 19.63 cm2 | 4.91 kN | 12.57 cm2 | 3.14 kN | 0.640 |
| 50 bar | 19.63 cm2 | 9.82 kN | 12.57 cm2 | 6.28 kN | 0.640 |
| 100 bar | 19.63 cm2 | 19.63 kN | 12.57 cm2 | 12.57 kN | 0.640 |
| 160 bar | 19.63 cm2 | 31.42 kN | 12.57 cm2 | 20.11 kN | 0.640 |
<!-- force:end -->
```

At 160 bar the 50 mm bore pushes 31.4 kN and pulls 20.1 kN - the rod costs 36% of the force in that
direction, which is the trade a single-rod cylinder makes and a through-rod one does not. The last
column is the area ratio the force and the speed both follow: 12.57/19.63 = 0.64, so the pull is 64% of
the push and the retract 1.56 times as fast.

## Speed

`v = Q / A`, so the same valve gives the two directions different speeds for the same reason.

```bash
python3 -c "import bench; print(bench.speed_markdown(bench.speed_rows()))"
```
```
<!-- speed:start -->
| flow | extend | retract | retract over extend |
| ---: | ---: | ---: | ---: |
| 2 L/min | 17.0 mm/s | 26.5 mm/s | 1.56 |
| 5 L/min | 42.4 mm/s | 66.3 mm/s | 1.56 |
| 10 L/min | 84.9 mm/s | 132.6 mm/s | 1.56 |
| 20 L/min | 169.8 mm/s | 265.3 mm/s | 1.56 |
<!-- speed:end -->
```

## The other side of the piston

The tables above put the rod side to tank. A cylinder pushing through a valve or a restrictor does not
have that: the rod side carries back pressure, and it is subtracted from the larger area. `p1 A1 - p2 A2`
is the whole of the static force, and the back pressure that brings it to nothing is the area ratio -
`p1 A1 / A2`, 156 bar on a 100 bar supply here. That is the number that lets a cylinder hold a load with
the pump running and a meter-out control on the rod side, and it is the same 1.56 the speed table gives
from the other side.

```bash
python3 -c "import bench; print(bench.differential_markdown(bench.differential_rows())); print(); print(bench.regeneration_markdown(bench.regeneration_rows()))"
```
```
<!-- differential:start -->
| back pressure on the rod side | net extending force | of the push | retracting force with the same pressure behind it |
| ---: | ---: | ---: | ---: |
| 0.00 bar | 19.63 kN | 100.0% | 12.57 kN |
| 25.00 bar | 16.49 kN | 84.0% | 7.66 kN |
| 50.00 bar | 13.35 kN | 68.0% | 2.75 kN |
| 100.00 bar | 7.07 kN | 36.0% | -7.07 kN |
| 156.25 bar | 0.00 kN | 0.0% | -18.11 kN |

| flow | extending | regenerating | faster by | force regenerating | force pushing | of the push |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 L/min | 17.0 mm/s | 47.2 mm/s | 2.78 | 7.07 kN | 19.63 kN | 36.0% |
| 5 L/min | 42.4 mm/s | 117.9 mm/s | 2.78 | 7.07 kN | 19.63 kN | 36.0% |
| 10 L/min | 84.9 mm/s | 235.8 mm/s | 2.78 | 7.07 kN | 19.63 kN | 36.0% |
| 20 L/min | 169.8 mm/s | 471.6 mm/s | 2.78 | 7.07 kN | 19.63 kN | 36.0% |
<!-- differential:end -->
```

Regeneration is the same equation with both sides on the supply. The annulus oil goes back into the bore
instead of to tank, so the volume that has to be filled per millimetre of travel is the rod's own area,
and the cylinder extends at `Q / A_rod` - 2.78 times faster than the plain circuit, on 36% of the force.
That is the trade a press makes on its approach: fast and weak until it touches the work, then switched
to the full area.

What is not in it: the pressure drop through the valve and the line, which a real regenerated circuit
has on both paths and which decides how equal the two side pressures actually are, and the spool that
does the switching.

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

The `A` in that formula is the annulus, and the `V` is the whole stroke's worth of oil: one side of
the piston, taken at one position. The section below has both sides.

## Both sides of the piston, which is a spring that depends on where it is

The Limits say the dynamics are one volume at one pressure, and the table above is that volume - the
annulus, holding the whole stroke's worth of oil, at every position. A differential cylinder has oil on
both faces. Moving the piston squeezes one volume and stretches the other, and both resist the same
displacement, so the two springs are in parallel:

```
k = beta A_b^2 / V_b + beta A_r^2 / V_r
```

Each term collapses to `beta A / length`, because each volume is an area times a length: a side's
stiffness is set by its area and by how much oil is left in it, not by the square of the area. That is
why the axis has no single frequency - at one end of the stroke the volume behind the piston is the
dead volume alone, at the other end the annulus is, and in the middle neither is.

```bash
python3 -c "import bench; print(bench.two_volume_markdown(bench.two_volume_rows()))"
```
```
<!-- two_volume:start -->
| piston at | bore-side oil | annulus oil | the axis, both sides | frequency | the same with the annulus to tank | frequency |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 mm | 19.6 cm3 | 263.9 cm3 | 323.73 MN/m | 405.0 Hz | 314.16 MN/m | 398.9 Hz |
| 50 mm | 117.8 cm3 | 201.1 cm3 | 64.93 MN/m | 181.4 Hz | 52.36 MN/m | 162.9 Hz |
| 100 mm | 216.0 cm3 | 138.2 cm3 | 46.84 MN/m | 154.0 Hz | 28.56 MN/m | 120.3 Hz |
| 150 mm | 314.2 cm3 | 75.4 cm3 | 53.15 MN/m | 164.1 Hz | 19.63 MN/m | 99.7 Hz |
| 200 mm | 412.3 cm3 | 12.6 cm3 | 216.02 MN/m | 330.8 Hz | 14.96 MN/m | 87.1 Hz |

The axis is stiffest at its ends and softest in the middle: 154.0 Hz at mid-stroke, 405.0 at
the cap end and 330.8 at the rod end, against the 69.6 Hz the annulus alone gives in the
table above. Both faces hold oil and both resist the same displacement, so the springs are
in parallel and each one is ``beta A / length`` - which is why the frequency is a function
of where the piston is and not a property of the cylinder. Porting the annulus to tank is
the control, and it says where the difference comes from: at mid-stroke the bore alone gives
120.3 Hz against 154.0 because the annulus is carrying a real share of it, while at the cap
end the two are within two per cent of each other because the annulus has been squeezed to
nothing and the bore side is the whole spring. So the single number above is neither the top
nor the bottom of this one, and a designer who sizes a servo axis from it is 2.2 times off
at mid-stroke.
<!-- two_volume:end -->
```

Two things are wrong with a single number here, and the smaller one is the side. The annulus is the
wrong side for a cylinder pushing a load - the pressure that holds the load acts on the bore - so the
table above understates even the one-volume model: 69.6 Hz against 87.1 with the bore's area at the same
full-stroke volume. The larger one is that neither is the axis. With both faces trapped it is 154 Hz at
mid-stroke, 405 at the cap end and 331 at the rod end, so the frequency is a function of where the
piston is, and a servo axis sized from one number is 2.2 times off at the middle of its own stroke. The
single-volume numbers elsewhere in this file are the annulus at full stroke and are left as they are
rather than silently rescaled in place: the Limits now says which side they are, and this section is the
answer to it.

## A regenerated circuit, which is soft as well as fast

The section above prices an axis with both faces trapped. A regenerated circuit is the same cylinder
with the two sides connected: the annulus discharges into the bore side instead of to tank. The Limits
said it was not modelled, because "the two sides' pressures are set by the circuit and not by the
oil's compression alone", and the spring is the same `beta A^2 / V` the whole file is built on - with
the area that actually moves and the volume that actually holds it. The piston displaces the rod's
area per millimetre, and the oil it displaces is both sides together, so both numbers are already here:
the bore, the rod, the stroke and the valve.

```bash
python3 -c "from hydrolab import cylinder as C; print(C.regenerative_markdown(C.regenerative_rows()))"
```
```
<!-- regen_stiffness:start -->
| piston at | plain extending | regenerating | softer by | frequency, plain | frequency, regenerating | damping ratio, regenerating |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 mm | 314.16 MN/m | 2.82 MN/m | 111.4 | 398.9 Hz | 37.8 Hz | 1.75 |
| 50 mm | 52.36 MN/m | 2.51 MN/m | 20.9 | 162.9 Hz | 35.6 Hz | 1.85 |
| 100 mm | 28.56 MN/m | 2.26 MN/m | 12.7 | 120.3 Hz | 33.8 Hz | 1.95 |
| 150 mm | 19.63 MN/m | 2.05 MN/m | 9.6 | 99.7 Hz | 32.2 Hz | 2.05 |
| 200 mm | 14.96 MN/m | 1.88 MN/m | 8.0 | 87.1 Hz | 30.9 Hz | 2.14 |

The plain column is the control and it is the table above's own annulus-to-tank number:
28.56 MN/m at mid-stroke, against 46.84 for the same axis with both faces trapped. The
regenerated circuit connects the two sides, so the oil it holds is the two volumes together
- 354 cm3 at mid-stroke - and the area it pushes on is the rod's, 7.07 cm2 against the
bore's 19.63. The same cylinder is therefore 12.7 times softer there, and it holds 7.07 kN
where the plain circuit holds 19.63: the force table's 36% in another currency. The
frequency comes with it, 33.8 Hz against 120.3, so a press on its approach rings at a third
of the frequency it rings at once it has switched to the full area.

The second thing in the table is how little the regenerated axis moves with position: 37.8
Hz at the cap end and 30.9 at the rod end, a factor of 1.22, against 398.9 and 87.1 on the
plain circuit, a factor of 4.58. The reason is the volume. The oil the two sides share goes
from 284 to 425 cm3 over the stroke, because the bore gains exactly what the annulus loses
and the difference is the rod's area, while the bore side alone goes from 19.6 to 412 cm3.
So the plain axis is stiffest exactly where the regenerated one is not - 111 times stiffer
at the cap end, where its whole spring is the dead volume behind the piston.

The damping goes the other way, and it is the air section's result again: the valve is the
same valve, so a softer spring makes it a relatively stronger damper. In regeneration the
coefficient is ``A_r^2 / G`` against the plain circuit's ``A_b^2 / G``, and the spring falls
further than the area does, so it rises from the plain circuit's 1.34 to 1.95 at mid-stroke.
The plain column's numbers are the bore side at its own volume and not the annulus at full
stroke that the damping table above quotes - the same formula on a different volume, which
is why 1.34 is not 0.95. What follows is that a regenerated circuit is not only fast and
weak: it is soft, and it is the better damped of the two, and the number a servo loop is
sized on - the frequency - is the one that moved most.
<!-- regen_stiffness:end -->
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

## The spool's lap, which is a dead band before it is anything else

The Limits say the valve is a linearised orifice with "no spool dynamics, no lap, no dead band". A lap
is the cheapest of those to add and the one a reader can act on, because it is a machining tolerance: a
closed-centre spool's lands overlap the ports by a few per cent of travel, so the ports stay shut
through a band either side of centre and the gain there is not small but zero. The spool travel is
supplied - 5 mm each way from centre - and the lap is swept as a fraction of it, from an open-centre
valve with none to a closed-centre one with 10%, which is at the coarse end of what a load-holding
spool is made with.

<!-- lap:start -->
| lap, per cent of travel | dead band each side | travel for a 20 L/min demand | of which the lap | gain at centre | flow at half travel | the same with no lap |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 0.000 mm | 0.876 mm | 0% | 0.38 | 57.1 L/min | 57.1 L/min |
| 1% | 0.050 mm | 0.926 mm | 5% | 0.00 | 55.9 L/min | 57.1 L/min |
| 2% | 0.100 mm | 0.976 mm | 10% | 0.00 | 54.8 L/min | 57.1 L/min |
| 5% | 0.250 mm | 1.126 mm | 22% | 0.00 | 51.4 L/min | 57.1 L/min |
| 10% | 0.500 mm | 1.376 mm | 36% | 0.00 | 45.6 L/min | 57.1 L/min |

The zero-lap row is the control: it has no dead band, its gain at centre is the linearised
slope 0.3804 m2/s, and its flow at half travel is the orifice's own. A 10% lap - 0.50 mm
each side of centre on a 5 mm spool - shuts the port through that band, so the gain there is
exactly zero and a 20 L/min demand takes 1.38 mm of travel of which the lap is 36%. At half
travel the same valve passes 45.6 L/min against the open valve's 57.1 - the lap is a fixed
offset on the opening, so it costs that share of the flow at every travel, not only at the
ends. What it adds to that is the first 0.5 mm of every move, and it hands it to a
controller as a dead zone with no gain in it, which is what an integrator winds up across
and what a positioning loop limit-cycles around.
<!-- lap:end -->

The zero-lap row is the control: no dead band, the linearised gain at centre, and the orifice's own
flow at half travel. Everything the lap does follows from the port being shut rather than narrow. It
adds its width to the travel a given flow needs, so a 20 L/min demand on a 10% lap spends 36% of its
travel opening the port and the rest passing oil; it costs the same share of the flow at every travel,
because it is a fixed offset on the opening rather than a scale on it; and it hands the controller a
dead zone with no gain in it, which is what an integrator winds up across and what a positioning loop
limit-cycles around. What it does not change is the slope once the port is open, which is why the
damping numbers in the section above survive it - a valve's damper is its open-port slope, and a lap
is a question about where the port starts, not how steep it is.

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

## A hanging load, which is a force and also a pressure

The Limits say the load is a mass on a spring with "no gravity". A hanging load is not only a force:
it pressurises the oil it stands on, and the oil's bulk modulus falls with pressure through whatever
gas is entrained in it, so the spring the mass sits on depends on the mass. `hanging_load_rows` sweeps
it at two air contents, and the no-air column is the control - nothing about that spring is
pressure-dependent, so it must not move at all.

```bash
python3 -c "import bench; print(bench.hanging_load_markdown(bench.hanging_load_rows()))"
```
```
| load hung on the rod | mass the spring carries | pressure it stands on | entrained air | effective bulk modulus | the oil's spring | frequency |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 kg | 50 kg | 2.5 bar | 0% | 1.60 GPa | 14.96 MN/m | 87.1 Hz |
| 0 kg | 50 kg | 2.5 bar | 1% | 0.02 GPa | 0.23 MN/m | 10.8 Hz |
| 100 kg | 150 kg | 7.5 bar | 0% | 1.60 GPa | 14.96 MN/m | 50.3 Hz |
| 100 kg | 150 kg | 7.5 bar | 1% | 0.07 GPa | 0.67 MN/m | 10.6 Hz |
| 250 kg | 300 kg | 15.0 bar | 0% | 1.60 GPa | 14.96 MN/m | 35.5 Hz |
| 250 kg | 300 kg | 15.0 bar | 1% | 0.14 GPa | 1.28 MN/m | 10.4 Hz |
| 500 kg | 550 kg | 27.5 bar | 0% | 1.60 GPa | 14.96 MN/m | 26.2 Hz |
| 500 kg | 550 kg | 27.5 bar | 1% | 0.23 GPa | 2.19 MN/m | 10.0 Hz |
```

Two things are worth reading. With no air the spring is 14.96 MN/m at every load and the frequency
falls from 87.1 to 26.2 Hz only because the mass rose - that is `1 / sqrt(m)` and nothing else, which
is the control saying the sweep measures what it claims to. With one per cent of air the spring itself
moves, from 0.23 to 2.19 MN/m, a factor of 9.5 as the weight pressurises the gas - and the frequency
barely moves, 10.8 to 10.0 Hz across a ten-fold load, because the stiffening nearly cancels the extra
mass. So an axis with air in its oil has a frequency that says almost nothing about what it is
holding, and an axis with clean oil has one that says everything about it.

What this does not do: the pressure is the static one the weight makes, so this is the linearisation
point and not a simulation, and the gas is taken as in equilibrium with the oil. Air that comes out of
solution slowly is still absent, and so is a load that is accelerating.

## The seal's clearance, which leaks but does not damp

The Limits said there was no leakage past the piston seal. A seal is a ring with a radial clearance
`h` over a land `L`, and the oil crosses it as pressure-driven flow between two surfaces of width
`pi D`:

```
Q = pi D h^3 dp / (12 mu L)
```

which is the second way out of the trapped volume, and the only one open when the valve is shut.
`seal_leak_m3_s` is that flow and `seal_coeff_m3_s_pa` is its slope, so it goes into the same
`damping_ratio` the valve does. The clearance is the supplied number nobody measures once the cylinder
is assembled, so it is swept; the viscosity is ISO VG 46 at 40 C, 46 mPa s, from the same tables the
density and the bulk modulus come from.

<!-- leak:start -->
| seal clearance | leakage at 100 bar | piston creep | share of the valve's flow coefficient | damping ratio on the seal alone |
| ---: | ---: | ---: | ---: | ---: |
| 1 um | 0.28 uL/s | 0.82 mm/h | 0.0001% | 1268144 |
| 2 um | 2.28 uL/s | 6.52 mm/h | 0.0006% | 158518 |
| 5 um | 35.57 uL/s | 101.90 mm/h | 0.0094% | 10145 |
| 10 um | 284.56 uL/s | 815.22 mm/h | 0.0748% | 1268 |
| 20 um | 2276.52 uL/s | 6521.74 mm/h | 0.5984% | 159 |
<!-- leak:end -->

The cube is the whole story: from a micron to twenty the flow goes up eight thousand times, and the
creep with it, 0.8 mm/h to 6.5 m/h at 100 bar. On a 50 mm bore, 5 um of clearance drifts the piston
100 mm/h under a held load, which is a number a designer can use and one the Limits could not give.

Against the valve it is nothing. At a 2 mm spool and 100 bar the valve's coefficient is
3.8e-11 m3/(s Pa) and even a 20 um clearance is 0.6% of it, so the damping ratio goes from 1.81 to
1.80 - every damping number in this file survives the omission, which is worth knowing rather than
assuming. What the seal does change is the shut case: with the valve closed it is the only path out of
the volume, and a 20 um clearance alone gives the load a damping ratio of 159, so a shut valve leaves
the axis locked rather than ringing. The Limits said there was no leakage; the honest version is that
there is leakage, it is stiff, it drifts, and it does not touch the valve's numbers.

## The hose, which is the third spring in the circuit

The Limits said there was no hose capacitance. There is one: the line between the valve and the
cylinder holds oil, and its wall moves. A thin-walled tube held axially at its fittings carries a
hoop strain of `p D (1 - nu^2) / (2 t E)`, the bore grows with it and the volume goes as the square
of the bore, so

```
dV/dp = V_h D (1 - nu^2) / (t E)
```

which is a capacitance in the same units as the oil's `V / beta`, and the two add:

```
k = A^2 / (V / beta + C_hose)
```

That is the bookkeeping the air section above already uses, and it is the same physics: one
compliance from a gas, one from a wall, both in parallel with the oil's own. `hose_compliance_m3_pa`
is the wall's, and `equivalent_bulk_modulus_pa` reports the pair as the modulus the cylinder's own
volume would need to be that soft.

```bash
python3 -c "import bench; print(bench.hose_markdown(bench.hose_rows()))"
```
```
<!-- hose:start -->
| the wall's hoop modulus | the hose's compliance over the oil's | equivalent bulk modulus | oil spring | frequency | damping ratio |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 10 MPa | 96.53 | 0.016 GPa | 0.10 MN/m | 7.1 Hz | 9.37 |
| 100 MPa | 9.653 | 0.150 GPa | 0.90 MN/m | 21.3 Hz | 3.10 |
| 1000 MPa | 0.9653 | 0.814 GPa | 4.87 MN/m | 49.7 Hz | 1.33 |
| 10000 MPa | 0.09653 | 1.459 GPa | 8.73 MN/m | 66.5 Hz | 0.99 |
| 30000 MPa | 0.03218 | 1.550 GPa | 9.28 MN/m | 68.6 Hz | 0.96 |
<!-- hose:end -->
```

The modulus is the whole story, and the number that matters is not the rubber's. A plain tube of
10 MPa gives the hose 96 times the oil's compliance and the axis rings at 7.1 Hz instead of 69.6:
the hose is then the spring and the oil is beside the point. A braided hose is not that. Two layers
of 0.4 mm wire at 70% coverage on 200 GPa is an `E t` of 1.1e8 N/m, which over the 3.7 mm wall is
30 GPa, and at that modulus a metre of it is 3.2% of the oil's compliance: 1.4% off the frequency,
69.6 to 68.6, and nothing off the damping ratio, 0.95 to 0.96. The crossover is at 0.97 GPa of hoop
modulus, where the hose equals the oil; the braid sits thirty times above it and the rubber a
hundred times below.

Two things follow. A hose is not much softer than a pipe: a steel tube of the same bore with a 1 mm
wall is an `E t` of 2.0e8, less than twice the braid's, so what makes a hydraulic hose stiff is the
braid and not the liner, and a hose without one is not a spring in the circuit, it is the circuit.
And length is linear where the modulus is not: 5 m of the braided hose is 16% of the oil's
compliance and takes the axis to 64.6 Hz, while 5 m of the plain tube is 483 times the oil's and
takes it to 3.2 Hz.

The hose is a capacitance in that section and not a line, and the section below asks how far that
holds: not as far as the quarter wave, because a lumped capacitance has the hose's compliance and none
of the oil's mass inside it, and that mass is a series inertance.

## The hose as a line, which is not only a quarter-wave question

The section above models the hose as a capacitance and says why that is enough: the oil carries sound
at `sqrt(beta/rho) = 1372` m/s, so a metre of line has its quarter wave at 343 Hz and the axis is at
70 Hz. The Limits repeat the caveat - a line whose quarter wave is near the axis is not modelled.

That caveat is true and it is not the whole of it. A lumped capacitance has the hose's compliance and
none of the oil's mass inside the hose, and that mass is a series inertance between the valve and the
cylinder: it adds to what the valve has to drive, which lowers the axis whether or not a quarter wave
is anywhere near it. `line_resonance_hz` is the same circuit with the hose as a lossless line -
`Z0 = rho c / A_h`, the cylinder's `V/beta` and the mass as the load at the far end, and the valve end
a pressure node, so the axis is the first root of

```
tan(k L) = -(omega m / A^2 - 1 / (omega C)) / Z0,      k = omega / c
```

solved by bisection below the quarter wave.

```bash
python3 -c "import bench; print(bench.hose_line_markdown(bench.hose_line_rows()))"
```
```
<!-- hose_line:start -->
| hose length | lumped capacitance | as a line | lumped over line | quarter wave | the hose's own oil |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 m | 69.09 Hz | 64.33 Hz | 1.074 | 686 Hz | 0.03 kg |
| 1.0 m | 68.55 Hz | 59.93 Hz | 1.144 | 343 Hz | 0.07 kg |
| 2.0 m | 67.51 Hz | 52.76 Hz | 1.279 | 171 Hz | 0.13 kg |
| 4.0 m | 65.55 Hz | 42.19 Hz | 1.554 | 86 Hz | 0.27 kg |

The lumped model is not wrong only near the quarter wave. At 0.5 m the two agree to 7%, at
1.0 m the lumped one is 14% high, and by 4.0 m it is 55% high while the quarter wave is
still 2.0 times the axis frequency. What the lumped model leaves out is the mass of oil in
the hose - 0.27 kg at 4.0 m - which is a series inertance, and a series inertance lowers a
resonance the way an added mass always does. So the Limits' sentence needs one qualifier: it
is not only a line whose quarter wave is near the axis that is unmodelled, it is any line
long enough for its oil to weigh something.
<!-- hose_line:end -->
```

## The spool takes time to arrive, and the axis pays for it in damping

The lap section ends by saying what it does not model: the lap is a static dead band, not the lag a
real spool has on its way through one. A spool is a mass on a pilot pressure and it arrives with a
time constant, and that time constant costs two things. The first is the axis's damping. The valve
sets the damping through its pressure-flow coefficient `G`, and a spool with a lag sits in series with
it, so at a frequency `w` the coefficient the oil sees is `G / (1 + j w tau)`: the part of the damping
that is in phase with velocity falls as `1 / (1 + (w tau)^2)` and the rest becomes a spring. At the
axis's own frequency a 2 ms spool is 41 degrees of phase, and the damping ratio is what is left. The
second is the lap: a lap is a distance, and a spool that takes time to travel turns it into a time -
the flow starts when the spool has crossed the lap, `-tau ln(1 - lap / travel)` after the command,
which is the dead time a controller sees rather than the distance.

```bash
python3 -c "from hydrolab import cylinder as C; print(C.spool_lag_markdown(C.spool_lag_rows()))"
```
```
<!-- spool_lag:start -->
| the spool's time constant | the phase it adds at the axis | of its flow it delivers there | the axis's damping ratio | the lap, as a time |
| ---: | ---: | ---: | ---: | ---: |
| 0.0 ms | 0.0 deg | 1.00 | 0.95 | 0.00 ms |
| 0.5 ms | 12.3 deg | 0.98 | 0.91 | 0.05 ms |
| 1.0 ms | 23.6 deg | 0.92 | 0.80 | 0.11 ms |
| 2.0 ms | 41.2 deg | 0.75 | 0.54 | 0.21 ms |
| 5.0 ms | 65.4 deg | 0.42 | 0.16 | 0.53 ms |
| 10.0 ms | 77.1 deg | 0.22 | 0.05 | 1.05 ms |

The zero row is the control: no lag, no phase, the damping ratio 0.95 the tables above
quote, and a lap that is a distance rather than a time. The damping halves at 1 / w = 2.3
ms, which is where the spool's time constant reaches a radian at the axis's own 70 Hz - the
2 ms row is 0.54, just above half, and by 10.0 ms it is 0.05 against 0.95, with 77 degrees
of phase in series with the valve. That is the statement the lap section could not make: a
lap costs travel, and a lap plus a spool costs damping, because the spool crosses it late
and slowly rather than instantly. The last column is the same fact in the units a controller
sees: the 10% lap, which is 0.50 mm on a 5 mm spool, is a 1.05 ms dead time at the slowest
spool here and no dead time at all at the fastest.
<!-- spool_lag:end -->
```

The zero row is the control and it has to reproduce the damping ratio the tables above quote, which
it does: 0.95, no phase, and a lap crossed in no time. What the sweep says is that the axis's damping
is a property of the axis and the spool together rather than of the valve alone - it halves at
`1 / w`, 2.3 ms here, and a 10 ms spool leaves 0.05 of the 0.95 the valve is credited with. So a
frequency quoted for a hydraulic axis is a frequency for a spool that is fast against it, and this
one is 70 Hz, which is where a 1 ms valve is the boundary rather than a comfortable choice.

## The spool's flow force, and the pressure override

The Limits end on two things the valve does not have: the flow force on its spool, and the pressure
override. Both come off the same jet.

Oil that turns a corner to leave a port carries momentum with it, and the spool feels the reaction.
Written with the jet's own velocity the force is ``rho Q v cos(theta)`` with ``v = Q / (Cd A)``;
written with the pressure drop it is ``2 Cd A dp cos(theta)``, and the two are the same expression
when ``Q`` is the flow that drop drives through that area - which is one of the checks. The force
pushes the spool toward closing its port, so a solenoid holds against the flow it is passing and not
only against its spring.

The override is the other side of the same coin. A relief valve cracks at its setting with no flow;
passing a flow needs a pressure drop across its port, so the pressure it holds is the setting plus
that drop, ``rho v^2 / 2``. That is what the circuit actually sees above the number on the valve.

```sh
python3 -c "from hydrolab import cylinder as C; print(C.flow_force_markdown(C.flow_force_rows()))"
```

<!-- flow_force:start -->
| port area | 5 L/min | 10 L/min | 20 L/min | 40 L/min |
| ---: | ---: | ---: | ---: | ---: |
| 2 mm2 | 19.2 bar, 1.7 N | 76.8 bar, 6.8 N | 307.1 bar, 27.3 N | 1228.5 bar, 109.2 N |
| 5 mm2 | 3.1 bar, 0.7 N | 12.3 bar, 2.7 N | 49.1 bar, 10.9 N | 196.6 bar, 43.7 N |
| 10 mm2 | 0.8 bar, 0.3 N | 3.1 bar, 1.4 N | 12.3 bar, 5.5 N | 49.1 bar, 21.8 N |
| 20 mm2 | 0.2 bar, 0.2 N | 0.8 bar, 0.7 N | 3.1 bar, 2.7 N | 12.3 bar, 10.9 N |

Each cell is the pressure the circuit sees above its setting, and the force the solenoid has
to hold, off the same jet. At the smallest port and the largest flow the override is 1228
bar - 1228% of the setting - and the flow force is 109.2 N, a solenoid's worth of force
spent holding a spool against its own flow. At 20 mm2 the same flow costs 12.3 bar and 10.9
N. Both go as the square of the flow, but they fall differently with the port: doubling the
area quarters the override and only halves the force, so the port is sized on the override
and the solenoid on the force. The 2 mm2 rows are not a valve at all - at 20 L/min that port
needs 307% of the setting across itself, which is a restrictor wearing a relief valve's
name.
<!-- flow_force:end -->

Two controls sit in the arithmetic rather than in the table: zero flow gives zero force and zero
override on both forms, and a jet at ninety degrees to the axis pushes nothing along it - the cosine
is the whole of the angle's effect, so a port that turns the flow fully sideways has no steady force
at all. What is not modelled is the transient: a spool that is moving sees a flow force that changes
as its port opens, and this is the steady number at a fixed opening.

## The flow force as a spring, and the spool it can destabilise

The flow-force section ends by saying the transient is not modelled. Most of the transient is, though,
and it needs no dynamics: the force is proportional to the open area, the area is the land width times
the travel, so the force has a gradient with respect to the spool's own position. That gradient is a
stiffness - ``2 Cd w dp cos(theta)`` - and it pushes the spool further open, which means it subtracts
from whatever spring holds the spool at centre. A gradient larger than the spring's leaves the spool
with no equilibrium inside its travel: it runs to a stop, and a proportional valve becomes on or off.

```sh
python3 -c "from hydrolab import cylinder as C; print(C.spool_stability_markdown(C.spool_stability_rows()))"
```

<!-- flow_gradient:start -->
| centring spring | supply pressure | the flow force's gradient | net stiffness | stable |
| ---: | ---: | ---: | ---: | :---: |
| 5 N/mm | 20 bar | 3.6 N/mm | +1.4 N/mm | yes |
| 5 N/mm | 50 bar | 8.9 N/mm | -3.9 N/mm | no |
| 5 N/mm | 100 bar | 17.8 N/mm | -12.8 N/mm | no |
| 5 N/mm | 200 bar | 35.6 N/mm | -30.6 N/mm | no |
| 10 N/mm | 20 bar | 3.6 N/mm | +6.4 N/mm | yes |
| 10 N/mm | 50 bar | 8.9 N/mm | +1.1 N/mm | yes |
| 10 N/mm | 100 bar | 17.8 N/mm | -7.8 N/mm | no |
| 10 N/mm | 200 bar | 35.6 N/mm | -25.6 N/mm | no |
| 20 N/mm | 20 bar | 3.6 N/mm | +16.4 N/mm | yes |
| 20 N/mm | 50 bar | 8.9 N/mm | +11.1 N/mm | yes |
| 20 N/mm | 100 bar | 17.8 N/mm | +2.2 N/mm | yes |
| 20 N/mm | 200 bar | 35.6 N/mm | -15.6 N/mm | no |
| 40 N/mm | 20 bar | 3.6 N/mm | +36.4 N/mm | yes |
| 40 N/mm | 50 bar | 8.9 N/mm | +31.1 N/mm | yes |
| 40 N/mm | 100 bar | 17.8 N/mm | +22.2 N/mm | yes |
| 40 N/mm | 200 bar | 35.6 N/mm | +4.4 N/mm | yes |

The gradient does not depend on the spool's velocity at all - it is the slope of the steady
force against opening - so a moving spool feels it as a spring and not as a drag, which is
why it is the one part of the transient that can be priced without a dynamic model. At 200
bar it is 35.6 N/mm, so a 5 N/mm centring spring has 1.4 N/mm of net stiffness left and a 40
N/mm one has lost the argument entirely: the ratio is 7.11, the net is negative, and the
spool has no equilibrium between its stops. The stiffest spring in the table only wins at
the lowest pressure. What is not here is the added mass of the oil in the port, which is a
velocity-dependent term and needs a dynamic model this file does not carry.
<!-- flow_gradient:end -->

What is still not here is the velocity-dependent part of the transient: the oil in the port has mass,
and a spool that is accelerating it feels an added mass as well as this stiffness. That term needs a
dynamic model of the oil column and is not in this file.

## A valve on each side, which is a pressure neither of them chose

The Limits say the back-pressured circuit is missing: one valve on the inlet, so the rod side is
whatever the return line happens to be. Put a second valve there and the two pressures are set by two
orifices and the load at once. It has a closed form, because an orifice's drop is `Q^2 / k` with
`k = 2 (Cd w x)^2 / rho`, so the force balance is linear in `Q^2`:

    Q = sqrt((A1 Ps - A2 Pt - F) / (A1/k_in + A2/k_out))

```bash
python3 -c "from hydrolab import cylinder as C; print(C.back_pressured_markdown(C.back_pressured_rows()))"
```
```
<!-- back_pressure:start -->
| inlet opening (mm) | load (kN) | speed (mm/s) | inlet pressure (bar) | rod-side pressure (bar) | the same circuit with an open return (mm/s) | it costs |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.20 | 0 | 38.6 | 0.6 | 1.0 | 38.7 | 0% |
| 0.50 | 0 | 95.0 | 3.8 | 6.0 | 96.9 | 2% |
| 1.00 | 0 | 179.9 | 13.8 | 21.6 | 193.7 | 7% |
| 2.00 | 0 | 302.6 | 39.0 | 61.0 | 387.5 | 22% |
| 0.20 | 10 | 27.1 | 51.2 | 0.5 | 27.1 | 0% |
| 0.50 | 10 | 66.5 | 52.8 | 2.9 | 67.9 | 2% |
| 1.00 | 10 | 126.0 | 57.7 | 10.6 | 135.7 | 7% |
| 2.00 | 10 | 212.0 | 70.1 | 29.9 | 271.4 | 22% |

Two orifices in series do not halve the flow, and the table is the reason to care: the rod
side is now at a pressure the load and the return valve choose between them, so the same
inlet opening delivers less speed than it would against an open return - 22% less at the
widest opening here, with the rod side at 61 bar where the single-valve circuit would have
it at zero. The control is the closed form itself: widen the return valve towards a pipe and
the rod-side pressure goes to the tank and the speed to the single-valve number, which is
the check the suite holds.
<!-- back_pressure:end -->
```

## Limits

- **A model, not a machine.** No cylinder, valve or oil was measured. The bore, rod, stroke, pressure,
  bulk modulus and valve coefficients are all supplied values, and a real oil's bulk modulus falls with
  pressure and with temperature, and entrained air is in now (`effective_bulk_modulus_pa`, the
  section above): one per cent by volume takes 1.6 GPa to 0.62 at 100 bar, the oil's spring from 9.57
  to 3.68 MN/m, the frequency from 69.6 to 43.2 Hz and the damping ratio from 0.95 to 1.53. What is
  not modelled is air that comes out of solution at a different rate than it goes back in, and a bulk
  modulus that falls with pressure in the oil itself rather than only through the gas.
- **One volume, one pressure.** The two sides of the piston are separate volumes at different
  pressures. The static force has both of them in now (`differential_force_n`,
  `stall_back_pressure_pa`, the section above): a 50 mm bore on a 30 mm rod loses its whole capacity at
  1.56 times its supply pressure on the rod side, and a regenerated circuit runs at `Q / A_rod`, 2.78
  times the plain extending speed on 36% of the force (`regeneration_force_n`). What is still one
  volume at one pressure was the dynamics, and the section below prices both sides: the stiffness, the
  frequency and the damping ratio in the tables above are the annulus at the whole stroke's worth of
  oil, and with both faces trapped the axis runs from 154 Hz at mid-stroke to 405 at the cap end. Those
  single-volume numbers are the annulus and not the bore, which this list used to get wrong, and they
  are left as they are rather than rescaled in place. A regenerated circuit is in now
  (`regenerative_stiffness_n_per_m`, `regenerative_rows`, the section above): with the annulus
  discharging into the bore side, the pair holds the rod's area per millimetre and both volumes
  together, so at mid-stroke the same cylinder is 12.7 times softer than the plain one - 2.26 MN/m
  against 28.56 - and rings at 33.8 Hz against 120.3, on 36% of the force and 2.78 times the speed.
  Its frequency barely moves along the stroke, 37.8 to 30.9 Hz, because the oil the two sides share
  changes only by the rod's area times the stroke. The two sides are taken at one pressure for the
  spring, with the valve's drop between them carried in the damping instead. The back-pressured circuit is in now
  (`back_pressured_speed_m_s`, the section above): a second valve on the rod side sets that
  pressure, and with both drops as `Q^2 / k` the two orifices and the load solve in closed form.
  A return valve open by 2 mm takes 22% of the speed at the widest inlet here and puts the rod
  side at 61 bar, and what is still missing is the load's own acceleration, not the circuit. The hose's
  capacitance is in now (`hose_compliance_m3_pa`, the section above): a metre of braided hose is
  3.2% of the oil's compliance and costs 1.4% of the frequency, while an unbraided one is 96 times
  the oil's and takes the axis from 69.6 Hz to 7.1 - but it enters as a lumped capacitance, so a
  line whose quarter wave is near the axis frequency (343 Hz at a metre, 213 Hz with one per cent
  of air) is not modelled, and the wall's modulus is supplied rather than measured. The line is in now
  (`line_resonance_hz`, the section below), and it says the lumped capacitance was worse than that
  caveat implied: it has none of the hose's own oil mass, so it is 7% high at half a metre, 14% at one
  and 55% at four, all of them well below the quarter wave. Leakage past
  the piston seal is in now (`seal_leak_m3_s`, the section above) as laminar flow in the annulus,
  and it is a leak rather than a damper: a 5 um clearance drifts the piston 100 mm/h at 100 bar
  while adding 0.01% to the valve's flow coefficient, so every damping number here survives it -
  but a real lip seal's leakage is not a plain annulus, and the clearance is supplied, not
  measured.
- **The valve is a linearised orifice.** `Q = Cd w x sqrt(2 dp / rho)` and its slope at an operating
  point; no spool dynamics, no flow forces, and no pressure override. The lap is in now
  (`lap_rows`, the section above): a closed-centre spool's overlap shuts the port through a band either
  side of centre, where the gain is exactly zero, so a 10% lap on a 5 mm spool costs the first 0.5 mm of
  every move and 36% of the travel a 20 L/min demand needs. The spool travel and the lap are supplied
  rather than measured. The spool's own dynamics is in now (`spool_lag_rows`, the section above), and
  it is what the lap was missing: a first-order lag in series with the valve turns the pressure-flow
  coefficient the damping rides on into `G / (1 + j w tau)`, so the damping the valve is credited with
  falls as `1 / (1 + (w tau)^2)` and the lap becomes a time rather than a distance. The damping halves
  at `1 / w` - 2.3 ms at this axis's 70 Hz - and a 10 ms spool leaves 0.05 of the 0.95 the tables above
  quote, so a frequency quoted for a hydraulic axis is a frequency for a spool that is fast against it.
  Both are in now (`flow_force_rows`, the section below): the steady force on the spool is
  `rho Q v cos(theta)` and the override is `rho v^2 / 2` off the same jet, so at 20 L/min a 5 mm2 port
  holds 49 bar above a 100 bar setting and pushes 10.9 N on the spool - and a 2 mm2 port would need
  307% of the setting across itself, which is a restrictor rather than a valve. What is still absent
  is the velocity-dependent part of it: the quasi-static gradient is a stiffness now
  (`spool_stability_rows`, the section below), 17.8 N/mm at 100 bar on a 4 mm land, which beats a
  10 N/mm centring spring and leaves a 20 N/mm one 2.2 N/mm of net stiffness - but the added mass of
  the oil in the port is a dynamic term and is not modelled.
- **The load is a mass on a spring.** No friction, no structural compliance, and no external force,
  and gravity enters only as a static pressure: `hanging_load_rows`, the section above, sweeps a
  hanging load and finds that the weight reaches the spring through the gas and nowhere else. With no
  entrained air the spring is 14.96 MN/m at every load and the frequency falls from 87.1 to 26.2 Hz on
  mass alone; with one per cent of air the spring itself moves 0.23 to 2.19 MN/m and the frequency
  barely moves at all, 10.8 to 10.0 Hz, so a frequency is a poor statement about the load on an axis
  whose oil has gas in it. What is still absent is a load that accelerates, and air that comes out of
  solution at a different rate than it goes back in.
- **Steady state and small signal.** Force, speed and stiffness are algebraic; the damping ratio is a
  linearisation about one opening and one pressure, not a simulation.

## Layout

```
hydrolab/cylinder.py   the closed forms: force, speed, stiffness, valve, damping, hose
bench.py               every table in this file, and the page
tests/test_hydrolab.py the checks, no pytest needed
docs/index.html        the page bench.py writes
```

## Licence

MIT, see [LICENSE](LICENSE).
