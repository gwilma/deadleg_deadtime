# Water hammer in hot and cold water pipes

This note explains when a closing valve sends a damaging pressure pulse through a building's pipes, what the guidance says, and how this project's screening model decides whether a device is needed. It is dated 24 December 2026. The equations are derived in `docs/physics/water_hammer_physics.pdf`.

**This is a screening tool, not a design guarantee.** Section 9 says when to ask for a full surge analysis.

How each source was read matters, so each is marked:

- **[read]**: read directly in December 2026.
- **[extract]**: seen only in a search-engine extract, December 2026.
- **[earlier]**: checked online in October 2026, when the first version of this model was written.
- **[not read]**: a standard or book cited from general knowledge. Check the text before quoting it.

## 1. The short answer

- In copper, stopping 1 m/s at once raises the pressure by about 13 bar. In PE-X the figure is about 3 bar hot and 5 bar cold.
- German practice allows a rise of 2 bar. Copper with a fast solenoid valve exceeds that at almost any useful flow.
- Shortening or narrowing a dead leg pulls in two directions. A shorter run gives a shorter pulse. A narrower pipe raises the velocity, and the surge rises with it.
- Solenoid valves are the usual reason to fit an arrester. For taps, a slower fitting or a lower velocity usually does the job.

## 2. The physics

All formulas use SI units: metres, seconds, kilograms, pascals. 1 bar is 100,000 Pa.

**Sudden stop.** Joukowsky's relation gives the pressure rise when the flow stops at once:

    Δp = ρ a Δv

ρ is the water density (kg/m³), a the speed of the pressure wave (m/s) and Δv the velocity stopped (m/s). (Joukowsky 1898, translated 1904 [not read].)

**Wave speed.** The pipe wall stretches as the pulse passes, which slows the wave below the speed of sound in water. Korteweg's formula, in the thick-wall form of Wylie and Streeter (1993) [not read]:

    a = √(K/ρ) / √(1 + ψ K D / (E e))

K is the bulk modulus of water, D the bore, e the wall thickness and E the wall's elastic modulus. ψ is close to 1 and depends on how the pipe is held; the model assumes it is fixed along its length.

**Worked by hand: 15 × 0.7 mm copper, 20 °C, 1 m/s, 6 m.**

| Step | Working | Result |
|---|---|---|
| Speed of sound in water | from tables | 1482 m/s |
| K = ρ c² | 998.2 × 1482.3² | 2.193 GPa |
| D/e | 13.6 / 0.7 | 19.43 |
| ψ | 2(0.7/13.6)(1.34) + 13.6(1 − 0.34²)/14.3 | 0.979 |
| ψ K D / (E e) | 0.979 × 2.193 × 19.43 / 116.6 | 0.358 |
| a | 1482 / √1.358 | 1272 m/s |
| Δp | 998.2 × 1272 × 1.0 | 12.7 bar |
| Pipe period 2L/a | 12 / 1272 | 9.4 ms |

**Temperature.** Two effects compete. Water at 50 to 70 °C is slightly stiffer than cold water, so the wave speed in copper rises by about 5% from 10 to 60 °C. Plastic softens, so its wave speed falls by about a third over the same range. Cold water is therefore the worse case in plastic pipe, and hot water slightly the worse case in copper.

**Entrained gas.** A small amount of free gas makes the water much more compressible:

    1/(ρ a²) = 1/(ρ a₀²) + g/p

g is the gas fraction by volume at line pressure and p the absolute pressure. (Homogeneous mixture, isothermal; Wylie and Streeter [not read].) At 3 bar gauge and 20 °C:

| Free gas | 15 mm copper, m/s | 16 mm PE-X, m/s |
|---|---|---|
| none | 1272 | 487 |
| 0.01% | 1074 | 473 |
| 0.1% | 567 | 386 |
| 1% | 198 | 185 |

The model assumes no gas, which gives the highest surge. A single trapped pocket behaves differently. It can act as a spring and make the peak worse, so gas is never a protection to count on.

## 3. Pipe materials

Wave speeds are from the model. The last column is the rise for each 1 m/s stopped at once.

