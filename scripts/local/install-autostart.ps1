$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

$projectRoot = Get-LocalProjectRoot
$startScript = Join-Path $PSScriptRoot 'start-local.ps1'
$taskName = 'ContractInsightLocal'
$userId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

try {
    $action = New-ScheduledTaskAction -Execute 'powershell.exe' `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$startScript`" -NoBrowser" `
        -WorkingDirectory $projectRoot
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $userId
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal `
        -Settings $settings -Description 'Start the local Contract Insight deployment (MySQL + web app) at sign-in.' -Force | Out-Null
    Write-Host "Autostart installed: task '$taskName' will start Contract Insight when $userId signs in."
    exit 0
} catch {
    Write-Host "Autostart installation failed: $($_.Exception.Message)"
    exit 1
}
