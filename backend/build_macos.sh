#!/usr/bin/env bash
# Build the "Finance CPA Agent" macOS .app.
# Run this on a Mac (packaging is OS-specific — it cannot be cross-built).
#
#   cd backend && ./build_macos.sh
#
# Output: backend/dist/Finance CPA Agent.app  (double-click to open)
set -euo pipefail
cd "$(dirname "$0")"   # -> backend/

echo "==> Building the frontend"
( cd ../frontend && npm install && npm run build )

echo "==> Installing Python dependencies"
python3 -m pip install -r requirements.txt -r requirements-desktop.txt

echo "==> Packaging the app with PyInstaller"
python3 -m PyInstaller --noconfirm desktop.spec

echo
echo "Done. Open:  backend/dist/Finance CPA Agent.app"
echo "(First launch: right-click → Open to get past Gatekeeper on an unsigned app.)"
