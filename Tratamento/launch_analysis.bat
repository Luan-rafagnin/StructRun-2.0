@echo off
REM Ferramenta de Análise Dinâmica - Launcher
REM Este script inicia a ferramenta de análise com interface gráfica

echo.
echo ========================================
echo  FERRAMENTA DE ANÁLISE DINÂMICA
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
echo Iniciando Ferramenta de Análise Dinâmica...
echo.

python analysis_tool.py

if errorlevel 1 (
    echo.
    echo ERRO: A aplicação encerrou com erro
    echo.
    pause
    exit /b 1
)

exit /b 0
