#!/usr/bin/env bash
set -euo pipefail

# Reproducible environment bootstrap for Neon's 2027 Protein Modeling C workspace (macOS Apple Silicon).
# Installs uv (if absent), syncs pinned Python 3.12 environment from pyproject.toml + uv.lock,
# checks Bambu Studio installation, and downloads public 3UBE.cif if absent.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

if ! command -v uv >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    echo "Installing uv via Homebrew..."
    HOMEBREW_NO_AUTO_UPDATE=1 brew install uv
  else
    echo "ERROR: uv not found and Homebrew unavailable. Install uv from https://docs.astral.sh/uv/" >&2
    exit 1
  fi
fi

echo "Syncing isolated Python 3.12 environment with uv..."
uv sync --frozen

if [[ ! -f "data/neon/raw/3UBE.cif" ]]; then
  echo "Downloading public RCSB mmCIF structure 3UBE.cif..."
  mkdir -p data/neon/raw
  curl -sSL -o data/neon/raw/3UBE.cif "https://files.rcsb.org/download/3UBE.cif"
fi

if [[ ! -d "/Applications/BambuStudio.app" ]]; then
  echo "WARNING: /Applications/BambuStudio.app not found."
  echo "Install via: HOMEBREW_NO_AUTO_UPDATE=1 brew install --cask bambu-studio"
else
  echo "Found Bambu Studio: $(/Applications/BambuStudio.app/Contents/MacOS/BambuStudio --help 2>&1 | head -n 1 || true)"
fi

echo "Bootstrap complete. Run tests with: uv run pytest"
