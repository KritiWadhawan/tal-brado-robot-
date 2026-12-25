#!/usr/bin/env bash
# Started by START-SETUP.bat. Copies the project into Ubuntu and runs setup.sh.
set -e
cd "$(dirname "${BASH_SOURCE[0]}")"
dest="$HOME/tal-brabo-ready"
mkdir -p "$dest"
cp -f ./*.py setup.sh check.sh sliders.sh README.md "$dest/"
echo "Project copied to $dest"
cd "$dest"
exec bash setup.sh
