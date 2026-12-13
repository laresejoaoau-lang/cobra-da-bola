@echo off
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Python nao encontrado. Instale Python 3 e marque Add Python to PATH.
  pause
  exit /b 1
)
python expand_bank.py --cache-dir .cobra-cache
if errorlevel 1 (
  echo A importacao falhou. Os JSON originais nao foram substituidos antes da validacao.
  pause
  exit /b 1
)
python expand_bank.py --check --require-full
if errorlevel 1 (
  echo A validacao final falhou. Nao publique os arquivos ainda.
  pause
  exit /b 1
)
echo Importacao e validacao concluidas. Envie questions.json e lists.json ao GitHub.
pause
