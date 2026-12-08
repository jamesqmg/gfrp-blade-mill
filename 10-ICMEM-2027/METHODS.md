# Method notes the paper points to

## Literature search (Introduction)

Scopus, 1 December 2026, title, abstract and keywords:

```
TITLE-ABS-KEY("wind blade*" OR "wind turbine blade*")
  AND TITLE-ABS-KEY(recycl* OR waste OR "end-of-life" OR "end of life")
```

967 records. The same query with `AND TITLE-ABS-KEY(philippin*)` added returned none.

## Hammer drag in the chamber air (Power and Drive)

Each hammer drags its leading edge, of thickness t, through the air from the disc rim
r_d to the tip r_t. If the air turns at s times rotor speed, the relative speed at radius
r is (1 - s) omega r, and a strip dr carries a drag force

    dF = 1/2 rho C_D t ((1 - s) omega r)^2 dr

which absorbs power dP = dF omega r. Over n hammers,

    P_h = 1/2 n rho C_D t (1 - s)^2 omega^3 integral_{r_d}^{r_t} r^3 dr
        = 1/8 n rho C_D t omega^3 (r_t^4 - r_d^4) (1 - s)^2.

With n = 18, t = 6 mm, rho = 1.2 kg/m3, C_D = 1.0 (a rectangular-cylinder value, 0.94 to
1.05 measured by Bruno, Salvetti and Ricciardelli 2014 for a 5:1 section; the hammer is
8.3:1), omega = 2 pi 3,520/60 rad/s, r_d = 160 mm and r_t = 250 mm:

    P_h = 2.64 (1 - s)^2 kW.

Code: `03-CALCULATIONS/scripts/power_envelope.py`. s is unmeasured; still air (s = 0)
sizes the motor.