| Pipe | Modulus at 10 / 60 °C, GPa | Wave speed at 10 / 60 °C, m/s | Rise per 1 m/s, bar |
|---|---|---|---|
| Copper 15 × 0.7 | 117 / 116 | 1250 / 1316 | 12.5 / 12.9 |
| Copper 22 × 0.9 | 117 / 116 | 1228 / 1291 | 12.3 / 12.7 |
| Stainless steel 15 × 0.6 | 195 / 192 | 1298 / 1371 | 13.0 / 13.5 |
| CPVC 16 × 1.5 | 3.7 / 2.7 | 578 / 509 | 5.8 / 5.0 |
| Multilayer 16 × 2.0 (0.2 mm aluminium, assumed) | 8.8 / 7.5 | 887 / 869 | 8.9 / 8.5 |
| PE-X 16 × 2.2 | 2.0 / 0.73 | 521 / 332 | 5.2 / 3.3 |
| Polybutylene 15 × 1.9 | 1.5 / 0.55 | 443 / 279 | 4.4 / 2.7 |

Where the moduli come from:

- **Copper, 117 GPa** is the standard value [extract]. The model's wave speed is within 3% of two laboratory rigs: 1319 m/s (Bergant and Simpson; 22 mm bore, 1.6 mm wall) [extract], and 1298 m/s (Adamkowski and Lewandowski 2006; 16 mm bore, 1 mm wall) [read, as reported by Duan and others].
- **Stainless steel, 195 GPa** is the usual textbook value [not read].
- **CPVC**: makers publish 2.98 GPa at 20 °C and 2.14 GPa at 65 °C [extract]. The model adds about a fifth, because a pulse loads the wall for milliseconds.
- **PE-X** is fitted to surge tests, not taken from a data sheet. This is the most important choice in the table, explained below.
- **Polybutylene and PE-RT** (the plastic in multilayer pipe) have no surge measurements that this search found. They are scaled from PE-X by the ratio of published flexural moduli: 450, 550 to 650 and 600 MPa for PB-1, PE-RT and PE-X (Polybutene Piping Systems Association) [extract]. Treat them as the least certain values here.

**Sources disagree about plastic by a factor of two.** The Plastics Pipe Institute's design manual tabulates PE-X at 465 MPa at 20 °C and 136 MPa at 60 °C, from tensile tests, and works out its surges from those [read]. For half-inch pipe that gives about 250 m/s at 20 °C. Uponor gives 1,520 ft/s, or 463 m/s [extract]. The surge tests in section 4 imply 460 to 560 m/s in cold water. Polyethylene pipe tested by Covas and others gave 395 m/s and a dynamic modulus of 1.43 GPa [extract], again well above the slow-test value. The model follows the measurements, which give the higher surge.

## 4. Check against measurements

The NAHB Research Center (March 2009) stopped the flow in a 20 ft (6.1 m) run of half-inch pipe with a fast solenoid valve, at 60 psi (4.1 bar) static pressure. The report gives the peaks in its Tables 1 and 2 [read].

The table shows predicted rise divided by measured rise at each flow. Above 1, the model reads high, which is the safe side.

| Pipe | Water | 2 gpm | 2.5 | 3 | 4 | 6 | Mean |
|---|---|---|---|---|---|---|---|
| Copper | 12 °C | 1.10 | 1.04 | 1.09 | 1.17 | 1.26 | 1.13 |
| CPVC | 12 °C | 0.83 | 0.87 | 0.83 | 0.97 | 0.99 | 0.90 |
| PE-X, first make | 12 °C | 0.89 | 0.85 | 0.94 | 0.96 | 1.02 | 0.93 |
| PE-X, second make | 12 °C | 0.97 | 1.02 | 1.01 | 1.10 | 1.19 | 1.06 |
| Copper | 54 °C | 1.65 | 1.54 | 1.57 | 1.61 | 1.89 | 1.65 |
| CPVC | 54 °C | 0.85 | 0.90 | 0.91 | 0.97 | 1.08 | 0.94 |
| PE-X, first make | 54 °C | 1.01 | 1.14 | 1.13 | 1.19 | 1.25 | 1.14 |
| PE-X, second make | 54 °C | 0.91 | 0.97 | 1.15 | 1.19 | 1.26 | 1.10 |

