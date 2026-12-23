# Yap one-line installer for Windows.
#
#   irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex
#
# It asks for Administrator rights once (UAC), downloads Yap to
# %LOCALAPPDATA%\Yap\app, makes sure Python 3.10+ exists, adds the `yap`
# command to your user PATH, and opens the setup menu.

param(
    [switch]$DryRun,
    [switch]$NoElevate,
    [switch]$NoPause,
    [string]$Ref = "main",
    [string]$InstallDir,
    [string]$RepoZipUrl
)

$ErrorActionPreference = "Stop"
$Repo = "arbhlabs/yap"
$BootstrapUrl = "https://raw.githubusercontent.com/arbhlabs/yap/$Ref/bootstrap.ps1"

function Test-IsAdmin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Write-Step([string]$Text) {
    Write-Host ""
    Write-Host "  Yap  " -ForegroundColor DarkYellow -NoNewline
    Write-Host $Text -ForegroundColor White
}

function Find-PythonExe {
    foreach ($name in @("python", "python3")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) {
            $ok = & $cmd.Source -c "import sys; print(1 if sys.version_info >= (3, 10) else 0)" 2>$null
            if ($ok -eq "1") { return $cmd.Source }
        }
    }
    $py = Get-Command "py" -ErrorAction SilentlyContinue
    if ($py) {
        $exe = & py -3 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $exe) {
            $exe = $exe.Trim()
            $ok = & $exe -c "import sys; print(1 if sys.version_info >= (3, 10) else 0)" 2>$null
            if ($ok -eq "1") { return $exe }
        }
    }
    $globs = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python3*\python.exe"),
        (Join-Path $env:ProgramFiles "Python3*\python.exe")
    )
    foreach ($pattern in $globs) {
        foreach ($file in (Get-ChildItem -Path $pattern -ErrorAction SilentlyContinue | Sort-Object FullName -Descending)) {
            $ok = & $file.FullName -c "import sys; print(1 if sys.version_info >= (3, 10) else 0)" 2>$null
            if ($ok -eq "1") { return $file.FullName }
        }
    }
    return $null
}

function Refresh-Path {
    $machine = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [Environment]::GetEnvironmentVariable("Path", "User")
    $extra = @((Join-Path $env:APPDATA "npm"), (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312"), (Join-Path $env:LOCALAPPDATA "Programs\Python\Python313"))
    $env:Path = (@($machine, $user) + $extra) -join ";"
}

function Ensure-Python {
    $python = Find-PythonExe
    if ($python) { return $python }
    Write-Step "Python 3.10+ is missing. Installing it with winget..."
    $winget = Get-Command "winget" -ErrorAction SilentlyContinue
    if (-not $winget) {
        throw "Python 3.10+ is required. Install it from https://www.python.org/downloads/ and run the command again."
    }
    & winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements --silent
    Refresh-Path
    $python = Find-PythonExe
    if (-not $python) {
        throw "Python installed but could not be found. Close this window, open a new PowerShell, and run the command again."
    }
    return $python
}

function Install-YapFiles {
    if (-not $InstallDir) { $InstallDir = Join-Path $env:LOCALAPPDATA "Yap\app" }
    if ($DryRun) {
        Write-Step "[dry-run] Would download $RepoZipUrl (or GitHub $Repo @ $Ref) into $InstallDir"
        return $InstallDir
    }
    $zipUrl = if ($RepoZipUrl) { $RepoZipUrl } else { "https://github.com/$Repo/archive/refs/heads/$Ref.zip" }
    $tmpRoot = Join-Path $env:TEMP ("yap-download-" + [guid]::NewGuid().ToString("N"))
    $zipPath = Join-Path $tmpRoot "yap.zip"
    New-Item -ItemType Directory -Path $tmpRoot -Force | Out-Null
    try {
        Write-Step "Downloading Yap..."
        try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}
        Invoke-WebRequest -Uri $zipUrl -OutFile $zipPath -UseBasicParsing
        Expand-Archive -Path $zipPath -DestinationPath $tmpRoot -Force
        $src = Get-ChildItem -Path $tmpRoot -Directory | Where-Object { Test-Path (Join-Path $_.FullName "scripts\yap_tui.py") } | Select-Object -First 1
        if (-not $src) { throw "The Yap download did not contain scripts/yap_tui.py." }
        if (Test-Path $InstallDir) { Remove-Item -Path $InstallDir -Recurse -Force }
        $parent = Split-Path -Parent $InstallDir
        if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
        Copy-Item -Path $src.FullName -Destination $InstallDir -Recurse -Force
    }
    finally {
        Remove-Item -Path $tmpRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
    return $InstallDir
}

function Register-YapCommand {
    $binDir = Join-Path $env:LOCALAPPDATA "Yap\bin"
    $cmdPath = Join-Path $binDir "yap.cmd"
    if ($DryRun) {
        Write-Step "[dry-run] Would create $cmdPath and add $binDir to your user PATH"
        return
    }
    New-Item -ItemType Directory -Path $binDir -Force | Out-Null
    $body = "@echo off`r`npowershell.exe -NoProfile -ExecutionPolicy Bypass -File `"%~dp0..\app\yap.ps1`" %*`r`n"
    [IO.File]::WriteAllText($cmdPath, $body)
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not $userPath) { $userPath = "" }
    $parts = $userPath.Split(";") | Where-Object { $_ -and ($_ -ne $binDir) }
    if (-not ($userPath.Split(";") -contains $binDir)) {
        $newPath = (@($parts) + $binDir) -join ";"
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
    }
}

try {
    if (-not $DryRun -and -not $NoElevate -and -not (Test-IsAdmin)) {
        Write-Host ""
        Write-Host "  Yap needs Administrator rights once to install tools." -ForegroundColor Yellow
        Write-Host "  Click Yes on the Windows prompt that opens next." -ForegroundColor Yellow
        if ($PSCommandPath) {
            $launch = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
        }
        else {
            $launch = "-NoProfile -ExecutionPolicy Bypass -Command `"irm '$BootstrapUrl' | iex`""
        }
        Start-Process -FilePath "powershell.exe" -Verb RunAs -ArgumentList $launch | Out-Null
        exit 0
    }

    Write-Host ""
    Write-Host "  YAP  -  one command, then just yap." -ForegroundColor DarkYellow
    $python = Ensure-Python
    $appDir = Install-YapFiles
    Register-YapCommand

    if ($DryRun) {
        Write-Step "[dry-run] Python: $python"
        Write-Step "[dry-run] Yap files: $appDir"
        Write-Step "[dry-run] Done. No files were changed."
        exit 0
    }

    Write-Step "Opening the setup menu..."
    $tui = Join-Path $appDir "scripts\yap_tui.py"
    & $python $tui
    $code = $LASTEXITCODE
    if ($code -ne 0) {
        Write-Host ""
        Write-Host "  Yap exited with code $code." -ForegroundColor Red
        Write-Host "  Run the command again, or type: yap" -ForegroundColor Yellow
        if (-not $NoPause) { Read-Host "Press Enter to close" | Out-Null }
    }
    exit $code
}
catch {
    Write-Host ""
    Write-Host ("  Yap could not finish: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "  Fix the problem above and run the command again." -ForegroundColor Yellow
    if (-not $NoPause -and -not $DryRun) { Read-Host "Press Enter to close" | Out-Null }
    exit 1
}
