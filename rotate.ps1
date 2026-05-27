param(
    [string]$DopplerProject = "motto-social",
    [string]$DopplerConfig = "prd",
    [string]$NorthflankProjectId = "motto-agents",
    [string]$ServiceId = "linkedin-recruiter-mcp"
)

$ErrorActionPreference = "Stop"

$token = doppler secrets get LINKEDIN_ACCESS_TOKEN --project $DopplerProject --config $DopplerConfig --plain --raw
$urn = doppler secrets get LINKEDIN_PERSON_URN --project $DopplerProject --config $DopplerConfig --plain --raw

if (-not $token) { throw "Missing LINKEDIN_ACCESS_TOKEN from Doppler." }
if (-not $urn) { throw "Missing LINKEDIN_PERSON_URN from Doppler." }

$runtimeRaw = northflank get service runtime-environment --projectId $NorthflankProjectId --serviceId $ServiceId --output json
$runtime = $runtimeRaw | ConvertFrom-Json

if (-not $runtime.runtimeEnvironment) {
    $runtime | Add-Member -MemberType NoteProperty -Name runtimeEnvironment -Value ([pscustomobject]@{})
}
if (-not $runtime.runtimeFiles) {
    $runtime | Add-Member -MemberType NoteProperty -Name runtimeFiles -Value ([pscustomobject]@{})
}

$runtime.runtimeEnvironment.LINKEDIN_ACCESS_TOKEN = $token.Trim()
$runtime.runtimeEnvironment.LINKEDIN_PERSON_URN = $urn.Trim()
if (-not $runtime.runtimeEnvironment.MCP_TRANSPORT) { $runtime.runtimeEnvironment.MCP_TRANSPORT = "streamable-http" }
if (-not $runtime.runtimeEnvironment.PORT) { $runtime.runtimeEnvironment.PORT = "8080" }

$payload = @{
    runtimeEnvironment = $runtime.runtimeEnvironment
    runtimeFiles       = $runtime.runtimeFiles
}

$tmpFile = [System.IO.Path]::GetTempFileName()
try {
    $payload | ConvertTo-Json -Depth 30 | Set-Content -Path $tmpFile -Encoding UTF8
    northflank update service runtime-environment --projectId $NorthflankProjectId --serviceId $ServiceId --file $tmpFile --output json | Out-Null
}
finally {
    Remove-Item -LiteralPath $tmpFile -ErrorAction SilentlyContinue
}

Write-Output "Rotation sync completed for $ServiceId in $NorthflankProjectId using Doppler $DopplerProject/$DopplerConfig."
