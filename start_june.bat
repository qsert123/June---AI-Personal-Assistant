@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python june_gui.py
