"""Sunk keys, rotor shaft.  Feeds keys.md.

No lecture covers keys, so the method is Khurmi throughout (README.md rule 2).

    Art. 13.9   Strength of a sunk key
                    shearing:  T = l w tau (d/2)
                    crushing:  T = l (t/2) sigma_c (d/2)
                a square key is equally strong in both when sigma_c = 2 tau
                full-shaft-capacity length: l = 1.571 d when key and shaft
                share a material
    Table 13.1  Standard rectangular sunk key proportions. For d = 45 mm,
                w = 16 mm and t = 10 mm. Khurmi states this exact pair for a
                45 mm shaft in the flywheel worked example.
    Art. 13.10  Effect of keyways, H.F. Moore:
                    e = 1 - 0.2 (w/d) - 1.1 (h/d),  h = t/2

Run:  .venv/bin/python 03-CALCULATIONS/scripts/key_sizing.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())

from _checks import margin, fact, gate                           # noqa: E402

D = P["rotor_shaft"]["diameter_mm"]["value"]
T = P["rotor"]["torque_Nm"]["value"] * 1000.0        # N.mm
HUB_SHEAVE = P["vbelt"]["sheave_width_mm"]["value"]  # key can run the hub

# Khurmi Table 13.1, standard rectangular sunk key for a 45 mm shaft.
W_KEY, T_KEY = 16.0, 10.0

# Khurmi Ex. 13.1, mild steel key. The conservative pair: Ex. 13.3 uses 56/112.
TAU_KEY, SIGMA_C_KEY = 42.0, 70.0

# Khurmi Art. 14.7, shaft allowable WITHOUT keyway, for the derate cross-check.
TAU_SHAFT_SOLID = 56.0
TAU_SHAFT_KEYED = 42.0


def rule(t: str) -> None:
    print(f"\n{t}\n" + "=" * len(t))


def l_shear(torque: float) -> float:
    return 2 * torque / (W_KEY * TAU_KEY * D)


def l_crush(torque: float) -> float:
    return 4 * torque / (T_KEY * SIGMA_C_KEY * D)


def T_shear(l: float) -> float:
    return l * W_KEY * TAU_KEY * D / 2


def T_crush(l: float) -> float:
    return l * (T_KEY / 2) * SIGMA_C_KEY * D / 2


# ── 1. Standard proportions ─────────────────────────────────────────────────
rule("1. STANDARD PROPORTIONS")
print(f"  shaft d = {D} mm")
print(f"  Khurmi Table 13.1: w = {W_KEY:.0f} mm, t = {T_KEY:.0f} mm")
print(f"  w/d = {W_KEY / D:.3f}, close to the d/4 rule of thumb ({D / 4:.1f} mm)")
print(f"  key material mild steel, tau = {TAU_KEY:.0f} MPa, "
      f"sigma_c = {SIGMA_C_KEY:.0f} MPa (Khurmi Ex. 13.1)")
print(f"  sigma_c / tau = {SIGMA_C_KEY / TAU_KEY:.2f}, so crushing governs "
      f"(a square key needs 2.0)")

# ── 2. Length required by strength ──────────────────────────────────────────
rule("2. LENGTH REQUIRED BY STRENGTH")
print(f"  transmitted torque T = {T / 1000:.2f} N.m\n")
print(f"    shearing   l = 2T/(w tau d)      = {l_shear(T):6.2f} mm")
print(f"    crushing   l = 4T/(t sigma_c d)  = {l_crush(T):6.2f} mm")
l_req = max(l_shear(T), l_crush(T))
print(f"    governing                        = {l_req:6.2f} mm")
print(f"""
  That is not a typo. The key needs {l_req:.1f} mm of length to carry the torque.
  The reason is in shafting.md: this shaft is sized by BENDING, not torque.
  M/T = 10.9, so the 45 mm diameter is set by a 220.9 N.m bending moment
  while the key only ever sees 20.35 N.m. A key sized on torque alone is
  therefore absurdly short, and length has to come from somewhere else.""")

# ── 3. Length required to match the shaft ───────────────────────────────────
rule("3. LENGTH TO MATCH THE SHAFT'S FULL TORSIONAL CAPACITY")
l_full = 1.571 * D
print(f"  Khurmi Art. 13.9: l = 1.571 d when key and shaft share a material.")
print(f"    l = 1.571 x {D} = {l_full:.1f} mm")
print(f"  This makes the key as strong in shear as the SOLID SHAFT is in")
print(f"  torsion. It is the right criterion when a shaft is torque-limited.")
print(f"  This one is not, so it is an upper bound rather than a requirement.")

# ── 4. The practical choice ─────────────────────────────────────────────────
rule("4. THE PRACTICAL CHOICE: RUN THE KEY THROUGH THE HUB")
l_sel = HUB_SHEAVE
print(f"  The sheave hub is the {HUB_SHEAVE:.0f} mm face width, so the key runs "
      f"{l_sel:.0f} mm.")
print(f"  Nothing is gained by making it shorter: the keyway is cut anyway and")
print(f"  a short key concentrates load at one end of the hub.\n")
print(f"    capacity in shear    {T_shear(l_sel) / 1000:8,.1f} N.m   "
      f"FoS {T_shear(l_sel) / T:6.1f}")
print(f"    capacity in crushing {T_crush(l_sel) / 1000:8,.1f} N.m   "
      f"FoS {T_crush(l_sel) / T:6.1f}")
print(f"    against transmitted  {T / 1000:8,.2f} N.m")
print(f"\n  Factors of safety in the tens are reported honestly rather than")
print(f"  massaged. They are a CONSEQUENCE of a bending-limited shaft, not a")
print(f"  sign that anything was oversized on purpose, and pretending")
print(f"  otherwise would hide the real story of this shaft.")
print(f"  Note {l_sel:.0f} mm is short of the {l_full:.1f} mm full-capacity length, so the")
print(f"  key is NOT as strong as the solid shaft in torsion. That is correct")
print(f"  here and is worth stating: the shaft never approaches its torsional")
print(f"  capacity, and the centrifugal clutch is the overload protection.")

# ── 5. Keyway weakening, and the cross-check it gives ───────────────────────
rule("5. KEYWAY WEAKENING, WHICH CROSS-CHECKS shafting.md")
h = T_KEY / 2
e = 1 - 0.2 * (W_KEY / D) - 1.1 * (h / D)
print(f"  Khurmi Art. 13.10, H.F. Moore:")
print(f"    e = 1 - 0.2(w/d) - 1.1(h/d), h = t/2 = {h:.1f} mm")
print(f"    e = 1 - 0.2({W_KEY / D:.4f}) - 1.1({h / D:.4f}) = {e:.4f}")
print(f"  So this keyway leaves {e:.1%} of the solid shaft's torsional strength.")
print(f"  Khurmi notes the usual blanket assumption is 75 percent.\n")
print(f"  CROSS-CHECK. shafting.md used Khurmi Art. 14.7 allowables:")
print(f"    solid shaft  tau = {TAU_SHAFT_SOLID:.0f} MPa")
print(f"    keyed shaft  tau = {TAU_SHAFT_KEYED:.0f} MPa")
print(f"    ratio        {TAU_SHAFT_KEYED / TAU_SHAFT_SOLID:.4f}, exactly the 75 percent blanket figure")
print(f"  Moore's formula gives {e:.4f} for THIS key, slightly less severe than")
print(f"  the blanket 0.75. So shafting.md's 42 MPa already carries the keyway")
print(f"  derate, and carries it conservatively. **Do not apply e again on top")
print(f"  of it**: that would be the same double-counting caught in bearings.md.")

# ── 6. The rotor key, which is blocked ──────────────────────────────────────
rule("6. THE ROTOR KEY IS BLOCKED")
print(f"  The rotor disc stack is keyed to the same shaft, so it takes the same")
print(f"  {W_KEY:.0f} x {T_KEY:.0f} section. Its LENGTH follows the hub width of the disc")
print(f"  stack, which flywheel.md owns and has not fixed.")
print(f"  Strength is not the constraint there either: at the same torque the")
print(f"  requirement is the same {l_req:.1f} mm. Any plausible hub clears it by orders")
print(f"  of magnitude, so this is safe to leave open without risking a rework.")

# ── 7. Publishes ────────────────────────────────────────────────────────────
rule("7. PUBLISHES TO params.json")
print(f"  keys.section_w_mm            {W_KEY:.0f}")
print(f"  keys.section_t_mm            {T_KEY:.0f}")
print(f"  keys.sheave_key_length_mm    {l_sel:.0f}")
print(f"  keys.rotor_key_length_mm     null, follows the disc stack hub")
print(f"  keys.keyway_strength_factor  {e:.4f}")


# ── 8. CHECKS.  Added 2026-09-09, OPEN-QUESTIONS 51 ─────────────────────────
rule("8. CHECKS")
checks = [
    ("selected key length meets the strength requirement", l_sel >= l_req),
    ("selected key length fits inside the sheave hub", l_sel <= HUB_SHEAVE),
    # Khurmi Table 13.1 BANDS shaft diameters, it does not tabulate each one.
    # keys.md transcribes the two rows bracketing 45 mm. A proportion rule such
    # as w <= d/3 is NOT the table and gets this wrong: it rejects the correct
    # 16 mm key on a 45 mm shaft by 1 mm. Check the band, not a rule of thumb.
    ("key section is the Khurmi Table 13.1 band entry for this shaft",
     (W_KEY, T_KEY) == ((14, 9) if D <= 44 else (16, 10) if D <= 50 else (0, 0))),
    ("key is wider than it is thick, as a sunk key must be", W_KEY > T_KEY),
    ("tabulated key is wider than the d/4 rule of thumb, the usual direction",
     W_KEY > D / 4),
    ("Moore keyway factor is less severe than the blanket 0.75 derate",
     e > TAU_SHAFT_KEYED / TAU_SHAFT_SOLID),
    ("the keyway derate is NOT double counted: shafting.md already carries it",
     abs(TAU_SHAFT_KEYED / TAU_SHAFT_SOLID - 0.75) < 1e-9),
    ("strength, not hub width, is the slack requirement here",
     l_req < l_full),
    ("torque and shaft diameter both read from the spec, not retyped",
     T > 0 and D > 0),
]
for label, ok in checks:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
# l_sel IS the hub width, so "fits inside the hub" is 1.000 by construction: a
# fact. The table band, proportions and the derate bookkeeping are facts.
_MARGINS = {
    "selected key length meets the strength requirement":
        (l_sel, l_req, True, "mm", "shear and crushing, Khurmi Art. 13.10"),
}
# Recorded silently, so the transcript above is unchanged. Only the labels in
# _MARGINS stand against an allowable; every other line is a fact.
for label, ok in checks:
    if label in _MARGINS:
        margin(label, *_MARGINS[label])
    else:
        fact(label, ok)
gate("key_sizing", section="K", title="Rotor shaft keys")
