#!/usr/bin/env pwsh
# SSH Tunnel to VPS Staging Environment
# Forwards MongoDB (27017) and Qdrant (6333) to localhost

# Load configuration from .env file
$envFile = Join-Path $PSScriptRoot ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "ERROR: .env file not found!" -ForegroundColor Red
    Write-Host "Please copy .env.example to .env and configure it" -ForegroundColor Yellow
    exit 1
}

# Parse .env file
$config = @{}
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]*?)\s*=\s*(.+?)\s*$') {
        $config[$matches[1]] = $matches[2]
    }
}

$VPS_IP = $config["VPS_IP"]
$VPS_USER = $config["VPS_USER"]
$MONGODB_PORT = 27017
$QDRANT_PORT = 6333

# Validate configuration
if ([string]::IsNullOrWhiteSpace($VPS_IP) -or $VPS_IP -eq "your_vps_ip_address") {
    Write-Host "ERROR: VPS_IP not configured in .env!" -ForegroundColor Red
    Write-Host "Please set VPS_IP in .env file" -ForegroundColor Yellow
    exit 1
}

if ([string]::IsNullOrWhiteSpace($VPS_USER)) {
    Write-Host "ERROR: VPS_USER not configured in .env!" -ForegroundColor Red
    Write-Host "Please set VPS_USER in .env file" -ForegroundColor Yellow
    exit 1
}

Write-Host "================================" -ForegroundColor Cyan
Write-Host "SSH Tunnel to VPS Staging" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Connecting to: $VPS_USER@$VPS_IP" -ForegroundColor Yellow
Write-Host "Forwarding ports:" -ForegroundColor Yellow
Write-Host "  - MongoDB: localhost:$MONGODB_PORT -> VPS:$MONGODB_PORT" -ForegroundColor Green
Write-Host "  - Qdrant:  localhost:$QDRANT_PORT -> VPS:$QDRANT_PORT" -ForegroundColor Green
Write-Host ""
Write-Host "Keep this window open while using the MCP server!" -ForegroundColor Yellow
Write-Host "Press Ctrl+C to disconnect" -ForegroundColor Yellow
Write-Host ""

# Start SSH tunnel with keepalive
# -L local_port:localhost:remote_port (forward ports)
# -N (no remote commands, just forwarding)
# -o ServerAliveInterval=60 (send keepalive every 60s)
# -o ServerAliveCountMax=3 (disconnect after 3 failed keepalives)

ssh -L ${MONGODB_PORT}:localhost:${MONGODB_PORT} `
    -L ${QDRANT_PORT}:localhost:${QDRANT_PORT} `
    -o ServerAliveInterval=60 `
    -o ServerAliveCountMax=3 `
    -N `
    ${VPS_USER}@${VPS_IP}

Write-Host ""
Write-Host "Tunnel disconnected!" -ForegroundColor Red
