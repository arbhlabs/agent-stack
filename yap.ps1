param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Rest
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$YapPy = Join-Path $ScriptDir "scripts\yap.py"

$Python = $null
foreach ($candidate in @("python", "python3")) {
    $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($cmd) {
        $ok = & $cmd.Source -c "import sys; print(1 if sys.version_info >= (3, 10) else 0)" 2>$null
        if ($ok -eq "1") { $Python = $cmd.Source; break }
    }
}
if (-not $Python) {
    Write-Host "Python 3.10 or newer is required. Re-run the one-line install from the README." -ForegroundColor Red
    exit 1
}

& $Python $YapPy @Rest
exit $LASTEXITCODE