What this does and does not show:

- **It is partly a fit.** The solenoid's closing time was chosen from the cold copper row, and the PE-X modulus from the PE-X rows. The CPVC modulus was raised with these results in view. The spread across flows is a genuine check; the averages are not.
- **The model can read low**, by up to 17% on CPVC and 15% on PE-X.
- **Hot copper measured far below theory.** Trapped gas in the test rig explains most of this, as set out below. The model keeps the higher figure.
- **The valve closed faster than its rating suggests.** The report estimates about 25 ms for its direct-acting valve, and chose it as a worst case. In the model, only about 10 ms of effective closing reproduces the copper peaks, because a valve stops most of the flow late in its travel.
- **The report has two small conflicts.** For hot water at 2.5 gpm, its Table 4 gives lower peaks than Table 2 for CPVC and the second PE-X. Table 2 is used here.

### Why hot copper fell short

The report's pressure traces are line drawings, so the curves can be recovered from the PDF to about 0.1 bar. They point to a little gas trapped in the test rig, not to any property of hot copper.

**No momentum is missing.** Stopping the water and throwing it back takes an impulse of 2ρLv, whatever the shape of the pulse. In all eight hot traces the first pulse carries 1.9 to 2.4 times ρLv. In copper it lasts 17 ms at half height, where solid water would give 9 ms. The same impulse over a longer time means a lower peak.

**The pipe rings too slowly.** Solid water in this copper pipe would ring every 18 ms. The hot trace rings every 101 ms, with sharp peaks and broad troughs, as a mass does on a gas spring.

**The same gas shows up on every pipe.** The ringing period alone gives the gas volume, at 60 psi:

| Flow | Copper | CPVC | PE-X, first make | PE-X, second make |
|---|---|---|---|---|
| 2.5 gpm | 2.9 ml | 3.5 ml | 3.3 ml | 2.8 ml |
| 6 gpm | 3.4 ml | 2.5 ml | 2.0 ml | 1.9 ml |

A similar volume on four different pipes suggests the rig. Its pressure sensor sits on an upright tee at the valve, where gas would collect.

**It explains most of the gap, but not all.** For this check the closing time at each flow came from the cold copper tests only (11 to 15 ms). The figures are predicted rise divided by measured rise in hot water:

| Hot copper | 2 gpm | 2.5 | 3 | 4 | 6 | Mean |
|---|---|---|---|---|---|---|
| No gas, 10 ms (the model) | 1.65 | 1.54 | 1.57 | 1.61 | 1.89 | 1.65 |
| No gas, closing time from the cold tests | 1.47 | 1.45 | 1.43 | 1.35 | 1.44 | 1.43 |
| The same with 3 ml of gas | 0.83 | 0.85 | 0.94 | 1.12 | 1.54 | 1.06 |

- The four lower flows come within 17%. **The highest flow is still unexplained.**
- The same gas changes the PE-X results by about 2% at most, because their pulses already last much longer. That is why only copper stood out.
- A slower valve cannot produce the slow ringing. Fine bubbles along the pipe, 2 ml in all, fit the peaks slightly better than a pocket but would ring about every 50 ms. A mixture is possible.
- These tests cannot show exactly where the gas was, or how it got there. The hot water was pumped round through an open tank, which could have carried air in.

**What it means for design.** Nothing in the model changes. Hot copper without trapped gas should give the full surge. A pocket that happened to be in a test rig cannot be relied on in a building, and at the highest flow 2 ml is predicted to make the peak worse. So these tests are not evidence that hot copper is safer.

Repeat the study with `python examples/hot_copper.py`. The fine-bubble check was a separate trial and is not in that script.

### Mixer taps

Esslingen University tested 32 single-lever basin mixers for the trade journal SBZ in 2021, on 9 m of copper with a 13 mm bore and water at about 15 °C [read]. The article gives no flow for each tap, so only a rough check is possible. Slammed shut in 20 ms from 3 bar, more than half the taps peaked above 10 bar; the model gives 10 bar at 6 l/min and 14 bar at 9 l/min. With a normal 100 ms push, most peaked between 7 and 10 bar. The model only reaches that with about 50 ms of effective closing, so that is the typical time used.

