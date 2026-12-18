#!/bin/sh
# Build a standalone app for the current OS into ./dist (requires: pip install pyinstaller)
set -e
cd "$(dirname "$0")/.."
pyinstaller --noconfirm --windowed --name TaskTracker --paths src \
--osx-bundle-identifier io.github.tasktracker.tasktracker \
packaging/launcher.py