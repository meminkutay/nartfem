# strain_app verification vs MDOT WBT report (SPR-1720)

Verifying `strain_app` (nartfem FEM + MatLEA) against the layered-elastic strain comparisons in
**SPR-1720**, "Quantifying the Impact of Wide Base Tires on Pavement Performance in Michigan"
(You, Yin, Hiller, Jin; MTU/MDOT, Dec 2022). The report computes DT-vs-WBT critical strains with
**JULEA** (the LE engine in Pavement ME) and cross-checks a subset with **BISAR** (Table 4.19).

## What maps to strain_app

| Report quantity | Table | strain_app output |
|---|---|---|
| AC-bottom horizontal tensile (fatigue) | 4.11 (4 struct), 4.5 (9.5″, RF sweep) | `eps_h_max` |
| Subgrade-top vertical (rutting) | 4.38 | `eps_zz_subgrade` |
| Mid-base / mid-subbase vertical | 4.36, 4.37 | profile |
| Mid-AC-sublayer vertical | 4.21–4.23 | profile (near-surface JULEA artifact) |
| JULEA-vs-BISAR cross-check | 4.19 | code-to-code tolerance benchmark |

## Inputs (match JULEA's idealization)

- **All layers linear-elastic** (AC as fixed-E `elastic`, E = E\*×0.5 per Table 4.4 RF_DM=0.5; unbound at fixed Mr). Not the viscoelastic `ac` block, not stress-dependent unbound.
- Poisson: AC 0.25, base/subbase 0.35, subgrade 0.40 (BISAR Fig 4.14).
- 9.5″ structure: AC1 2.0″@356,783 · AC2 2.5″@428,849 · AC3 5.0″@504,032; Base 6″@33,000; Subbase 18″@20,000; Subgrade@5,000 psi.
- Loads (half-axle 9,000 lb): **DT** = 2 circles 4,500 lb, c-c spacing **12″** (their value, not 13.5″), contact p = tire p. **WBT** = 1 circle 9,000 lb, contact p = tire p × (1+k), k∈{0,.1,.2,.3}. Radius = √(load/(π·p_contact)) — matches Table 4.18 exactly.
- `output.asphalt_bottom_layer = 3` (tensile plane at true AC bottom, 9.5″).

Backbone input JSONs: `strain_app/.../wbt_verify/inputs/9p5_{DT,WBT}_{80..125}psi.json` (also delivered in chat).

## First run — backbone (9.5″, 5 pressures, DT + WBT k=0, both engines)

Ran 2026-12-16. 10 cases, both engines, ~9 s total.

**Result splits in two:**

1. **Relative WBT effect reproduces to ~1%** (the report's actual conclusion). WBT/DT tensile ratio:
   JULEA 1.092→1.171 (80→125 psi); MatLEA 1.098→1.181; nartfem 1.102→1.186.
2. **Large systematic ABSOLUTE offset vs JULEA/BISAR**, shared by both engines:

   | | AC-bottom tensile | Subgrade-top vertical |
   |---|---|---|
   | MatLEA vs report | −18% (mean, −17.1 to −18.0) | +54% (+51 to +56) |
   | nartfem vs report | −18% | +51% |

   The two engines agree with **each other** to <2% (e.g. 112.0 vs 111.2 tensile; 217.0 vs 213.4 subgrade), consistent with `strain_app_TODO.md`. So it is **not** an engine-vs-engine disagreement.

## Diagnosis (open)

Both engines agree with each other but disagree with **both** independent LE codes (JULEA≈BISAR, Table 4.19), and the two offsets go in **opposite directions** (tensile low, subgrade high) while the WBT/DT ratios are preserved. That is the signature of a **modeling-convention mismatch, not a solver bug**. Prime suspect: **interface bonding.** JULEA input (Fig 4.3) shows a nonzero "Slip" column (0.1E+06) on the lower interfaces → JULEA used slip/frictionless interfaces; strain_app has no interface-slip parameter (`_LAYER_FIELDS` has none) and assumes fully bonded layers. Bonded-vs-slip changes bending-stiffness distribution and can push AC-bottom tensile and subgrade vertical in opposite directions.

Note: this is the **first** check of MatLEA/nartfem against an *independent* LE code. Prior validation was MatLEA↔nartfem and MatLEA↔half-space exact (0.03%); a layered multi-interface system had not been checked against BISAR/JULEA before.

## Next steps

1. Pin down JULEA's interface condition from the report's "Slip" values (and Pavement ME's default — Pavement ME uses full-friction/bonded by default, so the report may have deliberately set slip). Confirm what BISAR used (Fig 4.14 "Full Friction Between Layers?" unchecked, Spring Compliance 0).
2. Reduce to the **single WBT circle (axisymmetric)**, which is the cleanest case, and compare MatLEA against a third independent axisymmetric LE reference to decide whether the offset is interface-convention or something in the layered Hankel solution.
3. If interface slip is the cause, decide whether strain_app/`matlea_core` should expose an interface-slip (spring-compliance) parameter to match JULEA/BISAR, or whether the verification should instead be run with a bonded JULEA case.
4. Only after the single-circle case agrees, scale to the other structures (5″, 11.5″) and the WBT contact-pressure sweep (k=0/.1/.2/.3).

Until (1)–(2) resolve, strain_app reproduces the report's **relative** WBT/DT findings but not its **absolute** strain magnitudes.
