@echo off
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
uv run --no-project python scripts/gen_all.py || exit /b 1
if not exist "解析版" mkdir "解析版"
typst compile --root . --input detail=1 book/detail.typ "解析版/高性能计算机体系结构_历年真题详解_开卷黑白版.pdf"
