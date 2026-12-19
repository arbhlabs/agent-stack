param(
    [string]$ProfileRoot,
    [switch]$Json
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ArgsList = @("$ScriptDir\doctor.py")
if ($ProfileRoot) { $ArgsList += @("--profile-root", $ProfileRoot) }
if ($Json) { $ArgsList += "--json" }
python @ArgsList
exit $LASTEXITCODE
