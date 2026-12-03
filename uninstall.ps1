$ErrorActionPreference = 'Stop'
$InstallDir = Join-Path $env:ProgramFiles 'ZeroTierMessageWall'
$StartupDir = [Environment]::GetFolderPath('Startup')
$StartMenuDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\ZeroTier Message Wall'
$DesktopShortcut = Join-Path ([Environment]::GetFolderPath('Desktop')) 'ZeroTier 消息墙.lnk'

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell.exe -Verb RunAs -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',"`"$PSCommandPath`"")
    exit
}

$keepData = $true
if (Test-Path (Join-Path $env:APPDATA 'ZeroTierMessageWall')) {
    $answer = Read-Host '是否同时删除访问密码、提醒和本地消息数据？输入 DELETE 才会删除；直接回车保留'
    $keepData = $answer -ne 'DELETE'
}

Remove-Item -LiteralPath (Join-Path $StartupDir 'ZeroTier 消息墙.lnk') -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $DesktopShortcut -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $StartMenuDir -Recurse -Force -ErrorAction SilentlyContinue
Get-Process -Name 'ZeroTierMessageWall' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

if (-not $keepData) {
    Remove-Item -LiteralPath (Join-Path $env:APPDATA 'ZeroTierMessageWall') -Recurse -Force -ErrorAction SilentlyContinue
}

# Delete the installation directory after this PowerShell process exits (the script runs from inside it).
$quotedDir = '"' + $InstallDir + '"'
$cleanup = "ping 127.0.0.1 -n 3 > nul & rmdir /s /q $quotedDir"
Start-Process -FilePath $env:ComSpec -ArgumentList @('/c', $cleanup) -WindowStyle Hidden
Write-Host '卸载已完成。' -ForegroundColor Green
if ($keepData) { Write-Host '用户配置和消息数据已保留在 %APPDATA%\ZeroTierMessageWall。' }
