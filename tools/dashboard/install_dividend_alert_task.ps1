[CmdletBinding()]
param(
    [ValidateSet('Plan', 'Install', 'Status', 'Remove')]
    [string]$Mode = 'Plan',
    [string]$Python = (Get-Command python.exe -ErrorAction Stop).Source
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$taskName = 'InvestWiki-DividendClose'
$description = 'InvestWiki individual stock close checks and notification retries'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$owner = [Security.Principal.WindowsIdentity]::GetCurrent().Name
if ($Mode -ne 'Plan') {
    $current = Get-ScheduledTask -TaskName $taskName -TaskPath '\' -ErrorAction SilentlyContinue
    if ($Mode -eq 'Status') {
        if (-not $current) { Write-Output 'Not installed'; return }
        $current | Get-ScheduledTaskInfo | Select-Object TaskName,LastRunTime,LastTaskResult,NextRunTime
        return
    }
    if ($current -and $current.Description -ne $description) {
        throw 'An unrelated task has this name. No changes were made.'
    }
    if ($Mode -eq 'Remove') {
        if ($current) { Unregister-ScheduledTask -TaskName $taskName -TaskPath '\' -Confirm:$false }
        return
    }
}
$pythonw = Join-Path (Split-Path -Parent $Python) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $pythonw -PathType Leaf)) { throw 'Python for Windows (pythonw.exe) is required.' }
if (-not (Test-Path -LiteralPath (Join-Path $root 'modules\dividend_alerts\cli.py'))) { throw 'Missing alert CLI' }
$times = @('16:30', '17:15', '18:30', '20:30', '21:30')
$china = [TimeZoneInfo]::FindSystemTimeZoneById('China Standard Time')
$triggers = foreach ($clock in $times) {
    $at = [DateTime]::SpecifyKind([DateTime]::ParseExact($clock, 'HH:mm', $null), [DateTimeKind]::Unspecified)
    $localTime = [TimeZoneInfo]::ConvertTime($at, $china, [TimeZoneInfo]::Local)
    New-ScheduledTaskTrigger -Daily -At $localTime
}
$triggers += New-ScheduledTaskTrigger -AtLogOn -User $owner
$action = New-ScheduledTaskAction -Execute $pythonw -WorkingDirectory $root -Argument '-B -X utf8 -m modules.dividend_alerts.cli run'
$principal = New-ScheduledTaskPrincipal -UserId $owner -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
if ($Mode -eq 'Plan') {
    [ordered]@{
        name = $taskName
        root = $action.WorkingDirectory
        executable = $action.Execute
        arguments = $action.Arguments
        times = $times
        onLogin = ($triggers[-1].CimClass.CimClassName -eq 'MSFT_TaskLogonTrigger')
        startWhenAvailable = $settings.StartWhenAvailable
        multipleInstances = [string]$settings.MultipleInstances
    } | ConvertTo-Json -Compress
    return
}
Register-ScheduledTask -TaskName $taskName -TaskPath '\' -Description $description -Action $action -Trigger $triggers -Settings $settings -Principal $principal -Force | Select-Object TaskName,State
