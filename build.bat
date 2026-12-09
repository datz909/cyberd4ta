@echo off
REM Cree un cyberd4ta.exe autonome (a lancer UNE fois sur un PC avec Python) :
REM le .exe obtenu fonctionne ensuite sur n'importe quel Windows, sans Python.
cd /d "%~dp0"
py -3 -m pip install --upgrade pyinstaller requests || python -m pip install --upgrade pyinstaller requests
py -3 -m PyInstaller --onefile --console --name cyberd4ta cyberd4ta.py || python -m PyInstaller --onefile --console --name cyberd4ta cyberd4ta.py
echo.
echo Resultat : dist\cyberd4ta.exe
pause
