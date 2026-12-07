@echo off
rem Instala o youtube-agent-skill-br no Windows: yt-dlp, Pillow e o comando "yt" em qualquer pasta.
rem De dois cliques neste arquivo, ou rode no terminal dentro da pasta do pacote.
echo Instalando o youtube-agent-skill-br...
set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  echo.
  echo Python nao encontrado. Instale em https://www.python.org/downloads/
  echo marcando a opcao "Add python.exe to PATH", e rode este arquivo de novo.
  pause
  exit /b 1
)
%PY% -m pip install --upgrade yt-dlp pillow
powershell -NoProfile -Command "$d = '%~dp0'.TrimEnd('\'); $p = [Environment]::GetEnvironmentVariable('Path','User'); if (($p -split ';') | Where-Object { $_.TrimEnd('\') -eq $d }) { 'A pasta do pacote ja esta no PATH.' } else { $novo = if ($p) { $p.TrimEnd(';') + ';' + $d } else { $d }; [Environment]::SetEnvironmentVariable('Path', $novo, 'User'); 'Pronto: feche e abra o terminal para usar o comando yt de qualquer pasta.' }"
echo.
%PY% "%~dp0verificar.py"
echo.
echo Para comecar: yt ajuda
pause
