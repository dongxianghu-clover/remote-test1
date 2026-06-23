$TaskName = "RadarAI_News_Push"
$ScriptPath = Join-Path (Get-Location).Path "run_daily.ps1"
$PythonPath = (Get-Command python).Source

$Action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$ScriptPath`""

$Trigger = New-ScheduledTaskTrigger -Daily -At "09:00"

$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType Interactive -RunLevel Limited

$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Principal $Principal `
    -Settings $Settings `
    -Description "每天 9:00 自动爬取 RadarAI 速报并推送到企业微信" `
    -Force

Write-Host "定时任务已创建: $TaskName"
Write-Host "每天 09:00 自动执行"
