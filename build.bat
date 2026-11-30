@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
python scripts\gen_all.py || exit /b 1
typst compile --root . book/main.typ 高性能计算机体系结构_往年试题_参考解析.pdf
typst compile --root . book/exams.typ 高性能计算机体系结构_往年试卷_数字版.pdf
