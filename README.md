# ZeroTier Message Wall

手机在 ZeroTier 私有网络中打开网页发送消息，Windows 电脑即时显示并调用 Windows 自带的 SAPI 语音朗读。支持每日定时提醒、托盘后台运行和 Windows 一键打包 EXE。

## 功能

- 手机浏览器投稿，无需安装手机 App；Socket.IO 实时推送到大屏。
- Windows 本机调用系统 SAPI 朗读消息和定时提醒。
- 管理页设置每日提醒、展示时段和朗读开关。
- Windows 桌��� GUI 显示服务状态、打开手机页面/大屏/管理页。
- 关闭窗口时缩到系统托盘；托盘菜单可恢复界面或退出程序。
- 服务运行时请求 Windows 保持电脑唤醒（允许屏幕按系统电源计划关闭）；退出应用后恢复默认电源状态。
- 一键构建单文件 Windows EXE；首次启动时引导设置访问密码。
- SQLite 本地保存提醒和消息。打包版数据位于 `%APPDATA%\ZeroTierMessageWall`。

> 应用定时控制的是消息墙的展示状态，并不会关机或开机 Windows。定时关机可使用 Windows 任务计划程序；关机后定时开机取决于 BIOS/UEFI 的 RTC Wake/定时开机功能，或智能插座。

## 一键编译 EXE（Windows）

1. 安装 Python 3.10 或更新版本，并勾选安装 Python Launcher（`py.exe`）。
2. 克隆仓库，在 Windows 文件资源管理器中双击 `build_exe.bat`，或在 PowerShell 运行：

   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\build_exe.ps1
   ```

3. 脚本会创建 `.venv`、安装依赖并使用 PyInstaller 打包。完成后运行 `dist\ZeroTierMessageWall.exe`。
4. 首次启动设置至少 8 位访问密码。配置和 SQLite 数据储存在 `%APPDATA%\ZeroTierMessageWall`。

EXE 是 Windows GUI 应用（无控制台窗口）。首次构建需要网络下载 Python 包。打包后的程序仅适用于 Windows。

## 从源码运行

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python desktop.py
```

第一次启动会提示设置访问密码并生成随机 Flask session 密钥。开发运行时配置和数据库保存在项目目录 `.env` 与 `messages.db` 中。Web 服务监听 `0.0.0.0:5000`；可在 `.env` 设置 `PORT`。

## ZeroTier 网络设置

1. Windows 电脑和手机加入同一个 ZeroTier 网络，并在 ZeroTier Central 中授权设备。
2. 查看 Windows 电脑的 ZeroTier Managed IP。手机在浏览器打开 `http://<电脑的ZeroTier-IP>:5000`，输入首次启动设置的访问密码。
3. GUI 的“打开大屏”在电脑本机浏览器打开大屏页面；按 F11 可全屏显示。手机可在大屏电脑登录后访问 `/display`，也可在电脑浏览器打开 `http://127.0.0.1:5000/display`。
4. Windows 防火墙只允许可信的 ZeroTier 网段访问 TCP 5000；不要在路由器上做公网端口转发。管理员 PowerShell 示例（务必将网段换成你自己的 ZeroTier Managed IP 网段）：

   ```powershell
   New-NetFirewallRule -DisplayName "Message Wall over ZeroTier" -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress 10.147.0.0/16 -Action Allow
   ```

ZeroTier 负责网络连通性，不会自动加密 HTTP 应用流量端到端；请只在可信私有网络使用并设置强密码。需要更高安全性时，在 ZeroTier 网络内再配置 HTTPS 反向代理。

## 托盘与后台运行

- 服务启动后，主界面状态栏会显示运行/连接状态和后台运行提示。
- 点窗口关闭按钮会隐藏到系统托盘，不会停止服务；从托盘图标菜单选择“打开控制面板”可恢复窗口，选择“退出程序”才会退出。
- Windows 会在应用运行期间阻止系统自动睡眠，以保证服务和提醒持续工作；显示器仍可按 Windows 电源设置关闭。退出程序后恢复系统默认策略。
- 应用不会自动配置 Windows 登录启动。如需开机自动启动，可将 EXE 快捷方式放入 Windows“启动”文件夹；开启前请确保电脑安全策略允许。

## 语音和提醒

Windows SAPI 使用本机安装的语音。请在 Windows“设置 → 时间和语言 → 语音”安装所需中文语音；若没有中文语音，可能无法正确朗读中文。定时提醒按 Windows 本地时区每日触发一次；提醒、消息朗读和服务都要求电脑开机且应用运行。

## 页面

- `/`：手机消息提交页面。
- `/display`：大屏显示页面。
- `/admin`：展示时间和每日提醒管理。
- `/health`：本机服务状态检查接口。

消息仅存储在本机 SQLite，不会上传云端。Socket.IO 浏览器客户端当前通过 CDN 加载，因此显示页面浏览器需要能访问 jsDelivr。
