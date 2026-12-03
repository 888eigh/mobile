# ZeroTier Message Wall

手机在同一 ZeroTier 私有网络中通过浏览器打开电脑 IP，发送消息并即时显示到大屏；Windows 端调用系统 SAPI 朗读。包含 Windows 桌面 GUI、托盘后台、每日提醒、安装和卸载脚本。

## Windows 一键构建和安装

1. Windows 安装 Python 3.10+，克隆本仓库。
2. 双击 `build_exe.bat`。构建完成后会在 `dist` 生成单文件 `ZeroTierMessageWall.exe`。
3. 双击仓库根目录的 `install.bat`。系统会弹出管理员权限确认，将程序安装到 `%ProgramFiles%\ZeroTierMessageWall`，创建桌面和开始菜单快捷方式，并询问是否启用当前用户登录自启动。
4. 首次启动设置至少 8 位访问密码。应用数据（密码、提醒、消息）保存在 `%APPDATA%\ZeroTierMessageWall`，卸载默认保留数据。
5. 要卸载，运行开始菜单“ZeroTier 消息墙”文件夹中的 `uninstall.ps1`。脚本会移除程序和快捷方式；只有输入 `DELETE` 才会清除本地数据。

构建脚本依赖 Python Launcher `py.exe`，会自动创建虚拟环境和下载构建依赖。管理员权限只用于写入 Program Files；登录自启动仅在当前用户标准 `shell:startup` 文件夹创建快捷方式，不写注册表、不注入系统进程。可在安装时选择不启用自启动。

## 功能

- **手机浏览器 GUI**：访问电脑 ZeroTier IP 即显示响应式消息提交界面，不需要手机 App；电脑 GUI 会自动列出检测到的 ZeroTier IP 和访问地址，可复制给手机。
- **实时大屏和语音**：消息通过 Socket.IO 即时推送；Windows SAPI 朗读新消息和提醒。
- **桌面 GUI/状态栏**：查看服务运行状态、ZeroTier IP、复制手机访问链接，以及打开手机页、大屏和提醒管理页。
- **托盘后台运行**：关闭桌面窗口仅隐藏到系统托盘；在托盘菜单点“退出程序”才停止服务。
- **每日提醒和展示时间**：管理页面设置提醒及大屏显示时间。电脑必须开机、应用运行且未休眠。
- **防止睡眠**：应用运行期间阻止系统自动睡眠，但允许显示器依 Windows 电源计划关闭；退出应用后恢复系统策略。

> 定时展示仅控制消息墙显示状态，不会关闭或启动 Windows。计划关机可在 Windows 任务计划程序中配置；关机后定时开机需要 BIOS/UEFI RTC Wake 或智能插座。

## ZeroTier 和防火墙

1. 手机和 Windows 电脑安装 ZeroTier 并加入同一个网络，在 ZeroTier Central 授权设备。
2. 安装并运行消息墙。桌面 GUI 中出现 `http://<ZeroTier-IP>:5000` 后，可复制到手机浏览器；在手机输入首次启动设置的访问密码。
3. 如 Windows 防火墙拦截，请仅允许你的 ZeroTier Managed IP 网段访问 TCP 5000。管理员 PowerShell 示例（替换为自己网络的网段）：

   ```powershell
   New-NetFirewallRule -DisplayName "Message Wall over ZeroTier" -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress 10.147.0.0/16 -Action Allow
   ```

不要在路由器上为此服务配置公网端口转发。ZeroTier 提供网络连通性，但这里的 HTTP 本身不是端到端加密；只在可信私网使用并设置强密码。Socket.IO 前端当前从 jsDelivr CDN 加载，浏览器要能访问该 CDN。

## 从源码运行

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python desktop.py
```

## 页面与语音

- `/`：手机消息 GUI。
- `/display`：大屏显示。
- `/admin`：展示时间与每日提醒设置。
- `/health`：服务状态检查。

Windows SAPI 使用本机安装的语音。中文朗读需要先在 Windows“设置 → 时间和语言 → 语音”安装中文语音。
