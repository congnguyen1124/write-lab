#!/bin/zsh
set -euo pipefail
cd "$(dirname "$0")/.."
python_bin=".venv/bin/python"
"$python_bin" scripts/make_icon.py
"$python_bin" -m PyInstaller --noconfirm --clean --windowed --onedir \
  --name WriteLab --icon build/WriteLab.icns \
  --osx-bundle-identifier local.writelab.ielts \
  --add-data "ui:ui" --add-data "prompts:prompts" \
  --collect-submodules openai.resources.responses \
  --collect-submodules openai.types.responses \
  --collect-submodules openai.lib._parsing \
  --hidden-import writelab.demo \
  --exclude-module tkinter --exclude-module unittest main.py
codesign --verify --deep --strict dist/WriteLab.app
dist/WriteLab.app/Contents/MacOS/WriteLab --self-check
echo "Đã tạo $PWD/dist/WriteLab.app"
