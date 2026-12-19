param(
    [string]$ProfileRoot,
    [switch]$DryRun,
    [switch]$Json
)

$RootDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ArgsList = @("$RootDir\scripts\install_core.py", "--uninstall")
if ($ProfileRoot) { $ArgsList += @("--profile-root", $ProfileRoot) }
if ($DryRun) { $ArgsList += "--dry-run" }
if ($Json) { $ArgsList += "--json" }
python @ArgsList
exit $LASTEXITCODE
