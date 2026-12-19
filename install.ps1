param(
    [switch]$DryRun,
    [string]$HomeDir,
    [string]$ProfileRoot,
    [ValidateSet("obsidian", "markdown", "none")]
    [string]$Brain = "markdown",
    [string]$Clients = "auto",
    [string]$PrivateSkills,
    [switch]$NoHooks,
    [switch]$Uninstall,
    [string]$Rollback,
    [switch]$Json
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ArgsList = @("$ScriptDir\scripts\install_core.py")

if ($DryRun) { $ArgsList += "--dry-run" }
if ($HomeDir) { $ArgsList += @("--home", $HomeDir) }
if ($ProfileRoot) { $ArgsList += @("--profile-root", $ProfileRoot) }
if ($Brain) { $ArgsList += @("--brain", $Brain) }
if ($Clients) { $ArgsList += @("--clients", $Clients) }
if ($PrivateSkills) { $ArgsList += @("--private-skills", $PrivateSkills) }
if ($NoHooks) { $ArgsList += "--no-hooks" }
if ($Uninstall) { $ArgsList += "--uninstall" }
if ($Rollback) { $ArgsList += @("--rollback", $Rollback) }
if ($Json) { $ArgsList += "--json" }

python @ArgsList
exit $LASTEXITCODE
