"""Regenerate the tire-footprint examples from the ribbed-footprint spreadsheet.

Edit the CONFIG constants below (dual spacing, the placeholder pavement structure, the xlsx path),
then run:  python _generate.py
It writes <TireType>_<load>kip_<inflation>psi.json into load_equilibrated/ and literature_based/.

Needs: openpyxl, and nartfem_strains on the path (run from the repo, or keep this under strain_app/).
"""
import os, sys, json
import numpy as np
import openpyxl

# ------------------------------------------------------------------ CONFIG (edit here)
XLSX = os.environ.get("TIRE_XLSX",
    os.path.expanduser("~/Library/CloudStorage/GoogleDrive-kutay@mtu.edu/My Drive/_Docs/_Active_Proj/"
                       "26-05-MDOT-WideBaseTire/from_Syed/Ribbed_Tire_Footprints_and_Contact_Pressures.xlsx"))
DUAL_SPACING = 13.5            # center-to-center dual spacing (in)
LAYERS = [                     # placeholder pavement structure - replace with yours
    {"name": "AC", "type": "elastic", "thickness_in": 5.0, "E_psi": 400000, "nu": 0.35, "unit_weight_pcf": 145},
    {"name": "Base", "type": "elastic", "thickness_in": 8.0, "E_psi": 40000, "nu": 0.40, "unit_weight_pcf": 135},
    {"name": "Subbase", "type": "elastic", "thickness_in": 12.0, "E_psi": 20000, "nu": 0.40, "unit_weight_pcf": 130},
    {"name": "Subgrade", "type": "elastic", "E_psi": 5000, "nu": 0.45, "unit_weight_pcf": 120},
]
MODELS = {"load_equilibrated": "Load-Equilibrated Pressure Mode",
          "literature_based": "Literature-Based Pressure Model"}
# --------------------------------------------------------------------------------------

# make nartfem_strains importable (this file lives at strain_app/examples/tires_from_Syed/)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))          # strain_app/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))  # repo root (for nartfem)
from nartfem_strains import optimize_circles


def ribs_to_circles(ribs, n_tires, spacing, groove=0.0):
    """ribs: list of (width, length, pressure). Returns [(x, y, r, p), ...]."""
    nrib = len(ribs); mid = (nrib - 1) // 2
    nr = [optimize_circles(L, w) for (w, L, p) in ribs]
    xc = [0.0] * nrib
    for k in range(mid + 1, nrib): xc[k] = xc[k - 1] + nr[k - 1][1] + nr[k][1] + groove
    for k in range(mid - 1, -1, -1): xc[k] = xc[k + 1] - nr[k + 1][1] - nr[k][1] - groove
    one = []
    for k, (w, L, p) in enumerate(ribs):
        n, r = nr[k]
        for y in np.linspace(-(n - 1) * r, (n - 1) * r, n):
            one.append((xc[k], float(y), r, p))
    if n_tires == 1:
        return one
    return [(x - spacing / 2, y, r, p) for x, y, r, p in one] + [(x + spacing / 2, y, r, p) for x, y, r, p in one]


def load_cases(sheet):
    ws = openpyxl.load_workbook(XLSX, data_only=True)[sheet]
    cases = {}
    for row in list(ws.iter_rows(values_only=True))[1:]:
        Case, ttype, load, infl, rib, w, L, p = row
        if Case is None: continue
        cases.setdefault(Case, dict(type=ttype, load=load, infl=infl, ribs=[]))
        cases[Case]["ribs"].append((float(w), float(L), float(p)))
    return cases


def _f(v, n=4):
    s = ("%.*f" % (n, v)).rstrip("0").rstrip("."); return "0" if s in ("", "-0") else s


def write_case(path, name, C):
    circ = ",\n".join('      {"x_in": %s, "y_in": %s, "radius_in": %s, "pressure_psi": %s}'
                      % (_f(x), _f(y), _f(r), ("%.1f" % p).rstrip("0").rstrip(".")) for x, y, r, p in C)
    lay = json.dumps(LAYERS, indent=2).replace("\n", "\n  ")
    txt = ('{\n  "name": "%s",\n  "load": {\n    "type": "circles",\n    "circles": [\n%s\n    ]\n  },\n'
           '  "layers": %s,\n  "output": {"asphalt_bottom_layer": 1},\n'
           '  "domain": {"width_in": null, "depth_in": null},\n'
           '  "mesh": {"scale": 1.3, "import_file": null},\n'
           '  "solver": {"gauss_points": 16, "max_iter": 60, "reliability_pct": 95, "max_error_pct": 2.0, '
           '"atm_pressure_psi": 14.706}\n}\n') % (name, circ, lay)
    json.loads(txt)
    open(path, "w").write(txt)


def main():
    for mkey, sheet in MODELS.items():
        outdir = os.path.join(HERE, mkey); os.makedirs(outdir, exist_ok=True)
        for cid, c in sorted(load_cases(sheet).items()):
            n_tires = 2 if c["type"] == "Dual" else 1
            C = ribs_to_circles(c["ribs"], n_tires, DUAL_SPACING)
            tag = "load-equilibrated" if mkey == "load_equilibrated" else "literature-based"
            how = "dual tires (2, %.1f in spacing)" % DUAL_SPACING if n_tires == 2 else "single wide-base tire"
            name = "%s, %d kip / %d psi, %s model - %s; %d circles" % (c["type"], c["load"], c["infl"], tag, how, len(C))
            fn = "%s_%02dkip_%03dpsi.json" % (c["type"].replace(" ", ""), c["load"], c["infl"])
            write_case(os.path.join(outdir, fn), name, C)
    print("done")


if __name__ == "__main__":
    main()
