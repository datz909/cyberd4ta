@echo off
setlocal enabledelayedexpansion
title CYBERD4TA - Installation
color 0D
chcp 65001 >nul

pushd "%~dp0" >nul 2>nul
set MIN_MAJOR=3
set MIN_MINOR=8
set PY_INSTALL_VER=3.12.8
set PY_WINGET_ID=Python.Python.3.12
set SCRIPT=%~dp0cyberd4ta.py
set LOG=%~dp0setup.log
set INSTALL_TRIED=
set PYEXE=
set PYARGS=

echo ==================== %date% %time% ==================== > "%LOG%"

echo.
echo   ░▒▓  CYBERD4TA  -  INSTALLATION DES PREREQUIS  ▓▒░
echo.
echo   Tout se passe dans ce terminal : aucune fenetre ni page web ne sera ouverte.
echo   Journal detaille : %LOG%
echo.

REM ============================================================
REM  0. Fichier principal present ?
REM ============================================================
call :step "1/6  Verification du fichier cyberd4ta.py"
if not exist "%SCRIPT%" (
    call :err "cyberd4ta.py est introuvable dans : %~dp0"
    call :err "Place setup.bat et cyberd4ta.py dans le MEME dossier, puis relance."
    goto :fail
)
call :ok "cyberd4ta.py trouve."

REM ============================================================
REM  1. Recherche de Python 3 deja installe
REM ============================================================
call :step "2/6  Recherche de Python 3..."

py -3 -c "import sys" >nul 2>>"%LOG%"
if !errorlevel!==0 (
    set "PYEXE=py"
    set "PYARGS=-3"
    goto :check_version
)

python -c "import sys" >nul 2>>"%LOG%"
if !errorlevel!==0 (
    set "PYEXE=python"
    set "PYARGS="
    goto :check_version
)

call :locate_python
if defined PYEXE goto :check_version

call :log "Python introuvable dans le PATH ni aux emplacements standards."
goto :need_install

REM ============================================================
REM  2. Verification de la version
REM ============================================================
:check_version
for /f "delims=" %%v in ('"%PYEXE%" %PYARGS% --version 2^>^&1') do set "PYVER=%%v"
call :ok "Python detecte : !PYVER!  (%PYEXE% %PYARGS%)"
call :log "Python exe: %PYEXE% %PYARGS%"

"%PYEXE%" %PYARGS% -c "import sys; sys.exit(0 if sys.version_info >= (%MIN_MAJOR%,%MIN_MINOR%) else 1)" >nul 2>>"%LOG%"
if !errorlevel! neq 0 (
    call :warn "Version trop ancienne : Python %MIN_MAJOR%.%MIN_MINOR% ou plus recent est requis."
    goto :need_install
)
call :ok "Version compatible (Python %MIN_MAJOR%.%MIN_MINOR%+)."
goto :check_pip

REM ============================================================
REM  Installation automatique de Python (terminal uniquement)
REM ============================================================
:need_install
if defined INSTALL_TRIED (
    call :err "Python 3 reste introuvable/incompatible apres la tentative d'installation."
    call :err "Ferme ce terminal, ouvres-en un NOUVEAU, puis relance setup.bat."
    call :err "Si le probleme persiste, installe Python manuellement :"
    call :err "  https://www.python.org/downloads/  (coche ^"Add python.exe to PATH^")"
    goto :fail
)
set INSTALL_TRIED=1
set "PYEXE="
set "PYARGS="

call :check_windows_version
if !errorlevel! neq 0 (
    call :err "Windows trop ancien pour l'installation automatique (Windows 10+ requis)."
    call :err "Installe Python manuellement : https://www.python.org/downloads/"
    goto :fail
)

call :check_internet
if !errorlevel! neq 0 (
    call :err "Pas de connexion Internet detectee : impossible de telecharger Python."
    call :err "Connecte-toi a Internet puis relance setup.bat."
    goto :fail
)

