@echo off
cd /d "%~dp0"
if not exist .venv313\Scripts\python.exe py -3.13 -m venv .venv313
.venv313\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto erro
.venv313\Scripts\python.exe -m streamlit run app.py
pause
exit /b
:erro
echo Nao foi possivel instalar as dependencias. Consulte o README.
pause
