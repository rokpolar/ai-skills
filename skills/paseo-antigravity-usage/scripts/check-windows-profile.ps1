# Read-only validation of the Windows Paseo Antigravity account paths.
[CmdletBinding()]
param(
    [string]$ConfigPath = (Join-Path $env:USERPROFILE '.paseo\config.json'),
    [string]$SecondaryProviderId = ''
)
$ErrorActionPreference = 'Stop'

function Get-CanonicalPath([string]$Value, [string]$Name) {
    if ([string]::IsNullOrWhiteSpace($Value) -or
        $Value -notmatch '^(?:[A-Za-z]:[\\/]|\\\\[^\\/]+[\\/][^\\/]+)') {
        throw "$Name must be an absolute Windows path."
    }
    return [IO.Path]::GetFullPath($Value).TrimEnd([char[]]@('\', '/'))
}

function Get-ProfilePaths($Provider, [string]$Name) {
    if (!$Provider -or !$Provider.env) { throw "$Name has no explicit environment." }
    $e = $Provider.env
    $profileHome = Get-CanonicalPath $e.HOME "$Name HOME"
    $user = Get-CanonicalPath $e.USERPROFILE "$Name USERPROFILE"
    $gemini = Get-CanonicalPath $e.GEMINI_HOME "$Name GEMINI_HOME"
    $expected = Get-CanonicalPath (Join-Path $user '.gemini') "$Name expected .gemini"
    if ($profileHome -ine $user -or $gemini -ine $expected) {
        throw "$Name path mismatch: HOME and USERPROFILE must match; GEMINI_HOME must be USERPROFILE\.gemini. Plain login may ignore GEMINI_HOME."
    }
    if ($e.AGY_CLI_FORCE_FILE_TOKEN_STORAGE -cne 'true') {
        throw "$Name must explicitly request file token storage."
    }
    $data = Join-Path $gemini 'antigravity-cli'
    foreach ($p in @($profileHome, $gemini, $data)) {
        if (Test-Path -LiteralPath $p) {
            $item = Get-Item -LiteralPath $p -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw "$Name has a junction or symlink at $p; inspect it before proceeding."
            }
        }
    }
    [pscustomobject]@{
        Name = $Name
        Home = $profileHome
        GeminiHome = $gemini
        TokenFilePresent = (Test-Path -LiteralPath (Join-Path $data 'antigravity-oauth-token') -PathType Leaf)
    }
}

$config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json
$providers = $config.agents.providers
if (!$providers) { throw 'No configured providers.' }
if (!$SecondaryProviderId) {
    $matches = @($providers.PSObject.Properties | Where-Object {
        $_.Name -in @('agy2-isolated', 'paseo-agy-acp-2') -or $_.Value.label -eq 'agy 2'
    })
    if ($matches.Count -ne 1) { throw 'Specify an unambiguous -SecondaryProviderId.' }
    $SecondaryProviderId = $matches[0].Name
}
$primary = Get-ProfilePaths $providers.antigravity 'antigravity'
$second = Get-ProfilePaths $providers.PSObject.Properties[$SecondaryProviderId].Value $SecondaryProviderId
if ($primary.Home -ieq $second.Home -or $primary.GeminiHome -ieq $second.GeminiHome) {
    throw 'The two profiles resolve to the same path.'
}
$primary, $second | Format-Table Name, Home, GeminiHome, TokenFilePresent -AutoSize
Write-Output 'Paths are distinct and aligned. File presence is not proof of authentication; verify both login identities, ACP session creation and Usage separately.'