echo.
call :step "Installation automatique de Python %PY_INSTALL_VER%..."
call :install_python
call :refresh_path
if not defined PYEXE call :locate_python

if not defined PYEXE (
    call :err "L'installation automatique de Python a echoue."
    call :err "Consulte %LOG% pour le detail, ou installe manuellement :"
    call :err "  https://www.python.org/downloads/"
    goto :fail
)
call :ok "Python installe avec succes."
goto :check_version

REM ============================================================
REM  3. pip
REM ============================================================
:check_pip
echo.
call :step "3/6  Verification de pip..."
"%PYEXE%" %PYARGS% -m pip --version >nul 2>>"%LOG%"
if !errorlevel! neq 0 (
    call :warn "pip est absent, reparation avec ensurepip..."
    "%PYEXE%" %PYARGS% -m ensurepip --upgrade >nul 2>>"%LOG%"
    "%PYEXE%" %PYARGS% -m pip --version >nul 2>>"%LOG%"
    if !errorlevel! neq 0 (
        call :err "Impossible d'installer pip automatiquement. Voir %LOG%."
        goto :fail
    )
)
call :ok "pip disponible."

echo.
call :step "4/6  Mise a jour de pip..."
"%PYEXE%" %PYARGS% -m pip install --upgrade pip --quiet --disable-pip-version-check >>"%LOG%" 2>&1
if !errorlevel! neq 0 (
    call :warn "Mise a jour de pip non bloquante echouee, on continue."
) else (
    call :ok "pip a jour."
)

REM ============================================================
REM  4. Module requests (avec 2 tentatives)
REM ============================================================
echo.
call :step "5/6  Installation du module requis : requests..."
"%PYEXE%" %PYARGS% -c "import requests" >nul 2>>"%LOG%"
if !errorlevel!==0 (
    call :ok "requests est deja installe."
    goto :final_check
)

"%PYEXE%" %PYARGS% -m pip install requests --quiet --disable-pip-version-check >>"%LOG%" 2>&1
if !errorlevel! neq 0 (
    call :warn "Echec installation standard, nouvel essai avec --user..."
    "%PYEXE%" %PYARGS% -m pip install --user requests --quiet --disable-pip-version-check >>"%LOG%" 2>&1
)

"%PYEXE%" %PYARGS% -c "import requests" >nul 2>>"%LOG%"
if !errorlevel! neq 0 (
    call :warn "Nouvelle tentative avec --no-cache-dir..."
    "%PYEXE%" %PYARGS% -m pip install --user --no-cache-dir requests --quiet --disable-pip-version-check >>"%LOG%" 2>&1
)

"%PYEXE%" %PYARGS% -c "import requests" >nul 2>>"%LOG%"
if !errorlevel! neq 0 (
    call :warn "requests non installe : CYBERD4TA utilisera le mode integre (urllib), tout fonctionne quand meme."
    goto :final_check
)
call :ok "requests installe et verifie."

REM ============================================================
REM  5. Verification finale avant lancement
REM ============================================================
:final_check
echo.
call :step "6/6  Verification finale..."
"%PYEXE%" %PYARGS% -c "import ast; ast.parse(open(r'%SCRIPT%', encoding='utf-8').read())" 2>>"%LOG%"
if !errorlevel! neq 0 (
    call :err "cyberd4ta.py contient une erreur de syntaxe ou est illisible. Voir %LOG%."
    goto :fail
)
call :ok "Script valide syntaxiquement."

REM ============================================================
REM  Lancement
REM ============================================================
:launch
echo.
call :ok "Tous les prerequis sont OK."
call :step "Lancement de CYBERD4TA..."
echo.
"%PYEXE%" %PYARGS% "%SCRIPT%"
set LAUNCH_CODE=!errorlevel!
echo.
if !LAUNCH_CODE! neq 0 (
    call :warn "CYBERD4TA s'est termine avec un code d'erreur (!LAUNCH_CODE!)."
    call :warn "Consulte %LOG% si besoin."
)
pause
exit /b 0

