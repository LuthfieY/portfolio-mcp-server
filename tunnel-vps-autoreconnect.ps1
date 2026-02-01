#!/usr/bin/env pwsh
# Auto-reconnecting SSH Tunnel to VPS (for Staging)
# Uses HOST PROXY BINDINGS (Safer/Stable IPs)
# AUTOMATICALLY KILLS ZOMBIE PROCESSES on startup & CLEANUP on exit

# Load configuration from .env file
$envFile = Join-Path $PSScriptRoot ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "ERROR: .env file not found!" -ForegroundColor Red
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

# Local ports
$LOCAL_MONGODB_PORT = 27019
$LOCAL_QDRANT_PORT = 6335

# Remote Targets
$MONGO_TARGET_HOST = "127.0.0.1"
$MONGO_TARGET_PORT = 27018

$QDRANT_TARGET_HOST = "127.0.0.1"
$QDRANT_TARGET_PORT = 6333

if ([string]::IsNullOrWhiteSpace($VPS_IP)) {
    Write-Host "ERROR: VPS_IP not configured!" -ForegroundColor Red
    exit 1
}

# ==========================================
# ZOMBIE KILLER LOGIC (Startup)
# ==========================================
function Kill-Port-Holder {
    param([int]$Port)
    $connection = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
    if ($connection) {
        $pid_to_kill = $connection.OwningProcess
        try {
            $process = Get-Process -Id $pid_to_kill -ErrorAction Stop
            Write-Host "Port $Port is in use by Process ID $pid_to_kill ($($process.ProcessName)). Killing it..." -ForegroundColor Yellow
            Stop-Process -Id $pid_to_kill -Force
            Write-Host "Process killed. Port $Port is free." -ForegroundColor Green
        } catch {
            Write-Host "could not kill process $pid_to_kill." -ForegroundColor Red
        }
    }
}

Write-Host "Checking for zombie processes..." -ForegroundColor Cyan
Kill-Port-Holder -Port $LOCAL_MONGODB_PORT
Kill-Port-Holder -Port $LOCAL_QDRANT_PORT


Write-Host "================================" -ForegroundColor Cyan
Write-Host "Auto-Reconnecting SSH Tunnel (Staging)" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop (Clean shutdown enabled)" -ForegroundColor Yellow
Write-Host ""

$global:sshProcess = $null

# Ensure cleanup on Ctrl+C or Exit
try {
    $attempt = 0
    while ($true) {
        try {
            $attempt++
            Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Attempt #$attempt - Connecting to $VPS_USER@$VPS_IP..." -ForegroundColor Cyan
            Write-Host "Tunneling: MongoDB (${LOCAL_MONGODB_PORT}) -> ${MONGO_TARGET_HOST}:${MONGO_TARGET_PORT}, Qdrant (${LOCAL_QDRANT_PORT}) -> ${QDRANT_TARGET_HOST}:${QDRANT_TARGET_PORT}" -ForegroundColor Green

            # Start SSH tunnel using Start-Process to get a handle on it
            # We use -PassThru to get the process object
            $global:sshProcess = Start-Process ssh -ArgumentList @(
                "-o", "BatchMode=yes",
                "-o", "StrictHostKeyChecking=no",
                "-L", "${LOCAL_MONGODB_PORT}:${MONGO_TARGET_HOST}:${MONGO_TARGET_PORT}",
                "-L", "${LOCAL_QDRANT_PORT}:${QDRANT_TARGET_HOST}:${QDRANT_TARGET_PORT}",
                "-o", "ServerAliveInterval=60",
                "-o", "ServerAliveCountMax=3",
                "-o", "ConnectTimeout=15",
                "-N",
                "${VPS_USER}@${VPS_IP}"
            ) -PassThru -NoNewWindow
            
            # Wait for it to exit (blocking)
            Wait-Process -Id $global:sshProcess.Id
            
            # If we get here, SSH exited
            $exitCode = $global:sshProcess.ExitCode
            
            if ($exitCode -eq 0) {
                 Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Tunnel disconnected gracefully." -ForegroundColor Yellow
            } else {
                 Write-Host "[$(Get-Date -Format 'HH:mm:ss')] Tunnel disconnected (Code: $exitCode). Reconnecting..." -ForegroundColor Red
            }
        }
        catch {
            Write-Host "Error in tunnel loop: $_" -ForegroundColor Red
        }
        
        Start-Sleep -Seconds 5
    }
}
finally {
    # CLEANUP BLOCK - Runs on Ctrl+C or Script Exit
    Write-Host "`nShutting down tunnel..." -ForegroundColor Yellow
    if ($global:sshProcess -and -not $global:sshProcess.HasExited) {
        Stop-Process -Id $global:sshProcess.Id -Force -ErrorAction SilentlyContinue
        Write-Host "SSH Process killed." -ForegroundColor Green
    }
}
