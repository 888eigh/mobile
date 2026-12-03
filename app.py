import hmac
import os
import queue
import sqlite3
import sys
import threading
from datetime import datetime
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from flask_socketio import SocketIO, emit


def resource_path(relative_path):
    """Resolve bundled web assets in development and PyInstaller one-file builds."""
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return root / relative_path


def data_directory():
    """Keep mutable files out of PyInstaller's temporary extraction directory."""
    if getattr(sys, "frozen", False):
        root = Path(os.getenv("APPDATA", Path.home())) / "ZeroTierMessageWall"
    else:
        root = Path(__file__).resolve().parent
    root.mkdir(parents=True, exist_ok=True)
    return root


DATA_DIR = data_directory()
load_dotenv(DATA_DIR / ".env")
DB_PATH = Path(os.getenv("DATABASE_PATH", DATA_DIR / "messages.db"))
APP_PASSWORD = os.getenv("APP_PASSWORD", "")
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-before-use")
PORT = int(os.getenv("PORT", "5000"))

app = Flask(__name__, template_folder=str(resource_path("templates")), static_folder=str(resource_path("static")))
app.config.update(SECRET_KEY=SECRET_KEY, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
socketio = SocketIO(app, async_mode="threading")
tts_queue = queue.Queue()


def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS reminders (id INTEGER PRIMARY KEY AUTOINCREMENT, at_time TEXT NOT NULL, body TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, last_fired TEXT)")
        conn.execute("INSERT OR IGNORE INTO settings(key,value) VALUES ('open_time',''),('close_time',''),('read_messages','1')")


def get_setting(key, fallback=""):
    with db() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else fallback


def set_setting(key, value):
    with db() as conn:
        conn.execute("INSERT INTO settings(key,value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def authenticated():
    return bool(session.get("authenticated"))


def login_required():
    if not authenticated():
        return redirect(url_for("login", next=request.path))
    return None


def display_is_open(now=None):
    now = now or datetime.now()
    open_time, close_time = get_setting("open_time"), get_setting("close_time")
    if not open_time or not close_time:
        return True
    current = now.strftime("%H:%M")
    if open_time <= close_time:
        return open_time <= current < close_time
    return current >= open_time or current < close_time


@app.get("/health")
def health():
    return jsonify(status="ok", time=datetime.now().isoformat(timespec="seconds"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        password = request.form.get("password", "")
        if APP_PASSWORD and hmac.compare_digest(password, APP_PASSWORD):
            session["authenticated"] = True
            return redirect(request.args.get("next") or url_for("wall"))
        error = "密码不正确，或服务端尚未配置 APP_PASSWORD。"
    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def wall():
    guard = login_required()
    return guard or render_template("wall.html")


@app.route("/display")
def display():
    guard = login_required()
    return guard or render_template("display.html")


@app.route("/admin", methods=["GET", "POST"])
def admin():
    guard = login_required()
    if guard:
        return guard
    notice = ""
    if request.method == "POST":
        action = request.form.get("action")
        if action == "schedule":
            open_time = request.form.get("open_time", "")
            close_time = request.form.get("close_time", "")
            if (not open_time or len(open_time) == 5) and (not close_time or len(close_time) == 5):
                set_setting("open_time", open_time)
                set_setting("close_time", close_time)
                set_setting("read_messages", "1" if request.form.get("read_messages") else "0")
                notice = "展示时段和朗读设置已保存。"
            else:
                notice = "时间格式无效。"
        elif action == "add_reminder":
            at_time = request.form.get("at_time", "")
            body = request.form.get("body", "").strip()[:300]
            if len(at_time) == 5 and at_time[2] == ":" and body:
                with db() as conn:
                    conn.execute("INSERT INTO reminders(at_time,body,enabled) VALUES (?,?,1)", (at_time, body))
                notice = "每日提醒已添加。"
            else:
                notice = "请填写有效时间和提醒内容。"
        elif action == "toggle_reminder":
            try:
                reminder_id = int(request.form.get("reminder_id", "0"))
                with db() as conn:
                    conn.execute("UPDATE reminders SET enabled=CASE enabled WHEN 1 THEN 0 ELSE 1 END WHERE id=?", (reminder_id,))
            except ValueError:
                pass
            notice = "提醒状态已更新。"
        elif action == "delete_reminder":
            try:
                reminder_id = int(request.form.get("reminder_id", "0"))
                with db() as conn:
                    conn.execute("DELETE FROM reminders WHERE id=?", (reminder_id,))
            except ValueError:
                pass
            notice = "提醒已删除。"
    with db() as conn:
        reminders = conn.execute("SELECT id,at_time,body,enabled FROM reminders ORDER BY at_time,id").fetchall()
    return render_template("admin.html", notice=notice, reminders=reminders,
                           open_time=get_setting("open_time"), close_time=get_setting("close_time"),
                           read_messages=get_setting("read_messages", "1") == "1")


@socketio.on("connect")
def on_connect():
    if not authenticated():
        return False
    emit("display_state", {"open": display_is_open()})


@socketio.on("send_message")
def on_send_message(data):
    if not authenticated():
        return
    data = data if isinstance(data, dict) else {}
    name = str(data.get("name", "")).strip()[:40] or "访客"
    body = str(data.get("body", "")).strip()[:300]
    if not body:
        emit("message_error", {"error": "消息不能为空。"})
        return
    created = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db() as conn:
        cursor = conn.execute("INSERT INTO messages(name,body,created_at) VALUES (?,?,?)", (name, body, created))
        message = {"id": cursor.lastrowid, "name": name, "body": body, "created_at": created}
    socketio.emit("new_message", message)
    if get_setting("read_messages", "1") == "1":
        tts_queue.put(body)


def say_with_windows_sapi():
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        app.logger.warning("Windows SAPI TTS unavailable (pywin32 is not installed).")
        return
    pythoncom.CoInitialize()
    try:
        voice = win32com.client.Dispatch("SAPI.SpVoice")
        while True:
            text = tts_queue.get()
            try:
                voice.Speak(text, 0)
            except Exception as exc:
                app.logger.exception("SAPI speech failed: %s", exc)
            finally:
                tts_queue.task_done()
    finally:
        pythoncom.CoUninitialize()


def fire_scheduled_jobs():
    now = datetime.now()
    today, current = now.strftime("%Y-%m-%d"), now.strftime("%H:%M")
    socketio.emit("display_state", {"open": display_is_open(now)})
    with db() as conn:
        due = conn.execute("SELECT id,body FROM reminders WHERE enabled=1 AND at_time=? AND (last_fired IS NULL OR last_fired<>?)", (current, today)).fetchall()
        for reminder in due:
            conn.execute("UPDATE reminders SET last_fired=? WHERE id=?", (today, reminder["id"]))
    for reminder in due:
        socketio.emit("reminder", {"body": reminder["body"], "at": current})
        tts_queue.put("提醒。" + reminder["body"])


init_db()
threading.Thread(target=say_with_windows_sapi, daemon=True, name="windows-sapi-tts").start()
scheduler = BackgroundScheduler(daemon=True)
scheduler.add_job(fire_scheduled_jobs, "interval", seconds=20, id="reminder-and-display-scheduler", max_instances=1)
scheduler.start()

if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=PORT, allow_unsafe_werkzeug=True, use_reloader=False)
