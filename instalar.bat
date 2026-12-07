@echo off
rem ============================================================================
rem  youtube-agent-skill-br: instalador unico para Windows.
rem  De dois cliques. Ele faz tudo sozinho:
rem    1. instala o Python, se faltar
rem    2. baixa (ou atualiza) o pacote do GitHub
rem    3. instala o yt-dlp e o Pillow
rem    4. instala as 13 skills no Claude (pasta de skills do seu usuario)
rem    5. cria o comando "yt" (atalho para o terminal)
rem    6. confere tudo
rem  Rode de novo quando quiser atualizar. Nada aqui pede senha nem publica nada.
rem ============================================================================
setlocal
chcp 65001 >nul
set "YTBR_BAT=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t = [IO.File]::ReadAllText($env:YTBR_BAT, [Text.Encoding]::UTF8); $i = $t.IndexOf(':' + 'POWERSHELL'); Invoke-Expression $t.Substring($t.IndexOf([char]10, $i) + 1)" & echo. & pause & exit /b
:POWERSHELL
# erros de programas externos (git, pip, winget) sao conferidos um a um
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}
$Repo = 'alessandrokatayama/youtube-agent-skill-br'
$Total = 6

function Passo($n, $t) { Write-Host ''; Write-Host "[$n/$Total] $t" -ForegroundColor Cyan }
function Ok($t)    { Write-Host "  OK     $t" -ForegroundColor Green }
function Aviso($t) { Write-Host "  AVISO  $t" -ForegroundColor Yellow }
function Falha($t) { Write-Host ''; Write-Host "  ERRO   $t" -ForegroundColor Red; exit 1 }

