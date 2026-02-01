#!/usr/bin/env pwsh
# Wrapper script for MCP - Starts tunnel and MCP server
# This ensures the SSH tunnel is always running when MCP server needs it
# NOTE: All output goes to stderr to avoid corrupting the JSON-RPC protocol

param(
    [switch]$NoTunnel  # Set this to skip tunnel (for local mode)
)

$ErrorActionPreference = "Stop"

# Helper function to write to stderr (not stdout)
function Write-Stderr {
    param([string]$Message, [string]$Color = "White")
    [Console]::Error.WriteLine($Message)
}

# Load .env configuration
$envFile = Join-Path $PSScriptRoot ".env"
if (Test-Path $envFile) {
    $config = @{}
    Get-Content $envFile | ForEach-Object {
        if ($_ -match '^\s*([^#][^=]*?)\s*=\s*(.+?)\s*$') {
            $config[$matches[1]] = $matches[2]
        }
    }
    
    $VPS_IP = $config["VPS_IP"]
    $VPS_USER = $config["VPS_USER"]
}

# Function to check if tunnel is already running
function Test-TunnelRunning {
    $tcpClient = New-Object System.Net.Sockets.TcpClient
    try {
        $tcpClient.Connect("localhost", 27019)  # Staging uses port 27019
        $tcpClient.Close()
        return $true
    }
    catch {
        return $false
    }
}

# Start SSH tunnel in background if needed and not already running
if (-not $NoTunnel) {
    if (Test-TunnelRunning) {
        Write-Stderr "SSH tunnel already running"
    }
    else {
        Write-Stderr "Starting SSH tunnel to $VPS_USER@$VPS_IP..."
        
        # Start tunnel in a new window (Windows)
        Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot'; .\tunnel-vps-autoreconnect.ps1" -WindowStyle Minimized
        
        # Wait for tunnel to establish
        Write-Stderr "Waiting for tunnel to connect..."
        $attempts = 0
        while (-not (Test-TunnelRunning) -and $attempts -lt 30) {
            Start-Sleep -Seconds 1
            $attempts++
        }
        
        if (Test-TunnelRunning) {
            Write-Stderr "SSH tunnel connected!"
        }
        else {
            Write-Stderr "Warning: Tunnel may not be ready. Check the tunnel window."
        }
    }
}

# Now run the MCP server (this will output JSON to stdout)
Write-Stderr "Starting MCP server..."
& "$PSScriptRoot\venv\Scripts\python.exe" "$PSScriptRoot\src\main.py"
