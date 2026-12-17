$ErrorActionPreference = 'Stop'
$taskName = 'ContractInsightLocal'
try {
    $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if ($null -eq $task) {
        Write-Host "Autostart task '$taskName' is not installed."
        exit 0
    }
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
    Write-Host "Autostart task '$taskName' removed."
    exit 0
} catch {
    Write-Host "Could not remove autostart task: $($_.Exception.Message)"
    exit 1
}
