$ErrorActionPreference = 'Continue'
. (Join-Path $PSScriptRoot 'common.ps1')

$projectRoot = Get-LocalProjectRoot
$url = 'http://127.0.0.1:8000'

Write-Host 'Contract Insight local deployment status'
Write-Host '-----------------------------------------'
if (Test-LocalPort -Port 3306) { Write-Host '[UP]   MySQL    127.0.0.1:3306' } else { Write-Host '[DOWN] MySQL    127.0.0.1:3306' }
if (Test-LocalPort -Port 11434) { Write-Host '[UP]   Ollama   127.0.0.1:11434' } else { Write-Host '[DOWN] Ollama   127.0.0.1:11434' }

$apiUp = $false
if (Test-LocalPort -Port 8000) {
    try {
        $response = Invoke-WebRequest -Uri "$url/api/health" -UseBasicParsing -TimeoutSec 4
        $health = $response.Content | ConvertFrom-Json
        $apiUp = $true
        Write-Host "[UP]   Website  $url"
        Write-Host "       Health: $($health.status) | database=$($health.database_ok) ($($health.database)) | llm=$($health.llm_provider)"
        if ($health.llm_provider -eq 'openai') { Write-Host "       Model: $($health.llm_model)" }
        if ($health.demo_login_enabled) { Write-Host '       Demo login: demo / Demo@123456' }
    } catch {
        Write-Host '[WARN] Port 8000 is open but the health check failed.'
    }
}
if (-not $apiUp) { Write-Host "[DOWN] Website  $url" }

Write-Host ''
Write-Host 'Logs: .local\logs\'
exit $(if ($apiUp) { 0 } else { 1 })
