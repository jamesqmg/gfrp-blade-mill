# Classifier ducting

Written 2026-09-15, SPRINT-PLAN B5. Script: `03-CALCULATIONS/scripts/classifier_duct.py`,
3 checks, exits non-zero on any failure. Every number below is printed by it.

**Who derived this.** Ilio, 2026-09-15. No groupmate return covers it.

**Why this file exists.** `chute.py` left the duct from the chute to the classifier
NOT DESIGNED, because its bore is set by a minimum transport velocity and neither
the lectures nor Khurmi give one. This is the one number in the file that needs an
outside source, and it is declared as one.

## Result

| Quantity | Value |
|---|---|
| Duct bore, both ducts | **60 mm** |
| Duct velocity | **20.48 m/s**, against 20 m/s minimum |
| Pressure drop, air friction plus solids acceleration | 2,041 Pa of the fan's 3,000 Pa allowance |

## 1. The transport velocity, HSE HSG258 Table 12

*Declared outside the course material.* HSE HSG258, third edition 2017, Table 12,
*Recommended minimum duct velocities*, transcribed in full:

| Type of contaminant | Indicative duct velocity, m/s |
|---|---:|
| Gases and non-condensing vapours | 5 |
| Condensing vapours, fume and smoke | 10 |
| Low or medium density, low moisture content dusts (plastic dust, sawdust), fine dusts and mists | 15 |
| **Process dust (cement dust, brick dust, wood shavings, grinding dust)** | **around 20** |
| Large particles, aggregating and damp dusts (metal turnings, moist cement dust, compost) | around 25 |

Milled GFRP from a hammer mill is grinding dust. The 15 m/s plastic dust row is
not taken, because the stream carries fibre bundles up to the 8 mm screen
aperture, not fines alone.

## 2. Bore

The air is the classifier's own, 0.0579 m³/s (`flat-belt.md` equation C.8). All
of it enters with the feed through the pickup duct and leaves with the fines
through the duct to the fan, so both ducts carry the same flow.

$$D_{max} = \sqrt{\frac{4Q}{\pi v_{min}}} = \sqrt{\frac{4 (0.0579)}{\pi (20)}} = 60.7 \text{ mm} \ \Rightarrow \ D = 60 \text{ mm}$$

$$v = \frac{Q}{A} = \frac{0.0579}{\tfrac{\pi}{4}(0.060)^2} = 20.48 \text{ m/s} \geq 20 \qquad \text{PASS}$$

**The concept classifier carried 150 mm ducts.** At the same flow that is
3.3 m/s, a sixth of the HSG258 minimum, and the feed would settle in the duct.

## 3. Pressure drop

*Declared:* air at 1.2 kg/m³ and 1.8 × 10⁻⁵ Pa·s (as `flat-belt.md`), galvanised
roughness 0.15 mm, the Swamee-Jain friction factor, fitting loss coefficients,
and route lengths of 4.0 m and 2.5 m as bounds on the concept routing.

$$Re = \frac{\rho v D}{\mu} = \frac{1.2 (20.48)(0.060)}{1.8\times10^{-5}} = 81{,}912, \qquad f = 0.0269$$

$$\Delta p_{acc} = \frac{\dot m_s v}{A} = \frac{0.0556 (20.48)}{0.002827} = 402 \text{ Pa} \qquad \text{(momentum, accelerating the feed from rest)}$$

| Duct | $L$, m | $\Sigma K$ | $\Delta p = (fL/D + \Sigma K)\,\rho v^2/2$ |
|---|---:|---:|---:|
| Pickup, chute to classifier | 4.0 | 1.7 | 879 Pa |
| Fines, classifier to fan | 2.5 | 1.9 | 760 Pa |
| Solids acceleration | | | 402 Pa |
| Solids wall friction, 6.5 m (section 4) | | | 48 Pa |
| Solids lift, 2.0 m declared rise (section 4) | | | 38 Pa |
| **Total** | | | **2,126 Pa** |

$$2126 < 3000 \text{ Pa} \qquad \text{PASS}$$

The remaining 874 Pa is for the classifier body and the collector after the fan.

## 4. Solids friction and lift, added 2026-09-16 (OPEN-QUESTIONS 70)

*Declared outside the course material.* Yang (1978) horizontal solid friction
factor, as given by Gomes, Mesquita, Mesquita and Silva, COBEM 2009, equation (7),
with the particle-wall friction force per unit volume of their equation (11). Both
equations were read off the rendered page of the paper, not a search summary:

$$f_s = 0.02925\,\frac{1-\varepsilon}{\varepsilon^3}\left[\frac{(1-\varepsilon)\,v_g}{\sqrt{gD}}\right]^{-1.15}, \qquad F_p = \frac{f_s\,\rho_s\,(1-\varepsilon)\,v_s^2}{2D}$$

Two inputs are not known and are swept rather than guessed: the solids velocity,
0.5 to 1.0 of the air velocity, and the particle density, resin 1,200 to E-glass
2,550 kg/m³. The worst corner (2,550 kg/m³, solids at air speed, solids volume
fraction 3.76 × 10⁻⁴, $f_s$ = 0.0022) gives 48 Pa over 6.5 m of duct. Lifting the
solids through a declared 2.0 m total rise at the slowest solids velocity adds
38 Pa. **The correlation was fitted to granular particles, not fibre bundles**, so
this is an order-of-magnitude closure: solids friction is under 5 percent of the
duct loss, and a figure ten times larger would still fit the allowance.

## What this publishes

`02-SPEC/params.json` block `classifier`, revision 44: `duct_bore_mm`,
`duct_velocity_m_s`, `duct_pressure_drop_Pa`.
