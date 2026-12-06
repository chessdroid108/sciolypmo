# Neon Environment Setup & Tooling Record

**Owner:** Neon (Gemini)  
**Branch:** `neon/scientific-plan-and-cad`  
**Audit Date:** 2026-12-05 (UTC `2026-12-06T00:04Z`)

## 1. Host Machine & Base Toolchain

| Component | Verified Version / Value | Location |
|---|---|---|
| Hardware / Arch | Apple Silicon (`arm64`, `ARM64_T8142`) | MacBook Air |
| Operating System | macOS 26.6 (Build `25G72`, Darwin 25.6.0) | System |
| Package Manager | Homebrew `7.0.19` | `/opt/homebrew/bin/brew` |
| Python Env Manager | `uv 0.13.13` (aarch64-apple-darwin) | `/opt/homebrew/bin/uv` |
| Isolated Python | CPython `3.12.16` (managed by `uv`) | `.venv/bin/python` |
| GitHub CLI / Auth | `gh` authenticated (`chessdroid108`, HTTPS) | `/opt/homebrew/bin/gh` |
| Slicer | Bambu Studio `02.09.02.62` (`20261124164959`) | `/Applications/BambuStudio.app` |

## 2. Python Isolated Environment & Geometry Stack

Dependencies are pinned in [pyproject.toml](file:///Users/thefermentedone/sciolypmo/pyproject.toml) and locked in [uv.lock](file:///Users/thefermentedone/sciolypmo/uv.lock).

- **Structural biology / PDB & mmCIF parsing:** `gemmi==0.7.5`, `biopython==1.88`
- **Numerical & geometric computation:** `numpy==2.5.5`, `scipy==1.18.1`, `shapely==2.2.0`, `networkx==3.7`
- **Parametric CAD & watertight mesh generation:** `build123d==0.14.0` (OpenCASCADE `cadquery-ocp-novtk==8.0.1.1.0` + `lib3mf==2.5.0`), `trimesh==5.2.2`, `manifold3d==3.5.5`
- **Visualization & rendering:** `matplotlib==3.11.2`, `pillow==13.0.0`
- **Source verification & testing:** `pypdf==7.2.0`, `cryptography==51.0.1`, `beautifulsoup4==4.15.0`, `lxml==6.2.1`, `pytest==9.2.0`

**Geometry representation choice:**
- **Parametric B-rep CAD (`build123d` / OpenCASCADE)** is used where exact mechanical tolerances, fillets, chamfers, clearances, and STEP/STL/3MF interoperability matter (fit coupons, generic backbone clips, terminal endcaps, property markers, modular jig bases/keys).
- **Manifold mesh operations (`trimesh` + `manifold3d`)** are used for exact C-alpha swept reference geometry, collision/clearance verification against the 3UBE trace, watertightness/manifold QA checks, and plate export validation.

### Reproducible Setup Commands

```bash
# Full bootstrap (installs uv if needed, syncs .venv from uv.lock, verifies 3UBE.cif and Bambu Studio)
./scripts/neon/bootstrap.sh

# Or manual setup:
HOMEBREW_NO_AUTO_UPDATE=1 brew install uv
HOMEBREW_NO_AUTO_UPDATE=1 brew install --cask bambu-studio
uv sync --frozen
```

## 3. Offline Bambu Studio Configuration (Bambu Lab P1S, 0.4 mm Nozzle)

No Bambu Lab cloud login, printer LAN IP, or account credentials are used or stored. Slicing runs completely offline via the Bambu Studio CLI binary:
`/Applications/BambuStudio.app/Contents/MacOS/BambuStudio`

**Verified bundled system profiles** (`/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/`):
- **Machine profile:** `machine/Bambu Lab P1S 0.4 nozzle.json` (inherits `fdm_bbl_3dp_001_common.json`)
  - Nominal build volume: `256 × 256 × 256 mm`
  - Front-left cutter / exclusion zone (`bed_exclude_area`): `28 × 28 mm` at `(0,0)–(28,28)` and left strip `(0,28)–(8,256)` — kept clear in plate layouts.
  - Assumed nozzle: **0.4 mm** (confirm with printer owner before production).
- **Process profile (default):** `process/0.20mm Standard @BBL X1C.json` (the official `default_print_profile` referenced by `Bambu Lab P1S 0.4 nozzle.json`).
- **Filament profiles:**
  - PLA: `filament/Bambu PLA Basic @BBL P1S 0.4 nozzle.json` (resolved with its inheritance chain in `cad/neon/slicer_profiles/` so filament density, temperatures, and volumetric speed are populated offline).
  - PETG: `filament/Bambu PETG HF @BBL P1S 0.4 nozzle.json` (or `Generic PETG` fallback; resolved offline in `cad/neon/slicer_profiles/`).

**CLI Smoke Test Result (2026-12-05):**
- Verified `--arrange 1 --slice 0 --export-3mf` on a 20×20×10 mm test cube using `--datadir` in scratch.
- Exit code `0`; produced a valid sliced `.3mf` containing `Metadata/slice_info.config` (`prediction="336"` s, `used_m="0.70"` m) and `Metadata/plate_1.gcode`.
- **Important CLI finding:** Passing only a leaf filament JSON without resolving its `inherits` chain leaves `filament_density` unset (`used_g="0.00"` in `slice_info.config`). Our slicing wrapper (`scripts/neon/slice_plates.py`) flattens the official Bambu Studio JSON inheritance chain into offline resolved profile JSONs before invoking the CLI so both print time and filament mass (g) are computed by the slicer itself.

## 4. Non-Redistributable Sources & Local Retrieval Instructions

Public PDB structure data (`data/neon/raw/3UBE.cif`, RCSB PDB CC0 / public domain coordinate data) is stored in this repository with provenance in [SOURCE_PROVENANCE.json](file:///Users/thefermentedone/sciolypmo/data/neon/SOURCE_PROVENANCE.json).

The following copyrighted / sponsor-hosted files are **NOT committed** to this public repository. To reproduce local verification audits, retrieve them into an untracked scratch directory (e.g., `scratch/sources/`):

```bash
mkdir -p scratch/sources
# 1. Official 2027 Science Olympiad Division C Rules Manual (copyright Science Olympiad, Inc.)
curl -sSL -o scratch/sources/Science_Olympiad_Div_C_Rules_2027_for_Web_Secured.pdf \
  "https://www.soinc.org/sites/default/files/uploaded_files/Science_Olympiad_Div_C_Rules_2027_for_Web_Secured.pdf"

# 2. Official 3D Molecular Designs modified JUDE structure file (3UBE-edited.pdb)
curl -sSL -o scratch/sources/3UBE-edited.pdb \
  "https://custom.3dmoleculardesigns.com/scienceolympiad/soJude/universalAssets/jmol/pdb/3UBE-edited.pdb"
```

## 5. Known Installation Notes / Alternatives

- System Python was `3.15.0`, which lacks prebuilt wheels for several CAD/scientific packages; `uv` cleanly provisioned isolated CPython `3.12.16` in `.venv` without touching system Python.
- `pypdf` required `cryptography` (`51.0.1`) to parse AES-encrypted owner-password-secured PDFs (the 2027 Rules Manual); pinned in `pyproject.toml`.
- OpenSCAD and Blender were not needed because `build123d` + `trimesh` + `manifold3d` + `matplotlib` cover parametric CAD (STEP/STL/3MF), watertight mesh verification, and multi-view engineering renders cleanly on Apple Silicon.
