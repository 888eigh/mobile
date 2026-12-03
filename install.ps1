$ErrorActionPreference = 'Stop'

$InstallDir = Join-Path $env:ProgramFiles 'ZeroTierMessageWall'
$StartupDir = [Environment]::GetFolderPath('Startup')
$StartMenuDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\ZeroTier Message Wall'
$DesktopDir = [Environment]::GetFolderPath('Desktop')

# Resolve the EXE relative to this script, never relative to the script process $PSScriptRoot cache.
param(
    [string]$SourceExe
)

if ([string]::IsNullOrWhiteSpace($SourceExe)) {
    $SourceExe = Join-Path $PSScriptRoot 'dist\ZeroTierMessageWall.exe'
}
$SourceExe = [IO.Path]::GetFullPath($SourceExe)

if (-not (Test-Path -LiteralPath $SourceExe -PathType Leaf)) {
    throw "找不到打包程序：$SourceExe。请先运行 build_exe.bat 完成构建。"
}

# Elevate once. Pass the real absolute executable path to the elevated process.
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    $argumentList = @(
        '-NoProfile'
        '-ExecutionPolicy'
        'Bypass'
        '-File'
        ('"' + $PSCommandPath + '"')
        '-SourceExe'
        ('"' + $SourceExe + '"')
    )
    Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList $argumentList
    exit
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Copy-Item -LiteralPath $SourceExe -Destination (Join-Path $InstallDir 'ZeroTierMessageWall.exe') -Force

$uninstallSource = Join-Path $PSScriptRoot 'uninstall.ps1'
if (Test-Path -LiteralPath $uninstallSource -PathType Leaf) {
    Copy-Item -LiteralPath $uninstallSource -Destination (Join-Path $InstallDir 'uninstall.ps1') -Force
}

$createShortcut = {
    param(
        [Parameter(Mandatory)] [string]$Path,
        [Parameter(Mandatory)] [string]$Target,
        [Parameter(Mandatory)] [string]$WorkingDirectory,
        [Parameter(Mandatory)] [string]$Description
    )

    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($Path)
    $shortcut.TargetPath = $Target
    $shortcut.Arguments = ''
    $shortcut.WorkingDirectory = $WorkingDirectory
    $shortcut.Description = $Description
    $shortcut.Save()
}

$exe = Join-Path $InstallDir 'ZeroTierMessageWall.exe'
New-Item -ItemType Directory -Force -Path $StartMenuDir | Out-Null

& $createShortcut -Path (Join-Path $StartMenuDir 'ZeroTier 消息墙.lnk') -Target $exe -WorkingDirectory $InstallDir -Description 'ZeroTier 手机消息墙'
& $createShortcut -Path (Join-Path $DesktopDir 'ZeroTier 消息墙.lnk') -Target $exe -WorkingDirectory $InstallDir -Description 'ZeroTier 手机消息墙'

$enableStartup = Read-Host '是否在当前 Windows 用户登录时自动启动？(Y/n)'
if ([string]::IsNullOrWhiteSpace($enableStartup) -or $enableStartup -match '^(y|yes)$') {
    New-Item -ItemType Directory -Force -Path $StartupDir | Out-Null
    & $createShortcut -Path (Join-Path $StartupDir 'ZeroTier 消息墙.lnk') -Target $exe -WorkingDirectory $InstallDir -Description '登录后启动 ZeroTier 手机消息墙'
    Write-Host '已在当前用户的 shell:startup 文件夹创建标准快捷方式。'
} else {
    Remove-Item -LiteralPath (Join-Path $StartupDir 'ZeroTier 消息墙.lnk') -Force -ErrorAction SilentlyContinue
}

Write-Host ("安装完成：{0}" -f $InstallDir) -ForegroundColor Green
Write-Host '首次启动会提示设置访问密码。应用数据保存在当前用户的 %APPDATA%\ZeroTierMessageWall。'
Start-Process -FilePath $exe -WorkingDirectory $InstallDir
