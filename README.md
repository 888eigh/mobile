# ZeroTier Message Wall

手机在 ZeroTier 私有网络中打开网页发送消息，Windows 电脑即时显示并调用 Windows 自带的 SAPI 语音朗读。应用还支持每日定时提醒与大屏展示时段。

## 当前功能

- 手机浏览器投稿；无需手机 App。
- Socket.IO 实时推送到大屏页面。
- Windows 本机通过 SAPI 朗读新消息（使用当前 Windows 已安装的语音）。
- 管理页可添加每日提醒、启用/停用/删除提醒，并设置屏幕展示时段。
- SQLite 本地保存提醒和消息。
- 所有访问需通过共享访问密码登录。

> 应用定时控制的是消息墙的展示状态，并不会关掉或启动 Windows。真正的 Windows 定时关机可在任务计划程序中配置；关机后定时开机取决于 BIOS/UEFI 的 RTC Wake/定时开机功能，或者使用支持定时供电的设备。

## Windows 安装与启动

1. 在 Windows 安装 Python 3.10 或更新版本。
2. 克隆仓库，在仓库目录打开 PowerShell：

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   Copy-Item .env.example .env
   notepad .env
   ```

3. 在 `.env` 中设置强随机 `SECRET_KEY` 和仅分享给可信用户的 `APP_PASSWORD`。没有设置 `APP_PASSWORD` 时无法登录。
4. 运行：

   ```powershell
   python app.py
   ```

5. Windows 电脑本机打开 `http://127.0.0.1:5000` 登录，然后在浏览器中打开 `http://127.0.0.1:5000/display` 并按 F11 全屏显示。手机打开 `http://<Windows电脑的ZeroTier-IP>:5000` 登录并发送消息。

Windows SAPI 会使用系统中安装的语音。请先在 Windows 的“设置 → 时间和语言 → 语音”安装所需中文语音；系统没有中文语音时，可能会用其他可用语音或无法正确朗读中文。

## ZeroTier 和防火墙

1. 将 Windows 电脑和手机加入同一个 ZeroTier 网络，并在 ZeroTier Central 中授权设备。
2. 在 ZeroTier Central 查看 Windows 电脑的 Managed IP（例如 `10.147.x.x`），手机使用该 IP 访问 5000 端口。
3. 将 Windows 网络配置为专用网络（仅当该 ZeroTier 网络可信）。只允许 ZeroTier 网络访问 TCP 5000；不要在路由器上做公网端口转发。PowerShell 管理员窗口可以按实际网段创建限制规则：

   ```powershell
   New-NetFirewallRule -DisplayName "Message Wall over ZeroTier" -Direction Inbound -Protocol TCP -LocalPort 5000 -RemoteAddress 10.147.0.0/16 -Action Allow
   ```

   把示例网段替换为你在 ZeroTier Central 中配置的 Managed IP 网段。若 Windows 上已有对 TCP 5000 的宽泛允许规则，应调整/移除它，确保只允许可信 ZeroTier 网段。
4. 应用监听 `0.0.0.0:5000` 以便 ZeroTier 网卡可访问；密码登录是额外的访问控制。不要把此端口暴露到公网。

## 使用

- `/`：手机消息提交页面。
- `/display`：大屏显示页面。
- `/admin`：展示时间和每日提醒管理。
- `/logout`：退出当前浏览器会话。

时间按 Windows 本地时区运行，使用 24 小时制。展示开始和结束时间留空则始终显示；跨午夜时间段也支持。提醒每日触发一次；修改提醒后生效。

## 注意事项

- 手机和电脑都必须在线并加入同一 ZeroTier 网络。
- ZeroTier 负责网络连通性，不会自动加密 HTTP 应用流量端到端；只在可信私有网络使用，并设置强密码。若有更高安全要求，可在 ZeroTier 内再配置 HTTPS 反向代理。
- 当前消息仅保存在电脑本地 SQLite；不会上传到云端。项目适合个人/小型可信网络使用。
- SAPI 朗读队列在应用运行期间有效；电脑休眠或应用关闭时提醒不会执行。请在 Windows 电源设置中避免运行期间休眠。
