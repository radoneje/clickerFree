#!/bin/sh
set -eu
d="${1:-$PWD/ops/dist}"
mkdir -p "$d"
d=$(cd "$d" && pwd)
worker/.venv/bin/pyinstaller --noconfirm --windowed --onedir --name ClickerFree \
  --osx-bundle-identifier ru.rustv.clickerfree --icon "$PWD/worker/ClickerFree.icns" \
  --paths worker/src --hidden-import keyring.backends.macOS --hidden-import Quartz \
  --distpath "$d/mac" --specpath "$d" --workpath "$d/build" worker/macos_app.py
codesign --verify --deep --strict "$d/mac/ClickerFree.app"
ditto -c -k --keepParent "$d/mac/ClickerFree.app" "$d/ClickerFree-macOS-arm64.zip"