Two published calculations also agree. An online worked example for 2 inch copper gives 1190 m/s [extract]; the model is within 3%. SBZ works out 1284 m/s and 29.0 bar for 15 × 1 mm copper stopped at once from 2.26 m/s [read]; the model is within 3%.

## 5. How fast the valve closes

The pulse runs up the pipe, reflects where the pressure is steady, and returns after the **pipe period, 2L/a**. A valve that shuts within that time gives the full Joukowsky rise. A slower one gives less, because the returning low-pressure wave arrives while it is still closing. For a steady reduction in flow, Michaud's estimate is:

    Δp ≈ 2 ρ L Δv / t

This does not depend on the pipe material. Plastic's slower wave gives a lower peak but a longer period, so a given valve is more likely to count as fast.

The model uses the larger of this estimate and a simulation by the method of characteristics, with a valve whose opening shrinks steadily.

| Closing device | Used for the verdict | Typical | Basis |
|---|---|---|---|
| Solenoid valve; electronic tap | 10 ms | 120 ms | Brisk: fitted to the NAHB tests. Typical: a valve that just meets the 3 bar limit in its product standard (section 7) |
| Single-lever mixer | 20 ms | 50 ms | VDI 6006 gives 10 to 20 ms for a fast closure and 100 ms for a slow one, as quoted by SBZ [read]. Section 4 explains the 50 ms |
| Quarter-turn tap, ball valve | 50 ms | 150 ms | Estimate |
| Thermostatic mixer or shower | 100 ms | 300 ms | Estimate |
| Float-operated valve | 200 ms | 1 s | Estimate for the last part of travel. A float bouncing on ripples can repeat the pulse and is much worse |
| Screw-down tap | 500 ms | 1 s | Estimate |
| Pump stopping | at once | | Worst case; the tool always asks for a surge analysis |

These are effective times: how long the opening takes to shrink from fully open to shut at a steady rate. The full travel of a handle is longer.

The rows marked as estimates are this project's own. No measurements were found, so enter a measured time if a result is marginal.

## 6. Reflections, dead legs and what the model leaves out

**Reflection.** The length that matters runs from the valve back to the nearest point of steady pressure: a cylinder, a manifold, or a pipe of much larger bore. If in doubt, use the longer distance.

**Branches.** At a tee the pulse divides. With three equal pipes, two thirds of the rise passes into each of the other two.

**Dead ends double the rise that reaches them.** A closed end reflects a pulse with the same sign. The two thirds that enters an equal dead leg becomes four thirds at its closed end, and a small dead leg off a large main can see almost twice the rise in the main. This is why a capped branch or an idle appliance connection can knock or leak when a valve elsewhere shuts. The effect is smaller where the dead leg is so short that the pulse is still rising as it returns. The model does not include it.

**Friction and line packing.** Before the valve shuts, friction holds the pressure at the valve below the supply pressure. After it shuts, that lost pressure is recovered and the peak can creep up for one pipe period. In short building pipes this is small. In long mains it can exceed the Joukowsky rise itself. The simulation includes it with steady friction, so its later peaks fade too slowly.

**Column separation.** The rise is followed by an equal fall. If the pressure reaches the vapour pressure of water, the column parts, then slams together, and that second peak can exceed the first. At 3 bar static this becomes possible once the rise passes about 4 bar. The model warns but does not simulate it.

**Also left out:** movement of loose pipes, soft hoses, creep in plastic walls, unsteady friction, several valves closing together, and pump behaviour. A full method-of-characteristics network model is needed when any of these decides the answer.

## 7. What the surge is judged against

