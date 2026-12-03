# ZeroTier Message Wall

手机通过 ZeroTier 私有网络向 Windows 电脑发送消息，电脑端实时显示并使用 Windows 自带语音朗读。项目包含桌面控制 GUI、托盘后台、每日提醒、Windows 安装/卸载脚本和 EXE 构建脚本。

> 当前仓库名为 `mobile`。本 README 只介绍当前仓库中的实现；仓库改名、删除另一个仓库和修改仓库简介需要在 GitHub 仓库设置中操作。

## 功能一览

- **手机浏览器发送**：手机加入同一个 ZeroTier 网络后，使用电脑 GUI 显示的 IP 地址访问，不需要安装 App。
- **即时大屏展示**：通过 Socket.IO 推送消息；访问 `/display` 并按 F11 可全屏。
- **Windows 系统朗读**：本机 Windows SAPI 朗读新消息和提醒；中文朗读需要安装 Windows 中文语音。
- **每日提醒和展示时段**：在 `/admin` 管理提醒、朗读开关和大屏展示时间。
- **Windows 桌面 GUI**：显示服务状态和检测到的 ZeroTier IP，支持复制手机访问地址、打开消息页/大屏/管理页。
- **托盘后台运行**：关闭窗口会隐藏到托盘，选择托盘菜单中的“退出程序”才停止服务。
- **保持在线**：程序运行期间请求 Windows 不自动睡眠，但不阻止显示器按电源计划关闭。
- **安装与卸载**：安装脚本将程序放到 `%ProgramFiles%\ZeroTierMessageWall`，创建桌面/开始菜单快捷方式，并可选择当前用户登录自启动；卸载默认保留个人数据。
- **本地存储**：消息和提醒保存在 SQLite，不会上传到云端。

程序只负责消息墙的展示时段，不会控制 Windows 关机或开机。定时关机可使用 Windows 任务计划程序；关机后定时开机需要 BIOS/UEFI RTC Wake 或智能插座。

## Windows：构建、安装和运行

### 构建单文件 EXE

1. 安装 Python 3.10 或更新版本，并确保 Python Launcher `py.exe` 可用。
2. 在 Windows 克隆仓库。
3. 双击 `build_exe.bat`，或在 PowerShell 执行：

   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\build_exe.ps1
   ```

4. 构建产物为 `dist\ZeroTierMessageWall.exe`。首次构建需要网络下载 Python 依赖。

### 安装

双击仓库根目录的 `install.bat` 并批准 Windows UAC 提示。安装器会：

- 安装到 `%ProgramFiles%\ZeroTierMessageWall`（需要管理员权限）；
- 创建桌面和开始菜单快捷方式；
- 询问是否在当前 Windows 用户的 `shell:startup` 文件夹创建登录启动快捷方式；
- 首次启动时提示设置至少 8 位的访问密码。

配置和数据库保存在 `%APPDATA%\ZeroTierMessageWall`。请勿把访问密码提交到 Git。

### 卸载

从开始菜单的“ZeroTier 消息墙”文件夹运行“卸载”，或以管理员身份运行 `uninstall.ps1`。默认保留密码、提醒和消息数据；只有在提示时输入 `DELETE` 才会删除数据。

### 从源码运行

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python desktop.py
```

首次启动会提示创建访问密码。开发环境的数据保存在仓库目录；打包版数据位于 `%APPDATA%\ZeroTierMessageWall`。

## ZeroTier 网络配置

1. 在电脑和手机安装 ZeroTier，并让两台设备加入同一个网络。
2. 在 ZeroTier Central 授权设备。
3. 启动程序，在桌面 GUI 中复制电脑的 ZeroTier 地址，例如 `http://10.147.17.8:5000`。
4. 在手机浏览器打开地址并输入访问密码。
5. 如果 Windows 防火墙阻止连接，只允许你自己的 ZeroTier Managed IP 网段访问 TCP 5000。管理员 PowerShell 示例（**将网段换成你自己的配置**）：

   ```powershell
   New-NetFirewallRule -DisplayName "Message Wall over ZeroTier" -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress 10.147.0.0/16 -Action Allow
   ```

不要在路由器上为此服务配置公网端口转发。ZeroTier 负责网络连通性，但本项目当前使用 HTTP，应用层流量没有端到端加密；只在可信私有网络使用并设置强密码。Socket.IO 浏览器客户端通过 jsDelivr CDN 加载，因此客户端浏览器需能访问该 CDN。

## 页面

| 路径 | 用途 |
| --- | --- |
| `/` | 手机消息提交页面 |
| `/display` | 大屏消息展示 |
| `/admin` | 展示时段、朗读和每日提醒管理 |
| `/health` | 本机服务健康检查 |
| `/logout` | 退出当前浏览器会话 |

提醒使用 Windows 本地时区，每日同一时间触发一次；应用必须运行且电脑不能休眠。展示时间留空表示全天展示，跨午夜时段也支持。

## 故障排查

- **手机打不开地址**：确认手机与电脑均加入同一 ZeroTier 网络且已授权；确认 GUI 显示的 IP 有效；检查防火墙是否仅允许正确的 ZeroTier 网段访问 TCP 5000。
- **服务无法启动**：检查端口 5000 是否被其他程序占用；可设置 `PORT` 环境变量换端口，并同步更新防火墙规则。
- **没有中文朗读**：在 Windows“设置 → 时间和语言 → 语音”安装中文语音；确保设备音量未静音。
- **提醒没触发**：确认程序持续运行，电脑没有睡眠，并检查 Windows 本地时区和提醒时间。

## 项目安全提示

共享访问密码应只提供给可信用户。ZeroTier 网络成员获得网络连通性后仍需登录应用。请勿将服务直接暴露到公网；对更高安全要求，请在 ZeroTier 私网内配置 HTTPS 反向代理。
