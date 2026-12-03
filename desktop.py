import ctypes
import ipaddress
import os
import secrets
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

import tkinter as tk
from tkinter import messagebox, simpledialog
from dotenv import load_dotenv

APP_TITLE = "ZeroTier 消息墙"
PORT_DEFAULT = "5000"


def get_data_dir():
    if getattr(sys, "frozen", False):
        root = Path(os.getenv("APPDATA", Path.home())) / "ZeroTierMessageWall"
    else:
        root = Path(__file__).resolve().parent
    root.mkdir(parents=True, exist_ok=True)
    return root


DATA_DIR = get_data_dir()
ENV_FILE = DATA_DIR / ".env"
load_dotenv(ENV_FILE)


def initial_setup():
    if os.getenv("APP_PASSWORD"):
        return True
    root = tk.Tk()
    root.withdraw()
    password = simpledialog.askstring(APP_TITLE, "首次启动，请设置手机和电脑登录共用的访问密码：", show="*", parent=root)
    if not password or len(password) < 8:
        messagebox.showerror(APP_TITLE, "密码至少需要 8 个字符。应用将退出。", parent=root)
        root.destroy()
        return False
    with ENV_FILE.open("a", encoding="utf-8") as file:
        file.write("\nAPP_PASSWORD=" + password.replace("\n", "") + "\n")
        file.write("SECRET_KEY=" + secrets.token_urlsafe(48) + "\n")
    os.environ["APP_PASSWORD"] = password
    os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(48))
    root.destroy()
    return True


if not initial_setup():
    raise SystemExit(0)

import app as message_app  # noqa: E402


def get_zerotier_addresses():
    """Return IPv4 addresses assigned to ZeroTier adapters, without guessing from LAN IPs."""
    try:
        import psutil
    except ImportError:
        return []
    addresses = []
    for interface, entries in psutil.net_if_addrs().items():
        if "zerotier" not in interface.lower() and "zero tier" not in interface.lower():
            continue
        for entry in entries:
            if entry.family != getattr(__import__("socket"), "AF_INET"):
                continue
            try:
                ip = ipaddress.ip_address(entry.address)
            except ValueError:
                continue
            if not ip.is_loopback and not ip.is_link_local:
                addresses.append(entry.address)
    return sorted(set(addresses))