- **The rise.** DIN 1988-200 limits it to 2 bar, and says a fall must leave at least half the flow pressure [read, as quoted by SBZ]. The model uses the 2 bar rise. It does not apply the limit on the fall.
- **The peak.** Static pressure plus surge must stay below the pressure rating of the weakest part at the water temperature. Defaults: 10 bar for metals and multilayer pipe; for push-fit plastic, 12 bar at 20 °C, 6 bar at 65 °C and 3 bar at 82 °C (JG Speedfit) [read]; for CPVC, 27.6 bar at 23 °C and 6.9 bar at 82 °C (FlowGuard Gold) [extract]. Speedfit rates PE-X and polybutylene alike. The pipe on its own is marked for more: 12.5 bar at 20 °C and 4 bar at 82 °C. The multilayer figure was not verified.
- **The low.** The pressure must stay above the vapour pressure of water.
- **Appliances and valves.** Their limits are often lower than the pipe's. Enter the lowest rating in the system. In one Esslingen damage case a filter bowl burst [read].
- **What certified valves may do.** European product standards already cap the rise in a set test, as quoted by SBZ [read]. Electric water valves (IEC 60730-2-8) must not pass 9 bar from 6 bar static, at up to 2 m/s. Electronic taps (EN 15091) may add 3 bar to 5 bar static. Flush valves (EN 12541) and cistern fill valves (EN 14124) may add 2 bar. There is no such standard for lever mixers.
- **Noise and fatigue.** A pulse well inside the rating can still knock loose pipes and, repeated many times a day, wear joints and valve seats. The 2 bar limit is the nearest thing to a check on this. No fatigue data were found for the fittings used here.

## 8. The guidance

**United Kingdom**

- **Water Supply (Water Fittings) Regulations 1999, Schedule 2** [read]. Paragraph 3 says every fitting must be strong enough to resist damage from pressure surges it is likely to meet, among other loads. Paragraphs 5 and 12 require fittings and the whole system to withstand 1½ times the highest pressure they are designed for. No surge figure is given.
- **Water Regs UK** (formerly WRAS) says, in its advice on tank inlet valves, that rapid valve closure causes surges, and that accumulators, surge arresters or a pressure reducing valve can keep them within reasonable limits. Elsewhere it says to clip pipes to avoid water hammer, and warns that a pressure gauge reading will not show surges [read]. It gives no figures.
- **BS EN 806-2:2005** asks only that operating pressure plus surge stay within the test pressure, unless national rules differ [read, as quoted by SBZ, whose test leader calls it rather unspecific]. **It is not the source of the 2 bar limit**, which an earlier version of this project said it was. A draft revision from October 2024 is mentioned by Geberit [extract].
- **BS EN 806-3:2006** bases its simple pipe sizing on at most 2.0 m/s in headers, risers and floor pipes [extract].
- **BS 8558:2015** complements BS EN 806 and replaced BS 6700 [extract]. Its surge and velocity advice could not be read.
- **CIBSE Guide G, and the plumbing design guide of the Institute of Plumbing (now CIPHE).** Neither could be read. Websites credit Guide G with velocities from 1.0 to 2.0 m/s without quoting it, so no figure is repeated as fact here.
- **Makers.** JG Speedfit says its pipe absorbs the waves from water hammer and float valve oscillation, but gives no figure [read].

No UK document found gives a surge limit or an arrester sizing rule. The tool therefore borrows the German limit and the American sizing classes.

**United States**

- **International Plumbing Code 604.9 (2021)** requires an arrester wherever quick-closing valves are used, to ASSE 1010, and asks for velocity to be controlled [extract].
- **Uniform Plumbing Code 609.10** requires a device near quick-acting valves. Extracts disagree on whether air chambers still count [extract]. Indiana's version of the International Plumbing Code says an air chamber is not an arrester [extract].
- **PDI-WH 201 (2017)** grades arresters A to F by the fixture units on a branch, with a separate method for long runs [extract]. ASSE 1010 is the matching product test [not read].
- **ASPE** guidance was not found.

**Germany and Europe**

- **DIN 1988-200** has the 2 bar limit above.
- **VDI 6006:2017** covers causes, noise and prevention, and quotes the same limit [earlier]. A publisher's listing now shows an edition as withdrawn [extract]; check its status.
- **The Esslingen mixer tests (2021)** found that no mixer kept its surge below 2 bar, even at 3 bar flow pressure and 100 ms. At 5 bar, slammed in 20 ms, all 32 passed 10 bar, and the highest peaks passed 24 bar [read]. SBZ also published replies from people who saw no real danger [extract].
- **Dutch guidance** suggests 2.0 m/s cold, 1.5 m/s hot and 1.0 m/s where quiet matters [extract].

