param([switch]$ValidateOnly)
$ErrorActionPreference = 'Stop'
$inputStream = [System.IO.StreamReader]::new([Console]::OpenStandardInput(), [Text.Encoding]::UTF8)
try {
    $payload = ConvertFrom-Json -InputObject $inputStream.ReadToEnd()
} finally {
    $inputStream.Dispose()
}
if (-not [Environment]::UserInteractive) { throw 'No interactive desktop' }
try {
    $title = [Security.SecurityElement]::Escape([string]$payload.title)
    $body = [Security.SecurityElement]::Escape([string]$payload.body)
    $null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
    $null = [Windows.UI.Notifications.ToastNotification, Windows.UI.Notifications, ContentType = WindowsRuntime]
    $null = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime]
    $xml = [Windows.Data.Xml.Dom.XmlDocument]::new()
    $xml.LoadXml("<toast><visual><binding template='ToastGeneric'><text>$title</text><text>$body</text></binding></visual></toast>")
    $appId = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
    $notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($appId)
    $toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
    if ($notifier.get_Setting() -eq 'Enabled') {
        if ($ValidateOnly) { Write-Output 'toast'; return }
        $notifier.Show($toast)
        return
    }
} catch {
    # Some Windows profiles have no registered PowerShell AppUserModelID.
}
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$icon = [System.Windows.Forms.NotifyIcon]::new()
try {
    $icon.Icon = [System.Drawing.SystemIcons]::Information
    $icon.Text = 'Invest Wiki'
    $icon.BalloonTipTitle = [string]$payload.title
    $message = [string]$payload.body
    $icon.BalloonTipText = if ($message.Length -gt 240) { $message.Substring(0, 237) + '...' } else { $message }
    if ($ValidateOnly) { Write-Output 'tray'; return }
    $icon.Visible = $true
    $icon.ShowBalloonTip(10000)
    [System.Windows.Forms.Application]::DoEvents()
    Start-Sleep -Seconds 10
} finally {
    $icon.Dispose()
}