class DesktopController:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry("620x450")
        self.root.minsize(560, 420)
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)
        self.server_thread = None
        self.tray_icon = None
        self.tray_thread = None
        self.running = False
        self.status_var = tk.StringVar(value="正在启动服务…")
        self.address_var = tk.StringVar(value="正在查找 ZeroTier 网络地址…")
        self._build_ui()
        self._start_prevent_sleep()
        self.start_server()
        self.root.after(500, self.refresh_status)
        self.root.after(900, self.refresh_addresses)
        self.root.after(1500, self.start_tray)

    @staticmethod
    def port():
        return int(os.getenv("PORT", PORT_DEFAULT))

    def _build_ui(self):
        self.root.configure(bg="#f3f5fa")
        outer = tk.Frame(self.root, bg="#f3f5fa", padx=24, pady=18)
        outer.pack(fill="both", expand=True)
        tk.Label(outer, text="ZeroTier 消息墙", font=("Segoe UI", 20, "bold"), bg="#f3f5fa", fg="#20243a").pack(anchor="w")
        tk.Label(outer, text="手机发送 · 实时大屏 · Windows 系统语音", font=("Segoe UI", 10), bg="#f3f5fa", fg="#747b8d").pack(anchor="w", pady=(4, 14))

        card = tk.Frame(outer, bg="white", padx=16, pady=14, highlightbackground="#e2e6ef", highlightthickness=1)
        card.pack(fill="x")
        status_row = tk.Frame(card, bg="white")
        status_row.pack(fill="x")
        self.indicator = tk.Label(status_row, text="●", font=("Segoe UI", 14), bg="white", fg="#e7a93b")
        self.indicator.pack(side="left")
        tk.Label(status_row, textvariable=self.status_var, font=("Segoe UI", 11, "bold"), bg="white", fg="#30364a").pack(side="left", padx=8)
        tk.Label(card, text="手机浏览器访问（需手机已加入同一 ZeroTier 网络）：", font=("Segoe UI", 9), bg="white", fg="#777e8e", anchor="w").pack(fill="x", pady=(12, 4))
        address_row = tk.Frame(card, bg="white")
        address_row.pack(fill="x")
        tk.Label(address_row, textvariable=self.address_var, font=("Segoe UI", 11, "bold"), bg="white", fg="#4d4bd0", anchor="w", justify="left", wraplength=430).pack(side="left", fill="x", expand=True)
        self._button(address_row, "复制地址", self.copy_phone_url).pack(side="right", padx=(8, 0))
        tk.Label(card, text="ZeroTier 未连接时，请先确认电脑和手机已加入同一网络并获准访问。", font=("Segoe UI", 9), bg="white", fg="#8a90a0", anchor="w", wraplength=520).pack(fill="x", pady=(7, 0))

        controls = tk.Frame(outer, bg="#f3f5fa")
        controls.pack(fill="x", pady=14)
        self._button(controls, "打开手机消息页", lambda: self.open_page("/")).pack(side="left", padx=(0, 7))
        self._button(controls, "打开大屏", lambda: self.open_page("/display")).pack(side="left", padx=7)
        self._button(controls, "管理提醒", lambda: self.open_page("/admin")).pack(side="left", padx=7)

        self.log_box = tk.Text(outer, height=5, state="disabled", wrap="word", bg="white", fg="#626a7a", relief="flat", padx=10, pady=8, font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)
        self.log("服务启动中；关闭窗口会缩到系统托盘，服务将继续运行。")
        self.log("程序运行期间会阻止电脑自动睡眠；显示器仍按 Windows 电源计划工作。")
        self.status_bar = tk.Label(self.root, text="后台服务初始化中  |  关闭窗口后仍在系统托盘运行", anchor="w", padx=10, pady=6, bg="#e8ebf3", fg="#626a7a", font=("Segoe UI", 9))
        self.status_bar.pack(side="bottom", fill="x")

    @staticmethod
    def _button(parent, text, command):
        return tk.Button(parent, text=text, command=command, bg="#6261e8", fg="white", activebackground="#504fd1", activeforeground="white", relief="flat", padx=10, pady=7, cursor="hand2")

    def log(self, text):
        if not hasattr(self, "log_box"):
            return
        self.log_box.configure(state="normal")
        self.log_box.insert("end", time.strftime("%H:%M:%S  ") + text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def start_server(self):
        if self.server_thread and self.server_thread.is_alive():
            return
        def run_server():
            try:
                message_app.socketio.run(message_app.app, host="0.0.0.0", port=self.port(), allow_unsafe_werkzeug=True, use_reloader=False, log_output=False)
            except OSError as exc:
                self.root.after(0, lambda error=exc: self.log(f"启动失败：端口 {self.port()} 可能已被占用（{error}）"))
        self.server_thread = threading.Thread(target=run_server, name="message-wall-web", daemon=True)
        self.server_thread.start()
        self.running = True
        self.log(f"Web 服务正在监听端口 {self.port()}。")

    def refresh_addresses(self):
        addresses = get_zerotier_addresses()
        if addresses:
            urls = [f"http://{address}:{self.port()}" for address in addresses]
            self.address_var.set("\n".join(urls))
        else:
            self.address_var.set("未检测到 ZeroTier IP（请检查 ZeroTier 客户端/网络授权）")
        self.root.after(10000, self.refresh_addresses)

    def refresh_status(self):
        ready = False
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port()}/health", timeout=0.8) as response:
                ready = response.status == 200
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        if ready:
            self.status_var.set(f"运行中 · 端口 {self.port()}")
            self.indicator.configure(fg="#28a36a")
            self.status_bar.configure(text="● 后台服务运行中  |  已最小化到系统托盘仍会继续运行  |  电脑保持唤醒")
        else:
            self.status_var.set("启动中或端口不可用")
            self.indicator.configure(fg="#e7a93b")
            self.status_bar.configure(text="● 正在连接服务；若持续失败，请检查端口是否被占用")
        self.root.after(2500, self.refresh_status)

    def copy_phone_url(self):
        urls = self.address_var.get().splitlines()
        if not urls or not urls[0].startswith("http"):
            messagebox.showwarning(APP_TITLE, "尚未检测到 ZeroTier IP，请确认 ZeroTier 已连接。", parent=self.root)
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(urls[0])
        self.root.update()
        self.status_bar.configure(text=f"已复制手机访问地址：{urls[0]}")

    def open_page(self, path):
        webbrowser.open(f"http://127.0.0.1:{self.port()}{path}")

    def hide_window(self):
        self.root.withdraw()
        self.log("窗口已隐藏；程序仍在后台运行。")
        self.start_tray()

    def show_window(self, icon=None, item=None):
        self.root.after(0, self.root.deiconify)
        self.root.after(0, self.root.lift)

    def start_tray(self):
        if self.tray_thread and self.tray_thread.is_alive():
            return
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            return
        canvas = Image.new("RGB", (64, 64), "#6261e8")
        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle((8, 8, 56, 56), radius=13, fill="#6261e8")
        draw.ellipse((17, 18, 29, 30), fill="white")
        draw.ellipse((35, 18, 47, 30), fill="white")
        draw.rounded_rectangle((18, 36, 46, 42), radius=3, fill="white")
        menu = pystray.Menu(
            pystray.MenuItem("打开控制面板", self.show_window, default=True),
            pystray.MenuItem("打开手机消息页", lambda icon, item: self.root.after(0, lambda: self.open_page("/"))),
            pystray.MenuItem("打开大屏", lambda icon, item: self.root.after(0, lambda: self.open_page("/display"))),
            pystray.MenuItem("退出程序", self.quit_app),
        )
        self.tray_icon = pystray.Icon("ZeroTierMessageWall", canvas, APP_TITLE, menu)
        self.tray_thread = threading.Thread(target=self.tray_icon.run, name="message-wall-tray", daemon=True)
        self.tray_thread.start()

    def _start_prevent_sleep(self):
        if sys.platform != "win32":
            return
        try:
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001 | 0x00000040)
        except Exception as exc:
            self.log(f"无法设置系统保持唤醒：{exc}")

    def quit_app(self, icon=None, item=None):
        if self.tray_icon:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
        if sys.platform == "win32":
            try:
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
            except Exception:
                pass
        self.root.after(0, self.root.destroy)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    DesktopController().run()
