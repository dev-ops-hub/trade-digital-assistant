# Stop and remove the Trade Digital Assistant container. Never touches .\db.
# Usage: scripts\stop_windows.ps1
$Name = 'trade-digital-assistant'

docker info *> $null
if ($LASTEXITCODE -ne 0) {
    [Console]::Error.WriteLine('error: Docker is not available (is it installed and is the daemon running?)')
    exit 1
}

$Existing = docker ps -a -q -f "name=^$Name$"
if ($Existing) {
    docker stop $Name *> $null
    docker rm $Name *> $null
    Write-Output "$Name stopped and removed"
} else {
    Write-Output "$Name is not running"
}
exit 0
