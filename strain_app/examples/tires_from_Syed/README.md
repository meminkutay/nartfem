# Tire-footprint examples (from Syed)

strain_app `circles` inputs built from the measured ribbed-tire footprints in
`from_Syed/Ribbed_Tire_Footprints_and_Contact_Pressures.xlsx` (Greene et al. 2010; Al-Qadi et al.
2004), 30 load–inflation cases per pressure model, for three tire types:

- **Dual** (5 ribs per tire) — modeled as two tires (`n_tires` effect: 2 footprints), center-to-center
  spacing **13.5 in** (a standard default — edit `x_in` or regenerate if your spacing differs). The
  nominal load is the pair total; each tire carries half.
- **NGWB 445** (445/50R22.5) and **NGWB 455** (455/55R22.5) — single wide-base tire, 9 ribs.

## Two pressure models (one folder each)

- `load_equilibrated/` — rib pressures scaled so the footprint carries **exactly** the nominal wheel
  load (recommended for mechanistic analysis: the correct total force is applied).
- `literature_based/` — the measured Greene rib pressures applied as-is; the integrated resultant can
  differ from the nominal load.

File naming: `<TireType>_<load>kip_<inflation>psi.json` (e.g. `NGWB445_12kip_100psi.json`).

## Why `circles` and not `footprint`

The measured ribs have **two different widths** (outer ~1.42 in, inner ~1.34 in), which the single-width
`footprint` load type can't represent. Each rib is therefore tiled into equal-area circles (the same
`optimize_circles` rule the app uses) with its own width, and the result is written as an explicit
`circles` load you can edit. Open any file in the app with **Open…**.

## Pavement structure is a placeholder

Every file uses a default flexible structure (AC 5 in / Base 8 in / Subbase 12 in / Subgrade;
elastic). **Replace the `layers` block** with your pavement before using the results. Everything about
the load (geometry and pressures) is the measured tire data; only the structure is a stand-in.
