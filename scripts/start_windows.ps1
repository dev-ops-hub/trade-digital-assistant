# Build (if needed) and start the Trade Digital Assistant container.
# Usage: scripts\start_windows.ps1 [-Build]
param([switch]$Build)

$Name = 'trade-digital-assistant'
$Url = 'http://localhost:8000'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path

if (-not (Test-Path (Join-Path $Root '.env'))) {
    [Console]::Error.WriteLine("error: $Root\.env not found; create it (see idea.md section 5) and re-run")
    exit 1
}
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    [Console]::Error.WriteLine('error: Docker is not available (is it installed and is the daemon running?)')
    exit 1
}

# Create the bind-mount source up front; never let Docker create it.
New-Item -ItemType Directory -Force -Path (Join-Path $Root 'db') | Out-Null

docker image inspect $Name *> $null
$ImageExists = ($LASTEXITCODE -eq 0)
if ($Build -or -not $ImageExists) {
    docker build -t $Name $Root
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

$Running = docker ps -q -f "name=^$Name$"
if (-not $Build -and $Running) {
    Write-Output "$Name is already running"
    Write-Output $Url
    exit 0
}

# Replace any running (after -Build) or stopped container.
$Existing = docker ps -a -q -f "name=^$Name$"
if ($Existing) {
    docker stop $Name *> $null
    docker rm $Name *> $null
    if ($LASTEXITCODE -ne 0) {
        [Console]::Error.WriteLine("error: could not remove the existing $Name container")
        exit 1
    }
}

docker run -d --name $Name -p 8000:8000 -v "$Root\db:/app/db" --env-file (Join-Path $Root '.env') $Name | Out-Null
if ($LASTEXITCODE -ne 0) {
    docker rm $Name *> $null
    [Console]::Error.WriteLine('error: failed to start the container (is port 8000 in use?)')
    exit 1
}

Write-Output $Url
