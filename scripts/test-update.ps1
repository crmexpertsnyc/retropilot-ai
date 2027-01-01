# Presses "Update now" in an installed older version and waits until the newest release answers. For a Windows machine of the CI.
#   powershell -ExecutionPolicy Bypass -File scripts\test-update.ps1 -From v0.38.0 [-Overlay]
# -Overlay: the older version gets this copy's updater first, so that the updater of this copy is the one tested.
param([string]$From = 'v0.38.0', [switch]$Overlay, [int]$Minutes = 8)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$here = Split-Path -Parent $PSScriptRoot
$dir = Join-Path $env:LOCALAPPDATA 'C64Console'
if (Test-Path $dir) { throw "$dir is there already: this test is for an empty machine." }
$repo = 'crmexpertsnyc/retropilot-ai'
$zip = Join-Path $env:TEMP 'old.zip'
Invoke-WebRequest -UseBasicParsing "https://github.com/$repo/releases/download/$From/c64-ai-console-$From.zip" -OutFile $zip
$tmp = Join-Path $env:TEMP 'old'
Expand-Archive $zip $tmp
Move-Item (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName $dir
if ($Overlay) {
    Copy-Item -Force (Join-Path $here 'scripts\*.ps1') (Join-Path $dir 'scripts')
    Copy-Item (Join-Path $here 'scripts\update.ps1') (Join-Path $dir 'scripts\test-failure.ps1')     # the release brings its own update.ps1
    foreach ($f in 'services\app_update.py', 'api\updates_api.py') { Copy-Item -Force (Join-Path $here "backend\app\$f") (Join-Path $dir "backend\app\$f") }
}
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $dir 'scripts\install.ps1') -NoAutostart -NoBrowser
if ($LASTEXITCODE -ne 0) { throw 'The older version did not install.' }
$at = 'http://localhost:8064/api/system/update'
$head = @{ 'X-Requested-With' = 'fetch' }
$st = Invoke-RestMethod -UseBasicParsing -Method Post "$at/check" -Headers $head
Write-Host ($st | ConvertTo-Json -Depth 4)
$began = Get-Date
Write-Host (Invoke-RestMethod -UseBasicParsing -Method Post "$at/apply" -Headers $head | ConvertTo-Json)
$now = $null
while (((Get-Date) - $began).TotalMinutes -lt $Minutes) {
    Start-Sleep -Seconds 3
    try { $now = Invoke-RestMethod -UseBasicParsing $at -TimeoutSec 5 } catch { continue }
    if ("v$($now.version)" -eq $st.latest) { break }
}
Write-Host "after $([int]((Get-Date) - $began).TotalSeconds) s: version $($now.version), wanted $($st.latest)"
foreach ($l in 'update.log', 'console.log', 'console.old.log') { Write-Host "---- $l"; Get-Content (Join-Path $dir "backend\data\logs\$l") -Tail 40 -ErrorAction SilentlyContinue }
if ("v$($now.version)" -ne $st.latest) { throw 'The update did not arrive.' }
if ($Overlay) {
    $log = Join-Path $dir 'backend\data\logs\update.log'
    foreach ($n in 1..30) { if (Select-String -Path $log -Pattern 'update finished' -Quiet) { break }; Start-Sleep -Seconds 2 }
    if (-not (Select-String -Path $log -Pattern 'update finished' -Quiet)) { throw 'The script did not see the new version answer.' }
    # an update that can't work has to say so, and the console has to go on
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $dir 'scripts\test-failure.ps1') -Repo 'crmexpertsnyc/there-is-no-such-project'
    if (-not (Select-String -Path $log -Pattern 'FAILED: ' -Quiet)) { throw 'A failed update did not say so.' }
    if (-not (Invoke-RestMethod -UseBasicParsing 'http://localhost:8064/api/health').ok) { throw 'The console is gone.' }
    Write-Host 'A failed update says so, and the console goes on.'
}
exit 0                                          # not the code of the failure that was wanted
