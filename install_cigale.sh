#!/usr/bin/env bash
# Install CIGALE (https://cigale.lam.fr) into the *active* Python environment.
# CIGALE is not on PyPI. This clones the v2025.1 release, builds its model database
# (~3 GB source checkout, ~10-20 min), and installs it in editable mode.
#
# Usage:  conda activate newdata2026 && ./install_cigale.sh [install_dir]
set -euo pipefail
DEST=${1:-$PWD/cigale-v2025.1}
if [ ! -d "$DEST" ]; then
  git clone --depth 1 --branch v2025.1 https://gitlab.lam.fr/cigale/cigale.git "$DEST"
fi
cd "$DEST"
# CIGALE v2025.1 calls np.trapz, which recent NumPy releases removed; np.trapezoid is the same function.
grep -rl --include=*.py "np.trapz(" . | xargs -r sed -i.bak 's/np\.trapz(/np.trapezoid(/g'
python -m pip install configobj sqlalchemy rich
python setup.py build            # builds the SED model database (low-resolution BC03 by default)
python -m pip install --no-build-isolation -e .
python -c "import pcigale; print('CIGALE installed:', pcigale.__file__)"
