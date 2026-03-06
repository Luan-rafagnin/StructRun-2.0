@echo off
REM Comparador de Estruturas - Launcher
REM Este script inicia o comparador com interface gráfica

echo.
echo ========================================
echo  COMPARADOR DE ESTRUTURAS
echo ========================================
echo.

REM Verifica se Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python não foi encontrado!
    echo Por favor, instale Python 3.7+ em: https://www.python.org/
    echo.
    pause
    exit /b 1
)

REM Verifica dependências
echo Verificando dependências...
python -c "import pandas; import numpy; import matplotlib" >nul 2>&1
if errorlevel 1 (
    echo.
    echo Aviso: Algumas dependências não foram encontradas.
    echo Instalando dependências necessárias...
    python -m pip install pandas numpy matplotlib --quiet
    if errorlevel 1 (
        echo ERRO: Falha ao instalar dependências
        echo Execute manualmente: pip install pandas numpy matplotlib
        pause
        exit /b 1
    )
)

echo OK - Todas as dependências estão instaladas
echo.

REM Inicia a aplicação
echo Iniciando Comparador de Estruturas...
echo.

python compare_analysis.py

if errorlevel 1 (
    echo.
    echo ERRO: A aplicação encerrou com erro
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo  Comparação concluída!
echo ========================================
echo.
pause
