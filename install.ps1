# thumbcopy installer for Windows (PowerShell).
#   irm https://raw.githubusercontent.com/crazy-sp/thumbcopy/main/install.ps1 | iex
# Or download this file and run:  powershell -ExecutionPolicy Bypass -File install.ps1 [-Project] [-Yes]
# It downloads the latest release, puts the skill in Claude's skills folder, and runs setup (about 2 minutes).
param([switch]$Project, [switch]$Yes)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # makes downloads much faster in Windows PowerShell 5
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$Repo = "crazy-sp/thumbcopy"
if ($env:THUMBCOPY_YES) { $Yes = $true }
$DestRoot = if ($Project) { Join-Path (Get-Location) ".claude\skills" } else { Join-Path $HOME ".claude\skills" }
$Dest = Join-Path $DestRoot "thumbcopy"

function Say($m) { Write-Host "==> $m" -ForegroundColor Yellow }
function Die($m) { Write-Host "error: $m" -ForegroundColor Red; throw "thumbcopy install stopped" }   # throw, not exit: exit would close a window opened for irm | iex

# 1. Python 3.9+  (the Microsoft Store "python" stub is skipped because it fails the version check)
function Find-Python {
    $cands = @(@("py", "-3"), @("python"), @("python3"))
    foreach ($v in "313", "312", "311", "310") {
        $cands += , @("$env:LOCALAPPDATA\Programs\Python\Python$v\python.exe")
    }
    foreach ($c in $cands) {
        try {
            $exe = $c[0]; $rest = @($c | Select-Object -Skip 1)
            & $exe @rest -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) { return , $c }
        } catch { }
    }
    return $null
}
$Py = Find-Python
if (-not $Py) {
    Write-Host ""
    Write-Host "thumbcopy needs Python 3.9 or newer (free)."
    $haveWinget = [bool](Get-Command winget -ErrorAction SilentlyContinue)
    $ans = "n"
    if ($haveWinget) {
        $ans = if ($Yes) { "y" } else { Read-Host "Install Python 3.12 now with winget? [Y/n]" }
    }
    if ($haveWinget -and ($ans -eq "" -or $ans -match "^[Yy]")) {
        winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
        $Py = Find-Python
    }
    if (-not $Py) {
        Write-Host "Install Python from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'),"
        Die "then open a NEW PowerShell window and run this installer again."
    }
}
$PyExe = $Py[0]; $PyArgs = @($Py | Select-Object -Skip 1)
Say ("using " + (& $PyExe @PyArgs --version 2>&1))

# 2. get the skill (latest release zip, or a local folder when THUMBCOPY_SOURCE is set)
$Tmp = Join-Path ([IO.Path]::GetTempPath()) ("thumbcopy_" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $Tmp | Out-Null
try {
    if ($env:THUMBCOPY_SOURCE) {
        $Src = $env:THUMBCOPY_SOURCE
        if (-not (Test-Path (Join-Path $Src "SKILL.md"))) { Die "THUMBCOPY_SOURCE has no SKILL.md: $Src" }
    } else {
        $Url = "https://github.com/$Repo/releases/latest/download/thumbcopy.zip"
        Say "downloading $Url"
        Invoke-WebRequest -Uri $Url -OutFile (Join-Path $Tmp "thumbcopy.zip") -UseBasicParsing
        # verify the download against the release's published SHA-256 fingerprint
        $SumsUrl = "https://github.com/$Repo/releases/latest/download/SHA256SUMS.txt"
        $Sums = $null
        try { $Sums = (Invoke-WebRequest -Uri $SumsUrl -UseBasicParsing).Content } catch { }
        if ($Sums) {
            if ($Sums -is [byte[]]) { $Sums = [Text.Encoding]::UTF8.GetString($Sums) }
            $Want = ((($Sums -split "`n") | Where-Object { $_ -match "thumbcopy.zip" } | Select-Object -First 1) -split "\s+")[0]
            $Got = (Get-FileHash -Algorithm SHA256 (Join-Path $Tmp "thumbcopy.zip")).Hash.ToLower()
            if (-not $Want -or $Want.ToLower() -ne $Got) { Die "the download's fingerprint doesn't match (corrupted or tampered). Nothing was installed. Try again." }
            Say "download verified (SHA-256)"
        }
        Expand-Archive -Path (Join-Path $Tmp "thumbcopy.zip") -DestinationPath (Join-Path $Tmp "x") -Force
        $Src = Join-Path $Tmp "x\thumbcopy"
        if (-not (Test-Path (Join-Path $Src "SKILL.md"))) { Die "the download did not contain the skill; download the zip by hand from https://github.com/$Repo/releases" }
    }

    # 3. put it in Claude's skills folder (an older copy is kept as a backup)
    New-Item -ItemType Directory -Force -Path $DestRoot | Out-Null
    if (Test-Path $Dest) {
        $item = Get-Item $Dest -Force
        if ($item.LinkType) { Die "$Dest is a link (a developer install). Remove it first if you want the released version." }
        $TcHome = if ($env:THUMBCOPY_HOME) { $env:THUMBCOPY_HOME } else { Join-Path $HOME ".thumbcopy" }
        $Bk = Join-Path $TcHome ("backups\skill-" + (Get-Date -Format "yyyyMMdd-HHmmss"))   # outside the skills folder: no duplicate skill
        New-Item -ItemType Directory -Force -Path (Split-Path $Bk) | Out-Null
        Say "updating: the old copy is kept at $Bk"
        Move-Item $Dest $Bk
    }
    Copy-Item -Recurse $Src $Dest
    Say "skill installed: $Dest"

    # 4. one-time setup: Python environment, free fonts, face model, map, self-test
    Say "running setup (about 2 minutes, downloads ~150 MB once)"
    & $PyExe @PyArgs (Join-Path $Dest "scripts\setup.py")
    if ($LASTEXITCODE -ne 0) { Die "setup reported a problem (see above). Run it again, or open an issue with the output: https://github.com/$Repo/issues" }
} finally {
    Remove-Item -Recurse -Force $Tmp -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "  thumbcopy is ready."
Write-Host "  Open Claude Code in any folder and type, for example:"
Write-Host ""
Write-Host '    /thumbcopy make a thumbnail for my video "I built a game with Claude"'
Write-Host '    /thumbcopy copy the thumbnails in C:\Users\me\Desktop\refs for my video about budgeting'
Write-Host ""
Write-Host "  Problems?  run:  & `"$HOME\.thumbcopy\venv\Scripts\python.exe`" `"$Dest\scripts\doctor.py`""
Write-Host "  and see https://github.com/$Repo#troubleshooting"