**Where they disagree.** American codes require a device by type of valve, with no calculation. German practice sets a performance limit. British rules ask for strength and leave the method open. Applied strictly, the 2 bar limit fails every lever tap Esslingen tested. SBZ says closing one gently is harmless. That is why the tool suggests a slower fitting for taps and keeps arresters for valves that close themselves.

## 9. The model's three answers

The calculation is in `waterhammer/screening.py`. It takes the pipe, length, velocity, static pressure, temperature and closing device, and returns one of three answers.

| Answer | When |
|---|---|
| **No device needed** | The rise is within 2 bar, the peak is within the rating, and the low stays above vapour pressure |
| **Reduce the velocity or use a slower-closing fitting** | One of those fails, but either a cut of up to half the velocity fixes it, or the device can be swapped for one closing in up to 1 s and the peak stays within the rating |
| **Fit an arrester** | Neither of those works |

The half-velocity and 1 s thresholds are this project's judgement, not published rules. A slower fitting is not accepted where a brisk closure would exceed the rating, since that would rely on everyone being gentle.

**Get a full surge analysis** for long mains (the tool flags runs over 50 m), pumped or boosted systems, tall buildings (flagged above 6 bar static), and anything safety-critical, such as fire mains, healthcare or process water. The flags are also judgement.

## 10. Devices

**Arresters** hold a gas cushion behind a piston, bellows or diaphragm.

- *Piston* types are compact and common on single appliances. The seal can wear or stick.
- *Bellows* types have no sliding seal and suit larger or commercial systems.
- *Diaphragm* types are like small expansion vessels. The membrane ages, and the gas charge needs checking.

**Size.** The tool gives two figures. The first is the PDI class: A covers up to 11 fixture units, so a single appliance is class A. It goes up one class above 65 psi (4.5 bar), as makers advise [extract], and one class for runs over 20 ft (6 m). That second step is a simplification: published copies of PDI's long-run table differ, so check the current edition.

The second is the gas volume needed to stop the moving water within the allowed rise:

    ½ ρ A L v² = p₀ V₀ { [r^((n−1)/n) − 1]/(n − 1) − [1 − r^(−1/n)] }

A is the bore area, p₀ the absolute static pressure, V₀ the gas volume at that pressure, r the ratio of highest to static absolute pressure, and n is 1.4. The last term is the work done by the supply, which keeps pushing while the gas is squeezed. A step-by-step integration in the tests confirms the formula.

**Position.** At the closing valve, as close as possible, on the run it protects, where it can be reached and replaced. PDI's advice for a branch up to 20 ft is one arrester near the end, between the last two fixtures; for longer branches, a second near the middle [extract].

**Air chambers** are capped vertical stubs of pipe. They work only while they hold their first charge of air [extract]. The water absorbs that air over time and nothing replaces it, so the chamber fills and becomes a small dead leg. That also makes it a hygiene risk. Do not use one in place of an arrester.

**Other measures**

- *Lower velocity* is the most dependable cure, because the rise falls in proportion. It costs a larger pipe, and so more water in the dead leg.
- *Slower valves*: soft-closing cartridges, slow-closing solenoids and delayed-action float valves. Ask for proof of testing to the standards in section 7.
- *Pressure reducing valves* lower the static pressure, so they help the peak and reduce flow. They barely change the rise at a given velocity. A lower static pressure also makes column separation easier.
- *Pipe supports* stop the knocking and protect joints. They do not reduce the pressure.

**The trade-off with dead legs.** Cutting the bore from 15 mm to 10 mm copper at the same flow holds less than half the water, so the hot water arrives sooner. It also raises the velocity, and the surge, about 2.4 times. The web page shows both effects for the same pipe.

## 11. How long a run can be

Longest run in metres, from the lengths 1, 2, 3, 5, 8, 10, 15, 20, 25 and 30 m, that passes every check at 3 bar and 55 °C. A zero means even 1 m fails. It uses typical closing times for taps (50 ms for a lever mixer) and the brisk one for solenoids, so it is less strict than the web page for taps.

