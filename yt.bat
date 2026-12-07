@echo off
rem yt: atalho para o yt.py no Windows. Rode o instalar.bat uma vez para usar de qualquer pasta.
where python >nul 2>nul
if %errorlevel%==0 (
  python "%~dp0yt.py" %*
) else (
  py -3 "%~dp0yt.py" %*
)
