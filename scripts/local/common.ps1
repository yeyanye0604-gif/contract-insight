# Shared helpers for the Windows local deployment scripts.

$ErrorActionPreference = 'Stop'

function Get-LocalProjectRoot {
    return (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
}

function Get-DotEnvMap {
    param([string]$Path)
    $map = @{}
    if (-not (Test-Path -LiteralPath $Path)) { return $map }
    foreach ($line in Get-Content -LiteralPath $Path -Encoding UTF8) {
        if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') {
            $key = $matches[1]
            $value = $matches[2].Trim()
            if (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'"))) {
                $value = $value.Substring(1, $value.Length - 2)
            }
            $map[$key] = $value
        }
    }
    return $map
}

function Test-LocalPort {
    param([int]$Port, [int]$TimeoutMs = 400)
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $async = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
        if (-not $async.AsyncWaitHandle.WaitOne($TimeoutMs)) { return $false }
        $client.EndConnect($async)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

function Wait-LocalPort {
    param([int]$Port, [int]$TimeoutSeconds = 30)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-LocalPort -Port $Port) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Get-LocalPortOwner {
    param([int]$Port)
    try {
        $connection = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop | Select-Object -First 1
        if ($connection) { return [int]$connection.OwningProcess }
    } catch {
        # Fall through to netstat.
    }
    $line = netstat -ano -p tcp | Select-String -Pattern "127\.0\.0\.1:$Port\s+.*LISTENING\s+(\d+)" | Select-Object -First 1
    if ($line -and $line.Matches.Count -gt 0) { return [int]$line.Matches[0].Groups[1].Value }
    return $null
}

function Stop-LocalPortOwner {
    param([int]$Port, [string]$Label = 'service')
    $ownerPid = Get-LocalPortOwner -Port $Port
    if ($ownerPid) {
        try {
            $process = Get-Process -Id $ownerPid -ErrorAction Stop
            Write-Host "Stopping $Label (pid $ownerPid)..."
            Stop-Process -Id $ownerPid -Force -ErrorAction Stop
            Start-Sleep -Milliseconds 500
        } catch {
            Write-Host "Could not stop $Label (pid $ownerPid): $($_.Exception.Message)"
        }
    } else {
        Write-Host "$Label is not running."
    }
}

function Show-LocalMessage {
    param([string]$Text, [string]$Title = 'Contract Insight', [string]$Kind = 'Info')
    try {
        Add-Type -AssemblyName PresentationFramework
        $icon = [System.Windows.MessageBoxImage]::Information
        if ($Kind -eq 'Error') { $icon = [System.Windows.MessageBoxImage]::Error }
        [System.Windows.MessageBox]::Show($Text, $Title, [System.Windows.MessageBoxButton]::OK, $icon) | Out-Null
    } catch {
        Write-Host $Text
    }
}