| pipe | valve | 1 l/min | 2 l/min | 3 l/min | 4 l/min | 5 l/min | 6 l/min |
|---|---|---|---|---|---|---|---|
| copper_10x0.6 | solenoid | 3 | 1 | 1 | 0 | 0 | 0 |
| copper_10x0.6 | single_lever_mixer | 15 | 8 | 5 | 3 | 3 | 3 |
| copper_10x0.6 | quarter_turn | >=30 | 25 | 15 | 10 | 10 | 8 |
| copper_10x0.6 | screw_down | >=30 | >=30 | >=30 | >=30 | >=30 | >=30 |
| copper_12x0.6 | solenoid | 5 | 2 | 1 | 1 | 1 | 0 |
| copper_12x0.6 | single_lever_mixer | 25 | 10 | 8 | 5 | 5 | 3 |
| copper_12x0.6 | quarter_turn | >=30 | >=30 | 25 | 20 | 15 | 10 |
| copper_12x0.6 | screw_down | >=30 | >=30 | >=30 | >=30 | >=30 | >=30 |
| copper_15x0.7 | solenoid | >=30 | 3 | 2 | 2 | 1 | 1 |
| copper_15x0.7 | single_lever_mixer | >=30 | 20 | 10 | 10 | 8 | 5 |
| copper_15x0.7 | quarter_turn | >=30 | >=30 | >=30 | >=30 | 25 | 20 |
| copper_15x0.7 | screw_down | >=30 | >=30 | >=30 | >=30 | >=30 | >=30 |
| pex_10x1.5 | solenoid | >=30 | 1 | 0 | 0 | 0 | 0 |
| pex_10x1.5 | single_lever_mixer | >=30 | 5 | 3 | 2 | 2 | 1 |
| pex_10x1.5 | quarter_turn | >=30 | 15 | 10 | 8 | 5 | 5 |
| pex_10x1.5 | screw_down | >=30 | >=30 | >=30 | >=30 | 25 | 20 |
| pex_12x2.0 | solenoid | >=30 | 1 | 1 | 0 | 0 | 0 |
| pex_12x2.0 | single_lever_mixer | >=30 | 5 | 5 | 3 | 3 | 2 |
| pex_12x2.0 | quarter_turn | >=30 | 20 | 15 | 10 | 8 | 5 |
| pex_12x2.0 | screw_down | >=30 | >=30 | >=30 | >=30 | >=30 | >=30 |
| mlcp_12x1.6 | solenoid | 3 | 1 | 1 | 0 | 0 | 0 |
| mlcp_12x1.6 | single_lever_mixer | 15 | 8 | 5 | 3 | 3 | 3 |
| mlcp_12x1.6 | quarter_turn | >=30 | 25 | 15 | 10 | 10 | 8 |
| mlcp_12x1.6 | screw_down | >=30 | >=30 | >=30 | >=30 | >=30 | >=30 |

Regenerate it with `python examples/waterhammer_sweep.py`.

## 12. Changes from the first version of this model

The first version (pull request 2, October 2026) was checked only against its own formulas. Comparing it with measurements and an independent integration found five faults. All are corrected in the Python, the web pages and the workbook.

| Fault | Effect | Now |
|---|---|---|
| Solenoid valves closed in 20 ms | Predicted 5.1 bar in cold copper where 12.3 bar was measured | 10 ms |
| PE-X used a slow-test modulus, 0.70 GPa at 20 °C | Predicted 3.9 bar where 7.4 bar was measured | 1.7 GPa |
| Arrester volume left out the supply's work | A vessel sized for a 2 bar rise would allow 6.7 bar | About 5.5 times larger |
| Lever mixers closed in 100 ms | Read well below the Esslingen tests | 50 ms effective |
| The 2 bar limit was credited to EN 806-2 | Wrong source | DIN 1988-200 |

The physics note, `docs/physics/water_hammer_physics.pdf`, was corrected and rebuilt on 24 December 2026.

## 13. Sources

Read directly, December 2026:

