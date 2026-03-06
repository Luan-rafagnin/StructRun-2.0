@echo off
REM Comparação Rápida - Usa pastas padrão
REM sem_isoladores/ vs com_isoladores/

echo.
echo ========================================
echo  COMPARAÇÃO RÁPIDA
echo ========================================
echo.
echo Este script compara automaticamente:
echo   - sem_isoladores/
echo   - com_isoladores/
echo.
echo Resultados em: outputs/comparacao/
echo.
echo ========================================
echo.

REM Verifica se Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python não foi encontrado!
    pause
    exit /b 1
)

REM Verifica dependências
python -c "import pandas; import numpy; import matplotlib" >nul 2>&1
if errorlevel 1 (
    echo Instalando dependências...
    python -m pip install pandas numpy matplotlib --quiet
)

REM Executa comparação
python quick_compare.py

exit /b 0