function Juntar-Path($pasta) {
  # poe a pasta no PATH do usuario (vale para janelas novas) e nesta janela
  $p = [Environment]::GetEnvironmentVariable('Path', 'User')
  $lista = @(); if ($p) { $lista = @($p -split ';' | Where-Object { $_ }) }
  if (-not ($lista | Where-Object { $_.TrimEnd('\') -ieq $pasta.TrimEnd('\') })) {
    [Environment]::SetEnvironmentVariable('Path', (($lista + $pasta) -join ';'), 'User')
  }
  if (-not (($env:Path -split ';') | Where-Object { $_.TrimEnd('\') -ieq $pasta.TrimEnd('\') })) {
    $env:Path = $env:Path.TrimEnd(';') + ';' + $pasta
  }
}

function Testar-Python($exe, $extra) {
  try {
    $v = & $exe @extra -c 'import sys; print(sys.version_info[0], sys.version_info[1])' 2>$null
    if ($LASTEXITCODE -eq 0 -and "$v" -match '^3 (\d+)$' -and [int]$Matches[1] -ge 10) { return $true }
  } catch {}
  return $false
}

function Achar-Python {
  foreach ($c in @(@('py', '-3'), @('python'), @('python3'))) {
    $exe = $c[0]; $extra = @($c | Select-Object -Skip 1)
    $cmd = Get-Command $exe -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    if ($cmd.Source -like '*\WindowsApps\*') { continue }   # o atalho que so abre a Microsoft Store
    if (Testar-Python $exe $extra) { return ,(@($exe) + $extra) }
  }
  # instalado agora ou fora do PATH desta janela
  $cands = @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue |
             Sort-Object { [int]($_.Directory.Name -replace '\D', '') } -Descending)
  foreach ($p in $cands) {
    if (Testar-Python $p.FullName @()) {
      Juntar-Path $p.DirectoryName
      Juntar-Path (Join-Path $p.DirectoryName 'Scripts')
      return ,@($p.FullName)
    }
  }
  return $null
}

Write-Host ''
Write-Host '  YouTube Agent Skill BR - instalador' -ForegroundColor White
Write-Host '  Pode levar alguns minutos na primeira vez. Deixe esta janela aberta.'

# ---------------------------------------------------------------- 1. Python
Passo 1 'Python'
$Py = Achar-Python
if (-not $Py) {
  if (Get-Command winget -ErrorAction SilentlyContinue) {
    Write-Host '  Python nao encontrado. Instalando o Python 3.13 (oficial, pelo winget)...'
    & winget install --id Python.Python.3.13 -e --scope user --silent --accept-package-agreements --accept-source-agreements
    $Py = Achar-Python
  }
  if (-not $Py) {
    Start-Process 'https://www.python.org/downloads/'
    Falha ('Nao consegui instalar o Python sozinho. Abri a pagina de download: instale marcando ' +
           '"Add python.exe to PATH" e rode este instalador de novo.')
  }
}
$PyExe = $Py[0]; $PyArgs = @($Py | Select-Object -Skip 1)
function RodaPy { & $PyExe @PyArgs @args }
Ok ("Python " + (RodaPy -c 'import platform; print(platform.python_version())'))

# ---------------------------------------------------------------- 2. pacote
Passo 2 'Pacote do GitHub'
$Aqui = Split-Path -Parent $env:YTBR_BAT
if (Test-Path (Join-Path $Aqui 'skills\yt-canais\canais.py')) { $Pacote = $Aqui }
else { $Pacote = Join-Path $env:USERPROFILE 'youtube-agent-skill-br' }
$Git = Get-Command git -ErrorAction SilentlyContinue

if ($Git -and (Test-Path (Join-Path $Pacote '.git'))) {
  & git -C $Pacote pull --ff-only --quiet
  if ($LASTEXITCODE -eq 0) { Ok "atualizado pelo git em $Pacote" }
  else { Aviso 'o git pull nao rodou (sem internet ou arquivos mudados na pasta); sigo com o que ja esta aqui' }
} elseif ($Git -and -not (Test-Path $Pacote)) {
  & git clone --quiet "https://github.com/$Repo.git" $Pacote
  if ($LASTEXITCODE -ne 0) { Falha 'nao consegui baixar o pacote. Confira a internet e rode de novo.' }
  Ok "baixado em $Pacote"
} else {
  $tmp = Join-Path $env:TEMP ('ytbr-' + [guid]::NewGuid().ToString('N'))
  New-Item -ItemType Directory -Path $tmp -ErrorAction Stop | Out-Null
  try {
    $zip = Join-Path $tmp 'pacote.zip'
    Invoke-WebRequest -UseBasicParsing "https://github.com/$Repo/archive/refs/heads/main.zip" -OutFile $zip -ErrorAction Stop
    Expand-Archive -Path $zip -DestinationPath $tmp -Force -ErrorAction Stop
    $src = Get-ChildItem $tmp -Directory | Select-Object -First 1
    New-Item -ItemType Directory -Path $Pacote -Force | Out-Null
    # copia por cima, sem apagar o que e seu (o cmd ja leu a linha que roda este instalador)
    & robocopy $src.FullName $Pacote /E /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy $LASTEXITCODE" }
    Ok "versao mais nova em $Pacote"
  } catch {
    if (Test-Path (Join-Path $Pacote 'skills\yt-canais\canais.py')) {
      Aviso 'nao consegui baixar a versao nova (internet?); sigo com a que ja esta aqui'
    } else {
      Falha "nao consegui baixar o pacote: $($_.Exception.Message). Confira a internet e rode de novo."
    }
  } finally {
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
  }
}
$Skills = Join-Path $Pacote 'skills'

# ---------------------------------------------------------------- 3. bibliotecas
Passo 3 'yt-dlp (le o YouTube) e Pillow (analisa thumbnails)'
RodaPy -m pip install --upgrade --disable-pip-version-check --quiet yt-dlp pillow
if ($LASTEXITCODE -ne 0) { Aviso 'o pip reclamou; o verificar no fim diz o que falta' } else { Ok 'instalados' }

# ---------------------------------------------------------------- 4. skills no Claude
Passo 4 'Skills no Claude'
Get-ChildItem $Skills -Directory -Recurse -Filter '__pycache__' -ErrorAction SilentlyContinue |
  Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
$Destino = Join-Path $env:USERPROFILE '.claude\skills'
New-Item -ItemType Directory -Path $Destino -Force -ErrorAction Stop | Out-Null
$nomes = @()
foreach ($s in Get-ChildItem $Skills -Directory -Filter 'yt-*') {
  & robocopy $s.FullName (Join-Path $Destino $s.Name) /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
  if ($LASTEXITCODE -ge 8) { Falha "nao consegui copiar a skill $($s.Name) para $Destino" }
  $nomes += $s.Name
}
Ok "$($nomes.Count) skills em $Destino"

# ---------------------------------------------------------------- 5. comando yt
Passo 5 'Comando yt'
Juntar-Path $Pacote
Ok 'comando "yt" disponivel em janelas novas do terminal'

# ---------------------------------------------------------------- 6. conferir
Passo 6 'Conferindo tudo'
Push-Location $Pacote
$env:YT_BR_INSTALADOR = '1'
try { RodaPy (Join-Path $Pacote 'verificar.py') } finally { Pop-Location }

Write-Host ''
Write-Host '  PRONTO. Agora:' -ForegroundColor Green
Write-Host '   1. Abra o app do Claude e clique na aba Code (plano Pro ou acima).'
Write-Host '   2. Embaixo da caixa de mensagem: Local, e em Open folder escolha uma pasta sua.'
Write-Host '   3. Escreva: "Cria o meu canal bolo-da-bia, sobre receitas de bolo".'
Write-Host '   Se o Claude ja estava aberto, feche e abra para ele ver as skills novas.'
Write-Host '   Para atualizar no futuro, rode este instalador de novo.'
exit 0
