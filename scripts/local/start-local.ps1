param(
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$projectRoot = Get-LocalProjectRoot
$localRoot = Join-Path $projectRoot '.local'
$logRoot = Join-Path $localRoot 'logs'
$envPath = Join-Path $projectRoot '.env'
$url = 'http://127.0.0.1:8000'

try {
    if (-not (Test-Path -LiteralPath $envPath)) {
        throw ".env was not found. Copy .env.local.example or .env.docker.example to .env and fill in the settings."
    }
    New-Item -ItemType Directory -Path $logRoot -Force | Out-Null
    $runtimeTemp = Join-Path $localRoot 'tmp'
    New-Item -ItemType Directory -Path $runtimeTemp -Force | Out-Null
    $env:TEMP = $runtimeTemp
    $env:TMP = $runtimeTemp
    $env:PYTHONUNBUFFERED = '1'
    $envMap = Get-DotEnvMap -Path $envPath

    # 1. Local MySQL
    $mysqlRoot = Join-Path $localRoot 'mysql'
    $mysqld = Join-Path $mysqlRoot 'server\bin\mysqld.exe'
    $usesLocalMysql = ($envMap.ContainsKey('DATABASE_URL') -and $envMap['DATABASE_URL'] -match '@(127\.0\.0\.1|localhost):3306/')
    if ($usesLocalMysql -and (Test-Path -LiteralPath $mysqld)) {
        if (-not (Test-LocalPort -Port 3306)) {
            $ini = Join-Path $mysqlRoot 'my.ini'
            Write-Host 'Starting local MySQL...'
            Start-Process -FilePath $mysqld -ArgumentList "`"--defaults-file=$ini`"" -WorkingDirectory $mysqlRoot -WindowStyle Hidden | Out-Null
            if (-not (Wait-LocalPort -Port 3306 -TimeoutSeconds 45)) {
                throw 'MySQL did not become ready within 45 seconds. Check .local\mysql\logs\mysql-error.log.'
            }
        }
        Write-Host 'MySQL is ready on 127.0.0.1:3306.'
    } elseif ($usesLocalMysql) {
        Write-Host 'Local MySQL directory not found; expecting an external MySQL on 127.0.0.1:3306.'
    }

    # 2. Optional local Ollama when configured
    $ollamaRoot = Join-Path $localRoot 'ollama'
    $ollamaExe = Join-Path $ollamaRoot 'ollama.exe'
    $usesLocalLlm = ($envMap.ContainsKey('LLM_PROVIDER') -and $envMap['LLM_PROVIDER'] -eq 'openai' -and
                     $envMap.ContainsKey('LLM_BASE_URL') -and $envMap['LLM_BASE_URL'] -match '^http://(127\.0\.0\.1|localhost):11434')
    if ($usesLocalLlm -and (Test-Path -LiteralPath $ollamaExe)) {
        if (-not (Test-LocalPort -Port 11434)) {
            Write-Host 'Starting local Ollama...'
            $env:OLLAMA_HOST = '127.0.0.1:11434'
            $env:OLLAMA_MODELS = Join-Path $ollamaRoot 'models'
            Start-Process -FilePath $ollamaExe -ArgumentList 'serve' -WorkingDirectory $ollamaRoot -WindowStyle Hidden `
                -RedirectStandardOutput (Join-Path $logRoot 'ollama.out.log') `
                -RedirectStandardError (Join-Path $logRoot 'ollama.err.log') | Out-Null
            if (-not (Wait-LocalPort -Port 11434 -TimeoutSeconds 40)) {
                throw 'Ollama did not become ready within 40 seconds. Check .local\logs\ollama.err.log.'
            }
        }
        Write-Host 'Ollama is ready on 127.0.0.1:11434.'
    } elseif ($usesLocalLlm) {
        Write-Host 'Ollama is configured but .local\ollama\ollama.exe was not found.'
    }

    # 3. FastAPI web application
    if (Test-LocalPort -Port 8000) {
        Write-Host 'Port 8000 is already in use.'
        try {
            $health = Invoke-WebRequest -Uri "$url/api/health" -UseBasicParsing -TimeoutSec 3
            if ($health.StatusCode -ne 200) { throw 'Health check failed.' }
            Write-Host 'Contract Insight is already running.'
        } catch {
            throw 'Port 8000 is occupied by another program. Stop it and run this script again.'
        }
    } else {
        $python = Join-Path $projectRoot '.venv\Scripts\python.exe'
        if (-not (Test-Path -LiteralPath $python)) {
            throw '.venv was not found. Run: python -m venv .venv, then install backend\requirements.txt.'
        }
        Write-Host 'Starting Contract Insight...'
        Start-Process -FilePath $python `
            -ArgumentList @('-m', 'uvicorn', 'app.main:app', '--app-dir', 'backend', '--host', '127.0.0.1', '--port', '8000', '--workers', '1') `
            -WorkingDirectory $projectRoot -WindowStyle Hidden `
            -RedirectStandardOutput (Join-Path $logRoot 'backend.out.log') `
            -RedirectStandardError (Join-Path $logRoot 'backend.err.log') | Out-Null

        $deadline = (Get-Date).AddSeconds(45)
        $ready = $false
        while ((Get-Date) -lt $deadline) {
            if (Test-LocalPort -Port 8000) {
                try {
                    $health = Invoke-WebRequest -Uri "$url/api/health" -UseBasicParsing -TimeoutSec 2
                    if ($health.StatusCode -eq 200) { $ready = $true; break }
                } catch {
                    # Server is still booting.
                }
            }
            Start-Sleep -Milliseconds 500
        }
        if (-not $ready) {
            $tail = ''
            $errLog = Join-Path $logRoot 'backend.err.log'
            if (Test-Path -LiteralPath $errLog) {
                $tail = (Get-Content -LiteralPath $errLog -Tail 12 -ErrorAction SilentlyContinue) -join "`n"
            }
            throw "Contract Insight did not become ready within 45 seconds.`n$tail"
        }
    }

    Write-Host "Contract Insight is available at $url"
    if (-not $NoBrowser) {
        Start-Process $url | Out-Null
    }
    exit 0
} catch {
    $message = $_.Exception.Message
    Write-Host "Startup failed: $message"
    if (-not $NoBrowser) {
        Show-LocalMessage -Text "Contract Insight failed to start.`n`n$message" -Kind 'Error'
    }
    exit 1
}
