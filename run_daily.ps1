$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:PYTHONIOENCODING = "utf-8"

$LogFile = Join-Path $ScriptDir "run.log"
$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Add-Content -Path $LogFile -Value "[$timestamp] 开始执行 AI 速报推送..."

try {
    python (Join-Path $ScriptDir "main.py") 2>&1 | Add-Content -Path $LogFile
    Add-Content -Path $LogFile -Value "[$timestamp] 执行成功"
} catch {
    Add-Content -Path $LogFile -Value "[$timestamp] 执行失败: $_"
}
