@echo off
rem Abre la interfaz grafica del analizador de Lua (doble clic).
cd /d "%~dp0"
python -c "import ply" 2>nul || python -m pip install -r requirements.txt
python src\interfaz.py
if errorlevel 1 pause