:fail
echo.
echo [x] Installation interrompue. Corrige le point ci-dessus puis relance setup.bat.
echo [x] Journal complet disponible dans : %LOG%
echo.
pause
exit /b 1


REM ############################################################
REM  SOUS-ROUTINES
REM ############################################################

:log
echo [%time%] %~1 >> "%LOG%"
exit /b 0

:step
echo [*] %~1
call :log "STEP: %~1"
exit /b 0

:ok
echo [+] %~1
call :log "OK: %~1"
exit /b 0

:warn
echo [!] %~1
call :log "WARN: %~1"
exit /b 0

:err
echo [x] %~1
call :log "ERROR: %~1"
exit /b 0

REM ------------------------------------------------------------
REM  :check_windows_version - exige Windows 10 (build 10.0) ou +
REM ------------------------------------------------------------
:check_windows_version
for /f "tokens=4-7 delims=[.] " %%a in ('ver') do (set WINVER=%%a)
ver | findstr /i "10\.0\. 11\.0\." >nul
if !errorlevel!==0 (
    call :log "Windows version OK (%WINVER%)."
    exit /b 0
)
call :log "Windows version non reconnue comme >=10 (chaine ver: %WINVER%)."
exit /b 1

REM ------------------------------------------------------------
REM  :check_internet - verifie l'acces reseau avant de telecharger
REM ------------------------------------------------------------
:check_internet
where curl >nul 2>nul
if !errorlevel!==0 (
    curl -s -m 8 -o nul -w "%%{http_code}" https://www.python.org/ > "%TEMP%\cyberd4ta_net.txt" 2>>"%LOG%"
    set /p NETCODE=<"%TEMP%\cyberd4ta_net.txt"
    del /q "%TEMP%\cyberd4ta_net.txt" >nul 2>nul
    if "!NETCODE!"=="200" (
        call :log "Internet OK via curl (HTTP !NETCODE!)."
        exit /b 0
    )
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { (Invoke-WebRequest -Uri 'https://www.python.org/' -UseBasicParsing -TimeoutSec 8).StatusCode } catch { exit 1 }" >>"%LOG%" 2>&1
if !errorlevel!==0 (
    call :log "Internet OK via PowerShell."
    exit /b 0
)
call :log "Pas d'acces Internet detecte."
exit /b 1

REM ------------------------------------------------------------
REM  :locate_python - cherche python.exe aux emplacements standards
REM  (utile juste apres installation, PATH pas encore propage).
REM ------------------------------------------------------------
:locate_python
set "PYEXE="
set "PYARGS="
for %%P in (
    "%LocalAppData%\Programs\Python\Python313\python.exe"
    "%LocalAppData%\Programs\Python\Python312\python.exe"
    "%LocalAppData%\Programs\Python\Python311\python.exe"
    "%LocalAppData%\Programs\Python\Python310\python.exe"
    "%LocalAppData%\Programs\Python\Python39\python.exe"
    "%LocalAppData%\Programs\Python\Python38\python.exe"
    "%ProgramW6432%\Python313\python.exe"
    "%ProgramW6432%\Python312\python.exe"
    "%ProgramW6432%\Python311\python.exe"
    "%ProgramW6432%\Python310\python.exe"
    "%ProgramFiles%\Python313\python.exe"
    "%ProgramFiles%\Python312\python.exe"
    "%ProgramFiles%\Python311\python.exe"
    "%ProgramFiles(x86)%\Python313\python.exe"
    "%ProgramFiles(x86)%\Python312\python.exe"
) do (
    if not defined PYEXE (
        if exist %%P (
            %%P -c "import sys" >nul 2>>"%LOG%"
            if !errorlevel!==0 (
                set "PYEXE=%%~P"
                set "PYARGS="
            )
        )
    )
)
if defined PYEXE (
    call :log "Python localise manuellement : %PYEXE%"
) else (
    call :log "Aucun python.exe trouve aux emplacements standards."
)
exit /b 0

REM ------------------------------------------------------------
REM  :refresh_path - relit le PATH depuis le registre (HKCU + HKLM)
REM  pour voir une installation faite par un process externe
REM  (winget / installeur) sans avoir a rouvrir le terminal.
REM ------------------------------------------------------------
:refresh_path
set "USERPATH="
set "SYSPATH="
for /f "skip=2 tokens=2,*" %%A in ('reg query "HKCU\Environment" /v Path 2^>nul') do set "USERPATH=%%B"
for /f "skip=2 tokens=2,*" %%A in ('reg query "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" /v Path 2^>nul') do set "SYSPATH=%%B"
if defined SYSPATH set "PATH=%SYSPATH%"
if defined USERPATH set "PATH=%PATH%;%USERPATH%"
call :log "PATH rafraichi depuis le registre."
python -c "import sys" >nul 2>>"%LOG%"
if !errorlevel!==0 (
    set "PYEXE=python"
    set "PYARGS="
)
exit /b 0

REM ------------------------------------------------------------
REM  :install_python - winget d'abord, sinon telechargement direct
REM  (curl puis PowerShell), installation 100%% silencieuse,
REM  2 tentatives de telechargement, tout reste dans la console.
REM ------------------------------------------------------------
:install_python
where winget >nul 2>nul
if !errorlevel!==0 (
    call :log "Tentative winget..."
    winget install -e --id %PY_WINGET_ID% --scope user --silent --accept-package-agreements --accept-source-agreements >>"%LOG%" 2>&1
    call :refresh_path
    if not defined PYEXE call :locate_python
    if defined PYEXE (
        call :log "Installation reussie via winget."
        exit /b 0
    )
    call :log "winget n'a pas abouti, passage a la methode telechargement direct."
) else (
    call :log "winget absent sur ce systeme."
)

set ARCH_SUFFIX=amd64
if /i "%PROCESSOR_ARCHITECTURE%"=="ARM64" set ARCH_SUFFIX=arm64
if /i "%PROCESSOR_ARCHITECTURE%"=="x86" if not defined PROCESSOR_ARCHITEW6432 set ARCH_SUFFIX=win32

if "%ARCH_SUFFIX%"=="win32" (
    set INSTALLER=python-%PY_INSTALL_VER%.exe
) else (
    set INSTALLER=python-%PY_INSTALL_VER%-%ARCH_SUFFIX%.exe
)
set "DL=%TEMP%\%INSTALLER%"
set "PYURL=https://www.python.org/ftp/python/%PY_INSTALL_VER%/%INSTALLER%"

call :log "Telechargement : %PYURL%"
if exist "%DL%" del /q "%DL%" >nul 2>nul

set DL_OK=0
for /l %%i in (1,1,2) do (
    if "!DL_OK!"=="0" (
        where curl >nul 2>nul
        if !errorlevel!==0 (
            curl -L --fail --silent --show-error -o "%DL%" "%PYURL%" >>"%LOG%" 2>&1
        )
        if not exist "%DL%" (
            powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $ProgressPreference='SilentlyContinue'; try { Invoke-WebRequest -Uri '%PYURL%' -OutFile '%DL%' -UseBasicParsing } catch { exit 1 }" >>"%LOG%" 2>&1
        )
        if exist "%DL%" set DL_OK=1
    )
)

if not exist "%DL%" (
    call :log "Telechargement impossible apres 2 tentatives (curl + PowerShell)."
    exit /b 1
)
call :log "Telechargement OK : %DL%"

call :step "Installation silencieuse de Python (patiente, ca peut prendre une minute)..."
start "" /wait /b "%DL%" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=0 Include_test=0 Include_doc=0 Include_pip=1 Include_tcltk=1
set INST_CODE=!errorlevel!
call :log "Code retour installeur Python : !INST_CODE!"
del /q "%DL%" >nul 2>nul

call :refresh_path
if not defined PYEXE call :locate_python
exit /b 0