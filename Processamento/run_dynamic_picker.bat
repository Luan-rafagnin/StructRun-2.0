@echo off
setlocal

REM Root folder of this script
set "ROOT=%~dp0"
set "EXE=%ROOT%build\Release\StructRunDynamic.exe"
set "DEFAULT_IN=%ROOT%InputStructures"
set "DEFAULT_OUT=%ROOT%outputs"

if not exist "%EXE%" (
  echo [ERRO] Executavel nao encontrado: %EXE%
  echo Compile primeiro com: cmake --build build --config Release
  exit /b 1
)

REM Escolher arquivo de estrutura
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object Windows.Forms.OpenFileDialog; $f.InitialDirectory='%DEFAULT_IN%'; $f.Filter='Arquivos TXT (*.txt)|*.txt|Todos os arquivos (*.*)|*.*'; $f.Title='Selecione o arquivo de estrutura'; if($f.ShowDialog() -eq 'OK'){Write-Output $f.FileName}"`) do set "STRUCT_FILE=%%I"
if not defined STRUCT_FILE (
  echo [ERRO] Arquivo de estrutura nao selecionado. Encerrando.
  exit /b 1
)

REM Escolher arquivo de acelerograma
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object Windows.Forms.OpenFileDialog; $f.InitialDirectory='%DEFAULT_IN%'; $f.Filter='Arquivos TXT (*.txt)|*.txt|Todos os arquivos (*.*)|*.*'; $f.Title='Selecione o arquivo de acelerograma'; if($f.ShowDialog() -eq 'OK'){Write-Output $f.FileName}"`) do set "ACCEL_FILE=%%I"
if not defined ACCEL_FILE (
  echo [ERRO] Arquivo de acelerograma nao selecionado. Encerrando.
  exit /b 1
)

REM Escolher pasta de saida (padrao: outputs)
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; $f=New-Object Windows.Forms.FolderBrowserDialog; $f.Description='Selecione a pasta de saida (sera criada se nao existir)'; $f.SelectedPath='%DEFAULT_OUT%'; if($f.ShowDialog() -eq 'OK'){Write-Output $f.SelectedPath}"`) do set "OUT_DIR=%%I"
if not defined OUT_DIR set "OUT_DIR=%DEFAULT_OUT%"
if not exist "%OUT_DIR%" mkdir "%OUT_DIR%"

echo Executando...
echo Estrutura:     %STRUCT_FILE%
echo Acelerograma:  %ACCEL_FILE%
echo Saida em:      %OUT_DIR%
echo.

"%EXE%" "%STRUCT_FILE%" "%ACCEL_FILE%" "%OUT_DIR%"
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
  echo [OK] Concluido. Resultados em: %OUT_DIR%
) else (
  echo [ERRO] Execucao retornou codigo %RC%.
)

exit /b %RC%