- NAHB Research Center (2009), *Surge Pressure in Plumbing Pipe Materials*, for the Plastics Pipe Institute: <https://plasticpipe.org/common/Uploaded%20files/1-PPI/Divisions/Building%20and%20Construction/Division%20Publications/BCD%20Technical%20Literature/Jana/NAHB-RC%20Surge%20Pressure%20in%20Plumbing%20Pipe%20Materials.pdf>
- Adamkowski and Lewandowski (2006), *J. Fluids Engineering* 128(6), 1351–1363, as reported by Duan and others: <https://ira.lib.polyu.edu.hk/bitstream/10397/6599/1/JHE1_2014_HFDUAN.pdf>
- SBZ (2021), mixer tap surge tests: <https://www.sbz-online.de/top-thema/sbz-praxistest-druckstossverhalten-von-einhebelmischern-nicht-zuschlagen>
- JG Speedfit technical guide: <https://www.johnguest.com/sites/jg/files/2022-01/RWC11339_JG-Speedfit-Technical-Specs-Guide_v11.pdf>
- haustec.de, interview with the Esslingen test leader: <https://www.haustec.de/sanitaer/installationstechnik/trinkwasserinstallation-druckstoesse-durch-einhebelmischer>
- PPI, *PEX Pipe Design Manual*, sections 6.2.3 and 7.3: <https://conduitcalc.plasticpipe.org/pdf/pex-design-manual.pdf>
- Water Supply (Water Fittings) Regulations 1999, Schedule 2: <https://www.legislation.gov.uk/uksi/1999/1148/schedule/2>
- Water Regs UK, common questions: <https://www.waterregsuk.co.uk/topics/all-faqs/>

Seen only as search extracts, December 2026. The PDI site has a faulty security certificate and the Adelaide library's server did not answer:

- Uponor, *PEX Piping Systems Design and Installation Manual*: <https://www.uponor.com/getmedia/651addbe-6d75-4985-a07e-6c0e2229290f/pdam.pdf?sitename=USA>
- Bergant and others (2008), water hammer case studies: <https://web4.library.adelaide.edu.au/dspace/bitstream/2440/46910/2/hdl_46910.pdf>
- Covas and others' polyethylene tests, as quoted in <https://arxiv.org/pdf/1912.03121>
- Polybutene Piping Systems Association, pipe comparisons: <https://www.pbpsa.com/polybutene-piping/pipe-comparisons>
- PDI-WH 201 (2017): <http://www.pdionline.org/storage/publications/Standard_PDI-WH_201_revised_2017.pdf>
- Watts Series 15 sizing sheet: <https://www.watts.com/dfsmedia/0533dbba17714b1ab581ab07a4cbb521/20202-source/es-15-pdf>
- *PM* magazine, arrester sizing and placement: <https://www.pmmag.com/articles/105789-water-hammer-arresters-sizing-and-placement>
- International Plumbing Code 2021, 604.9: <https://codes.iccsafe.org/s/IPC2021P1/chapter-6-water-supply-and-distribution/IPC2021P1-Ch06-Sec604.9>
- FlowGuard Gold CPVC guide: <https://sunbeltmarketing.com/assets/documents/specification_sheets/WA_FlowGuard_Gold-Installation-Guide.pdf>
- CIB paper on plumbing noise, with the Dutch velocities: <https://www.irbnet.de/daten/iconda/CIB_DC24000.pdf>
- Worked wave speed example for 2 inch copper: from a search extract that listed <https://www.h2xengineering.com/blogs/water-hammer/> and <https://pipeflowlab.com/guides/water-hammer>. The extract did not say which page held it.

Checked online in October 2026:

- VDI 6006:2017 contents page: <https://m.vdi.de/fileadmin/pages/vdi_de/redakteure/richtlinien/inhaltsverzeichnisse/2681896.pdf>

Cited but not read:

- Joukowsky (1904 translation), *Proc. AWWA* 24, 341–424
- Wylie and Streeter (1993), *Fluid Transients in Systems*
- Thorley (2004), *Fluid Transients in Pipeline Systems*
- BS EN 806-2, BS 8558, DIN 1988-200, CIBSE Guide G, the CIPHE design guide, ASSE 1010, ASPE handbooks
