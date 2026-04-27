@echo off
title Plataforma de Analisis Retail - Alejandra Benedetti
color 0A
cls

echo.
echo  ============================================================
echo   PLATAFORMA DE ANALISIS RETAIL  -  Alejandra Benedetti
echo  ============================================================
echo.
echo  Iniciando servidor web...
echo.

cd /d "%~dp0"

REM Verificar que Python este disponible
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python no encontrado. Instala Python 3.10+ y vuelve a intentar.
    pause
    exit /b 1
)

REM Verificar que Flask este disponible
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo  [INFO] Instalando dependencias minimas...
    pip install flask --quiet
)

echo  [OK] Servidor iniciando en http://localhost:5051
echo.
echo  Abre tu navegador en:  http://localhost:5051
echo.
echo  Presiona Ctrl+C para detener el servidor.
echo  ============================================================
echo.

REM Abrir el navegador automaticamente despues de 2 segundos
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://localhost:5050"

REM Iniciar Flask
python app\webapp_gemini.py

echo.
echo  Servidor detenido.
pause
