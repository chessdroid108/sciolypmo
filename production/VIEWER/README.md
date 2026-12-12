# Offline 3D Assembly & Inspection Viewer (`production/VIEWER/`)

Double-click `index.html` directly from Finder (or open in Safari / Chrome / Firefox) — runs **100% offline** with zero backend, zero server, and zero internet access required.

- **Mouse:** Left-drag rotate (pan in Ortho views), Right-drag pan, Scroll zoom, Click any printed part to inspect.
- **Shortcuts:** `1` 3D · `2` Top XY · `3` Front XZ · `4` Side YZ · `R` Fit · `E` Toggle Explode · `L` Cycle 3D Labels · `Esc` Deselect.
- **Checklist:** Automatically saved locally in browser `localStorage` across reloads.
- **Rebuild data (read-only on existing CAD):** `uv run python scripts/neon/build_viewer_data.py`
