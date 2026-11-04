#!/usr/bin/env bash
# Builds dist/ConsentQuest.app on a Mac.   Run:  bash build_mac.sh
set -euo pipefail
cd "$(dirname "$0")"

PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python

echo "Installing build tools..."
$PY -m pip install --quiet -r requirements.txt pyinstaller

echo "Building ConsentQuest.app (takes about a minute)..."
$PY -m PyInstaller --noconfirm --log-level WARN ConsentQuest.spec

echo "Checking that it starts..."
rm -f ~/Documents/ConsentQuest/output/smoke_test.txt
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy dist/ConsentQuest.app/Contents/MacOS/ConsentQuest --smoke-test
test -f ~/Documents/ConsentQuest/output/smoke_test.txt

echo
echo "Done: dist/ConsentQuest.app (saves to ~/Documents/ConsentQuest)"
