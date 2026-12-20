#!/usr/bin/env bash
# All brand files in one command. Weights: master (1024, 256, 128, header) and small (64 px and less, menu bar).
# Marko's pick 20.12.2026: 300 and 500. Thicker: packaging/mantra/make_icons.sh 400 500
set -euo pipefail
W="${1:-300}"; S="${2:-500}"; ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; T="$(mktemp -d)"
python3 -I "$ROOT/packaging/mantra/make_alpha_icon.py" "$ROOT/assets/fonts/Inter-Variable.ttf" "$T/w" "$W"
python3 -I "$ROOT/packaging/mantra/make_alpha_icon.py" "$ROOT/assets/fonts/Inter-Variable.ttf" "$T/s" "$S"
python3 -I "$ROOT/packaging/mantra/make_fork_brand.py" "$ROOT" "$T/w/alpha-icon-1024.png" "$T/w/alpha-icon.svg" "$T/s/alpha-icon-1024.png" "$W" "$S"
cp "$T/w/alpha-icon.svg" "$ROOT/packaging/mantra/alpha-icon.svg"
