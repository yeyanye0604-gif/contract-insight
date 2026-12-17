param()

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$projectRoot = Get-LocalProjectRoot
$localRoot = Join-Path $projectRoot '.local'
$mysqlRoot = Join-Path $localRoot 'mysql'

# 1. Web application
Stop-LocalPortOwner -Port 8000 -Label 'Contract Insight'

# 2. Optional local Ollama
if (Test-Path -LiteralPath (Join-Path $localRoot 'ollama\ollama.exe')) {
    Stop-LocalPortOwner -Port 11434 -Label 'Ollama'
}

# 3. Local MySQL (graceful shutdown first)
if (Test-LocalPort -Port 3306) {
    $credentialsPath = Join-Path $mysqlRoot 'credentials.json'
    $mysqladmin = Join-Path $mysqlRoot 'server\bin\mysqladmin.exe'
    $stopped = $false
    if ((Test-Path -LiteralPath $credentialsPath) -and (Test-Path -LiteralPath $mysqladmin)) {
        try {
            $credentials = Get-Content -LiteralPath $credentialsPath -Raw | ConvertFrom-Json
            $env:MYSQL_PWD = $credentials.root_password
            $adminOut = Join-Path $localRoot 'logs\mysqladmin-shutdown.out.log'
            $adminErr = Join-Path $localRoot 'logs\mysqladmin-shutdown.err.log'
            $proc = Start-Process -FilePath $mysqladmin -ArgumentList @('-h', '127.0.0.1', '-P', '3306', '-u', 'root', 'shutdown') `
                -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput $adminOut -RedirectStandardError $adminErr
            Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
            if ($proc.ExitCode -eq 0) {
                $deadline = (Get-Date).AddSeconds(20)
                while ((Get-Date) -lt $deadline) {
                    if (-not (Test-LocalPort -Port 3306)) { $stopped = $true; break }
                    Start-Sleep -Milliseconds 300
                }
            }
        } catch {
            Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue
        }
    }
    if (-not $stopped) {
        $ownerPid = Get-LocalPortOwner -Port 3306
        if ($ownerPid) {
            $proc = Get-Process -Id $ownerPid -ErrorAction SilentlyContinue
            $expected = Join-Path $mysqlRoot 'server\bin\mysqld.exe'
            if ($proc -and $proc.Path -and ((Resolve-Path -LiteralPath $proc.Path).Path -ieq (Resolve-Path -LiteralPath $expected).Path)) {
                Write-Host "Stopping local MySQL (pid $ownerPid)..."
                Stop-Process -Id $ownerPid -Force -ErrorAction SilentlyContinue
            } elseif ($proc) {
                Write-Host "Port 3306 is owned by another MySQL instance ($($proc.Path)); leaving it running."
            }
        }
    } else {
        Write-Host 'Local MySQL stopped.'
    }
} else {
    Write-Host 'MySQL is not running.'
}

Write-Host 'Local services are stopped.'
exit 0
