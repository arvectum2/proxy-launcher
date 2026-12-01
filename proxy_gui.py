# -*- coding: utf-8 -*-
"""
Arvectum Proxy Launcher — графический лаунчер прокси для Windows.

Дизайн по брендбуку Arvectum: Deep Navy + Mint Primary (#00C8A0),
PT Sans / JetBrains Mono, фирменный знак и горизонтальный логотип.

Возможности:
  * включение/выключение прокси (поднимает proxy_core и системный PAC)
  * окно настроек внешнего прокси: IP, порт, логин, пароль (можно несколько)
  * удобное добавление/удаление исключений no_proxy
  * встроенная проверка internet / upstream / HTTP / SOCKS5 / PAC / Windows
  * автозапуск при входе в Windows (планировщик задач)

Запуск: pythonw proxy_gui.py  (или собранный Arvectum Proxy Launcher.exe)
"""

import atexit
from desktop_i18n import tr
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import filedialog, messagebox, ttk

from routing_rules import ApplicationIdentity

import connection_test as connection_test_module
import doctor as doctor_module
import proxy_core as core
import windows_single_instance as single_instance_module

macos_autostart_module = None
if os.name != "nt":
    try:
        import macos_autostart as macos_autostart_module
    except ImportError:
        pass

# ---------------------------------------------------------------------------
# Бренд Arvectum
# ---------------------------------------------------------------------------

APP_NAME = "Arvectum Proxy Launcher"
APP_VERSION = core.APP_VERSION
MAC_WAKE_GUARD_HEARTBEAT_MS = 1000
MAC_WAKE_GUARD_GAP_SECONDS = 5.0
MAC_WAKE_GUARD_WINDOW_SECONDS = 15.0
MAC_OFF_CONFIRM_DELAY_MS = 500
MAC_LIFECYCLE_RECONCILE_GRACE_SECONDS = 2.0
MAC_LIFECYCLE_PENDING_MAX_SECONDS = 15.0
TASK_NAME = "ArvectumProxyLauncher"  # legacy scheduled-task name
AUTOSTART_RUN_VALUE = "ArvectumProxyLauncher"
AUTOSTART_RUN_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"

NAVY = "#001432"          # Deep Navy
MINT = "#00C8A0"          # Mint Primary
MINT_LIGHT = "#78FAE6"    # Mint Light
SOFT_GRAY = "#C8D2DC"     # Soft Gray
GRAPHITE = "#283246"      # Graphite
WHITE = "#FFFFFF"
MINT_SOFT = "#E5F7F3"     # очень светлый мятный (hover)
DISABLED_BG = "#E6ECEE"
DISABLED_FG = "#96AAA6"
SURFACE = "#F4F7FA"
BORDER = "#DCE4EA"
MUTED = "#667085"
NAVY_SOFT = "#102846"

B = {}  # бренд-конфиг: шрифты и стили, заполняется после создания root


def _is_macos():
    return sys.platform == "darwin"


def _platform_label():
    if _is_macos():
        return "macOS"
    if os.name == "nt":
        return "Windows"
    return "Linux"


def _autostart_label():
    platform_name = _platform_label()
    if platform_name == "Windows":
        return tr("Запускать прокси при входе в Windows")
    return tr("Запускать Arvectum Proxy Launcher при входе в %s") % platform_name


def _center_window(root):
    """Center the main launcher after Tk has calculated its natural size."""
    try:
        root.update_idletasks()
        width = root.winfo_reqwidth()
        height = root.winfo_reqheight()
        x = max(0, (root.winfo_screenwidth() - width) // 2)
        y = max(0, (root.winfo_screenheight() - height) // 2 - 24)
        root.geometry("+%d+%d" % (x, y))
    except Exception:
        pass


def setup_brand(root):
    fams = set(tkfont.families(root))

    def pick(group):
        for f in group:
            if f in fams:
                return f
        return group[-1]

    if _is_macos():
        # Keep the native Aqua theme. The previous forced "clam" theme was the
        # main reason the app looked like a Windows/cross-platform admin panel.
        body = pick(["Helvetica Neue", "Helvetica", "Arial"])
        mono = pick(["SF Mono", "Menlo", "JetBrains Mono", "Courier New"])
        B["font"] = (body, 13)
        B["font_bold"] = (body, 13, "bold")
        B["font_small"] = (body, 11)
        B["font_h"] = (body, 15, "bold")
        B["font_brand"] = (body, 24, "bold")
        B["font_section"] = (body, 13, "bold")
        B["font_mono"] = (mono, 11)
        B["font_mono_bold"] = (mono, 11, "bold")
        B["title"] = body

        style = ttk.Style(root)
        try:
            style.theme_use("aqua")
        except Exception:
            pass

        # Semantic macOS styles intentionally avoid custom backgrounds so Aqua
        # can follow system Light/Dark appearance.
        style.configure("MacEyebrow.TLabel", font=(body, 10, "bold"), foreground=MINT)
        style.configure("MacTitle.TLabel", font=(body, 24, "bold"))
        style.configure("MacMeta.TLabel", font=(body, 11), foreground="systemSecondaryLabelColor")
        style.configure("MacSection.TLabel", font=(body, 13, "bold"))
        style.configure("MacStatus.TLabel", font=(body, 16, "bold"))
        style.configure("MacSecondary.TLabel", font=(body, 12), foreground="systemSecondaryLabelColor")
        style.configure("MacPorts.TLabel", font=(mono, 11), foreground="systemSecondaryLabelColor")
        style.configure("MacFooter.TLabel", font=(body, 10), foreground="systemSecondaryLabelColor")
        style.configure("MacPrimary.TButton", font=(body, 13, "bold"), padding=(14, 8))
        style.configure("MacSecondary.TButton", font=(body, 13), padding=(12, 7))
        style.configure("MacCompact.TButton", font=(body, 12), padding=(10, 6))
        style.configure("Mac.TCheckbutton", font=(body, 12))
        return

    body = pick(["PT Sans", "Segoe UI", "Tahoma", "Helvetica Neue", "Helvetica", "Arial"])
    mono = pick(["JetBrains Mono", "Cascadia Mono", "Consolas", "Menlo", "Courier New"])
    B["font"] = (body, 10)
    B["font_bold"] = (body, 10, "bold")
    B["font_small"] = (body, 9)
    B["font_h"] = (body, 12, "bold")
    B["font_brand"] = (body, 20, "bold")
    B["font_section"] = (body, 10, "bold")
    B["font_mono"] = (mono, 9)
    B["font_mono_bold"] = (mono, 10, "bold")
    B["title"] = body

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure(".", font=B["font"], background=WHITE, foreground=GRAPHITE)

    style.configure("TFrame", background=WHITE)
    style.configure("Header.TFrame", background=NAVY)
    style.configure("TLabelframe", background=WHITE, bordercolor=SOFT_GRAY)
    style.configure("TLabelframe.Label", background=WHITE, foreground=GRAPHITE, font=B["font_bold"])

    style.configure("Mint.TButton",
                    background=MINT, foreground=NAVY, bordercolor=MINT,
                    focuscolor=NAVY, relief="flat", padding=(14, 8), font=B["font_bold"])
    style.map("Mint.TButton",
              background=[("disabled", DISABLED_BG), ("active", MINT_LIGHT), ("pressed", "#00B893")],
              foreground=[("disabled", DISABLED_FG)],
              bordercolor=[("disabled", DISABLED_BG), ("active", MINT_LIGHT)])

    style.configure("Navy.TButton",
                    background=NAVY, foreground=WHITE, bordercolor=NAVY,
                    focuscolor=WHITE, relief="flat", padding=(14, 8), font=B["font_bold"])
    style.map("Navy.TButton",
              background=[("disabled", DISABLED_BG), ("active", GRAPHITE), ("pressed", "#000C20")],
              foreground=[("disabled", DISABLED_FG)],
              bordercolor=[("disabled", DISABLED_BG), ("active", GRAPHITE)])

    style.configure("Ghost.TButton",
                    background=WHITE, foreground=NAVY, bordercolor=SOFT_GRAY,
                    focuscolor=NAVY, relief="flat", padding=(10, 8), font=B["font"])
    style.map("Ghost.TButton",
              background=[("active", MINT_SOFT), ("pressed", "#D4EEE9")],
              bordercolor=[("active", MINT), ("disabled", SOFT_GRAY)],
              foreground=[("disabled", DISABLED_FG)])

    style.configure("Brand.TCheckbutton", background=WHITE, foreground=GRAPHITE, font=B["font"])
    style.map("Brand.TCheckbutton",
              background=[("active", WHITE)],
              indicatorcolor=[("selected", MINT), ("pressed", MINT_LIGHT)],
              foreground=[("disabled", DISABLED_FG)])

def _asset_path(name):
    base = os.path.join(core.app_dir(), "assets")
    if not os.path.isdir(base) and getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = os.path.join(sys._MEIPASS, "assets")
    p = os.path.join(base, name)
    return p if os.path.exists(p) else None


def _load_photo(png_name, gif_name=None):
    """Загрузить картинку. PNG — на Tk 8.6+ (Windows), GIF — запасной (Tk 8.5)."""
    for name in (png_name, gif_name):
        path = _asset_path(name)
        if not path:
            continue
        try:
            return tk.PhotoImage(file=path)
        except Exception:
            continue
    return None


def _bind_clipboard_paste(entry):
    """Надёжная вставка текста из буфера Windows в поля Tk."""
    def paste(event=None):
        try:
            value = entry.clipboard_get()
        except tk.TclError:
            # Резервный путь для случаев, когда Tk не видит CLIPBOARD
            # (например, при запуске exe с другим уровнем прав).
            value = None
            if os.name == "nt":
                try:
                    import ctypes
                    from ctypes import wintypes
                    user32 = ctypes.windll.user32
                    kernel32 = ctypes.windll.kernel32
                    CF_UNICODETEXT = 13
                    user32.GetClipboardData.argtypes = [wintypes.UINT]
                    user32.GetClipboardData.restype = wintypes.HANDLE
                    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                    kernel32.GlobalLock.restype = wintypes.LPVOID
                    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                    kernel32.GlobalUnlock.restype = wintypes.BOOL
                    if user32.OpenClipboard(entry.winfo_id()):
                        handle = user32.GetClipboardData(CF_UNICODETEXT)
                        if handle:
                            ptr = kernel32.GlobalLock(handle)
                            if ptr:
                                value = ctypes.wstring_at(ptr)
                                kernel32.GlobalUnlock(handle)
                        user32.CloseClipboard()
                except Exception:
                    value = None
            if value is None:
                return "break"

        # Entry не предназначен для многострочного текста: берём одну
        # строку, иначе вставка прокси из буфера может silently не сработать.
        value = str(value).replace("\r", " ").replace("\n", " ").strip()
        try:
            entry.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        entry.insert(tk.INSERT, value)
        return "break"

    entry.bind("<Control-v>", paste)
    entry.bind("<Control-V>", paste)
    if _is_macos():
        entry.bind("<Command-v>", paste)
        entry.bind("<Command-V>", paste)
    # В русской раскладке Tk получает Ctrl+V как keysym «м». Проверяем
    # физический keycode клавиши V, чтобы Ctrl+V работал при любой раскладке.
    def paste_ctrl_v(event):
        if event.keycode == 86 or event.keysym in ("v", "V", "м", "М"):
            return paste(event)
        return None

    entry.bind("<Control-KeyPress>", paste_ctrl_v)
    entry.bind("<Shift-Insert>", paste)

    menu = tk.Menu(entry, tearoff=False)
    menu.add_command(label=tr("Вставить"), command=paste)

    def show_menu(event):
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    entry.bind("<Button-3>", show_menu)


def _clear_temporary_topmost(root):
    try:
        root.attributes("-topmost", False)
    except Exception:
        pass


def _activate_main_window(root):
    """Restore and foreground the canonical GUI after a duplicate launch."""
    try:
        root.deiconify()
    except Exception:
        pass
    try:
        root.lift()
    except Exception:
        pass
    try:
        root.focus_force()
    except Exception:
        pass
    try:
        root.attributes("-topmost", True)
        root.after(120, lambda: _clear_temporary_topmost(root))
    except Exception:
        pass


def _poll_single_instance_activation(root, instance):
    """Consume duplicate-launch activation requests on the Tk main thread."""
    try:
        requested = instance.poll_activation()
    except Exception as exc:
        requested = False
        core._log("single-instance activation poll failed: %s" % exc)
    if requested:
        _activate_main_window(root)
    try:
        root.after(150, lambda: _poll_single_instance_activation(root, instance))
    except Exception:
        pass


def _run_headless(mode):
    """Запустить core в отдельном процессе (чтобы работал после закрытия окна)."""
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, mode]
    else:
        cmd = [sys.executable, os.path.join(core.app_dir(), "proxy_core.py"), mode]
    try:
        core.structured_log(
            "launching headless lifecycle command",
            event="proxy_gui.lifecycle.spawn",
            mode=str(mode),
        )
    except Exception:
        pass
    flags = 0
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(
        cmd, cwd=core.app_dir(), creationflags=flags,
        stdin=None, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        close_fds=True,
    )


def _portable_fallback_active():
    """True while a frozen GUI remains on a non-canonical executable.

    A failed canonical handoff must not make the already-running portable GUI
    unusable, and must never redirect autostart to an executable whose launch
    was not confirmed.
    """
    if not (os.name == "nt" and getattr(sys, "frozen", False)):
        return False
    try:
        current = os.path.normcase(os.path.realpath(sys.executable))
        canonical = os.path.normcase(os.path.realpath(core.stable_app_exe()))
        return current != canonical
    except Exception:
        return True


def _autostart_target():
    if getattr(sys, "frozen", False):
        if _portable_fallback_active():
            raise RuntimeError(
                tr("Автозапуск временно недоступен: постоянная копия Launcher "
                "не была подтверждена как запускаемая Windows. Текущий portable "
                "Launcher можно использовать вручную.")
            )
        target = core.managed_executable()
        if not target:
            raise RuntimeError(core.self_heal_error() or tr("Не удалось подготовить постоянную копию Launcher."))
        return '"%s" --start' % target
    return '"%s" "%s" --start' % (sys.executable, os.path.join(core.app_dir(), "proxy_core.py"))


def _window_bg():
    return "systemWindowBackgroundColor" if _is_macos() else WHITE


def _control_bg():
    return "systemControlBackgroundColor" if _is_macos() else WHITE


def _text_color():
    return "systemTextColor" if _is_macos() else GRAPHITE


def _secondary_text_color():
    return "systemSecondaryLabelColor" if _is_macos() else GRAPHITE


def _button_style(primary=False, compact=False):
    if _is_macos():
        if compact:
            return "MacCompact.TButton"
        return "MacPrimary.TButton" if primary else "MacSecondary.TButton"
    return "Mint.TButton" if primary else "Ghost.TButton"


def _header_title(root, title):
    """Platform-appropriate title area for secondary windows."""
    if _is_macos():
        hdr = ttk.Frame(root, padding=(18, 16, 18, 10))
        hdr.pack(fill="x")
        hdr.grid_columnconfigure(0, weight=1)
        ttk.Label(hdr, text=title, style="MacSection.TLabel").grid(
            row=0, column=0, sticky="w")
        ttk.Label(hdr, text=APP_NAME, style="MacMeta.TLabel").grid(
            row=0, column=1, sticky="e")
        ttk.Separator(root, orient="horizontal").pack(fill="x", padx=18)
        return
    hdr = tk.Frame(root, bg=NAVY, padx=16, pady=12)
    tk.Label(hdr, text=title, bg=NAVY, fg=WHITE, font=B["font_h"]).pack(side="left")
    tk.Label(hdr, text=APP_NAME, bg=NAVY, fg=MINT, font=B["font_bold"]).pack(side="right")
    hdr.pack(fill="x")


class SettingsDialog(tk.Toplevel):
    """Окно настроек внешнего прокси: несколько upstream'ов (IP, порт, логин, пароль)."""

    def __init__(self, master, settings):
        super().__init__(master)
        self.title(tr("Настройки прокси · ") + APP_NAME)
        self.settings = settings
        self.result = None
        self.configure(bg=_window_bg())
        self.grab_set()
        self.resizable(False, False)
        self._build()
        self._center(master)

    def _center(self, master):
        self.update_idletasks()
        try:
            x = master.winfo_rootx() + 60
            y = master.winfo_rooty() + 60
            self.geometry("+%d+%d" % (x, y))
        except Exception:
            pass

    def _build(self):
        _header_title(self, tr("Настройки прокси"))

        frm = tk.Frame(self, bg=_window_bg(), padx=18 if _is_macos() else 16,
                       pady=16 if _is_macos() else 14)
        frm.pack(fill="both", expand=True)

        tk.Label(frm, text=tr("Внешние прокси-серверы (по порядку, с запасным):"),
                 bg=_window_bg(), fg=_text_color(), font=B["font_bold"]).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        self.listbox = tk.Listbox(
            frm, width=46, height=6,
            bg=_control_bg(), fg=_text_color(),
            selectbackground="systemSelectedContentBackgroundColor" if _is_macos() else MINT,
            selectforeground=WHITE if _is_macos() else NAVY,
            relief="solid", bd=0 if _is_macos() else 1,
            highlightthickness=0, font=B["font"])
        self.listbox.grid(row=1, column=0, columnspan=3, sticky="nsew")
        scroll = ttk.Scrollbar(frm, orient="vertical", command=self.listbox.yview)
        scroll.grid(row=1, column=3, sticky="ns")
        self.listbox.configure(yscrollcommand=scroll.set)

        btns = tk.Frame(frm, bg=_window_bg())
        btns.grid(row=2, column=0, columnspan=4, sticky="w", pady=(8, 8))
        b_add = ttk.Button(btns, text=tr("Добавить"), style=_button_style(compact=True), command=self._add)
        b_add.grid(row=0, column=0, padx=3)
        b_edit = ttk.Button(btns, text=tr("Изменить"), style=_button_style(compact=True), command=self._edit)
        b_edit.grid(row=0, column=1, padx=3)
        b_del = ttk.Button(btns, text=tr("Удалить"), style=_button_style(compact=True), command=self._delete)
        b_del.grid(row=0, column=2, padx=3)

        self._fields = {}
        labels = (tr("IP адрес"), tr("Порт"), tr("Логин"), tr("Пароль"))
        keys = ("host", "port", "username", "password")
        shows = (None, None, None, "*")
        for i, (label, key, show) in enumerate(zip(labels, keys, shows)):
            tk.Label(frm, text=label, bg=_window_bg(), fg=_text_color(), font=B["font"]).grid(
                row=3 + i, column=0, sticky="e", pady=4 if _is_macos() else 3, padx=(0, 8))
            if _is_macos():
                e = ttk.Entry(
                    frm, width=30, show=show,
                    font=B["font_mono"] if key in ("host", "port") else B["font"])
            else:
                e = tk.Entry(
                    frm, width=30, show=show, bg=WHITE, fg=NAVY,
                    relief="solid", bd=1, insertbackground=GRAPHITE,
                    font=B["font_mono"] if key in ("host", "port") else B["font"])
            e.grid(row=3 + i, column=1, columnspan=3, sticky="w", pady=4 if _is_macos() else 3)
            self._fields[key] = e
            _bind_clipboard_paste(e)

        ttk.Separator(frm, orient="horizontal").grid(
            row=7, column=0, columnspan=4, sticky="ew", pady=(14, 10))

        local_head = tk.Frame(frm, bg=_window_bg())
        local_head.grid(row=8, column=0, columnspan=4, sticky="ew")
        tk.Label(
            local_head,
            text=tr("Локальные порты приложения"),
            bg=_window_bg(), fg=_text_color(), font=B["font_bold"],
        ).pack(side="left")
        if _is_macos():
            ttk.Button(
                local_head,
                text=tr("Рекомендуемые 18080 / 11080 / 18082"),
                style=_button_style(compact=True),
                command=self._set_recommended_local_ports,
            ).pack(side="right")

        ports = tk.Frame(frm, bg=_window_bg())
        ports.grid(row=9, column=0, columnspan=4, sticky="w", pady=(8, 0))
        self._local_port_fields = {}
        for col, (label, key) in enumerate((
                ("HTTP", "local_http_port"),
                ("SOCKS5", "local_socks_port"),
                ("PAC", "local_pac_port"))):
            tk.Label(
                ports, text=label, bg=_window_bg(), fg=_secondary_text_color(),
                font=B["font_small"],
            ).grid(row=0, column=col * 2, sticky="e", padx=(0 if col == 0 else 12, 5))
            if _is_macos():
                entry = ttk.Entry(ports, width=7, font=B["font_mono"])
            else:
                entry = tk.Entry(
                    ports, width=7, bg=WHITE, fg=NAVY, relief="solid", bd=1,
                    insertbackground=GRAPHITE, font=B["font_mono"])
            entry.grid(row=0, column=col * 2 + 1, sticky="w")
            entry.insert(0, str(self.settings.get(key) or {
                "local_http_port": 8080,
                "local_socks_port": 1080,
                "local_pac_port": 8082,
            }[key]))
            self._local_port_fields[key] = entry

        tk.Label(
            frm,
            text=tr("Обычно менять не нужно. Если диагностика сообщает о занятых портах — выберите свободные."),
            bg=_window_bg(), fg=_secondary_text_color(), font=B["font_small"],
        ).grid(row=10, column=0, columnspan=4, sticky="w", pady=(5, 0))

        foot = tk.Frame(frm, bg=_window_bg())
        foot.grid(row=11, column=0, columnspan=4, sticky="e", pady=(12, 0))
        ttk.Button(
            foot, text=tr("Сохранить"), style=_button_style(primary=True), command=self._ok
        ).grid(row=0, column=0, padx=4)
        ttk.Button(
            foot, text=tr("Отмена"), style=_button_style(), command=self.destroy
        ).grid(row=0, column=1)

        self._refresh_list()

    def _refresh_list(self):
        self.listbox.delete(0, tk.END)
        for up in self.settings.get("upstream") or []:
            host = up.get("host") or ""
            if not host:
                self.listbox.insert(tk.END, tr("  <не настроено — заполни поля ниже>"))
            else:
                self.listbox.insert(
                    tk.END, tr("  %s:%s  (логин: %s)") % (host, up.get("port"), up.get("username")))

    def _fill(self, up):
        for key in self._fields:
            e = self._fields[key]
            e.delete(0, tk.END)
        self._fields["host"].insert(0, str(up.get("host") or ""))
        self._fields["port"].insert(0, str(up.get("port") or 8000))
        self._fields["username"].insert(0, str(up.get("username") or ""))
        self._fields["password"].insert(0, str(up.get("password") or ""))

    def _values(self):
        raw_port = self._fields["port"].get().strip()
        try:
            port = int(raw_port or 8000)
        except ValueError:
            port = None
        return {
            "host": (self._fields["host"].get() or "").strip(),
            "port": port,
            "username": self._fields["username"].get().strip(),
            "password": self._fields["password"].get(),
        }

    def _check_and_get(self):
        v = self._values()
        if not v["host"]:
            messagebox.showwarning(tr("Настройки"), tr("Введи IP адрес внешнего прокси."), parent=self)
            return None
        if v["port"] is None or not (0 < v["port"] < 65536):
            messagebox.showwarning(tr("Настройки"), tr("Порт должен быть числом от 1 до 65535."), parent=self)
            return None
        return v

    def _add(self):
        v = self._check_and_get()
        if not v:
            return
        self.settings.setdefault("upstream", []).append(v)
        self._refresh_list()
        self._fill({"host": "", "port": 8000, "username": "", "password": ""})

    def _edit(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        ups = self.settings.setdefault("upstream", [])
        if idx >= len(ups):
            return
        v = self._check_and_get()
        if not v:
            return
        ups[idx] = v
        self._refresh_list()

    def _delete(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        ups = self.settings.setdefault("upstream", [])
        if idx < len(ups):
            ups.pop(idx)
        self._refresh_list()

    def _set_recommended_local_ports(self):
        values = {
            "local_http_port": 18080,
            "local_socks_port": 11080,
            "local_pac_port": 18082,
        }
        for key, value in values.items():
            entry = self._local_port_fields[key]
            entry.delete(0, tk.END)
            entry.insert(0, str(value))

    def _local_ports_values(self):
        values = {}
        for key in ("local_http_port", "local_socks_port", "local_pac_port"):
            raw = self._local_port_fields[key].get().strip()
            try:
                value = int(raw)
            except (TypeError, ValueError):
                value = None
            if value is None or not (1 <= value <= 65535):
                return None, tr("Локальные порты должны быть числами от 1 до 65535.")
            values[key] = value
        if len(set(values.values())) != 3:
            return None, tr("HTTP, SOCKS5 и PAC должны использовать три разных локальных порта.")
        return values, ""

    def _ok(self):
        ups = self.settings.setdefault("upstream", [])

        # Сохраняем данные, введённые непосредственно в поля. Раньше
        # «Сохранить» учитывала только записи, добавленные кнопкой «Добавить»,
        # из-за чего первоначальный пустой шаблон удалялся и настройки
        # терялись при каждом запуске.
        host = (self._fields["host"].get() or "").strip()
        if host:
            v = self._check_and_get()
            if not v:
                return
            empty_idx = next((i for i, u in enumerate(ups) if not (u.get("host") or "").strip()), None)
            if empty_idx is None:
                ups.append(v)
            else:
                ups[empty_idx] = v
        local_ports, port_error = self._local_ports_values()
        if local_ports is None:
            messagebox.showwarning(tr("Настройки"), port_error, parent=self)
            return

        self.settings["upstream"] = [u for u in ups if u.get("host")]
        self.settings.update(local_ports)
        self.result = self.settings
        self.destroy()


class ExceptionsDialog(tk.Toplevel):
    """Окно управления исключениями no_proxy."""

    def __init__(self, master):
        super().__init__(master)
        self.title(tr("Исключения (no_proxy) · ") + APP_NAME)
        self.domains = core.load_no_proxy()
        self.configure(bg=_window_bg())
        self.grab_set()
        self.resizable(False, False)
        self._build()
        self._center(master)

    def _center(self, master):
        self.update_idletasks()
        try:
            x = master.winfo_rootx() + 60
            y = master.winfo_rooty() + 60
            self.geometry("+%d+%d" % (x, y))
        except Exception:
            pass

    def _build(self):
        _header_title(self, tr("Исключения (no_proxy)"))

        frm = tk.Frame(self, bg=_window_bg(), padx=18 if _is_macos() else 16,
                       pady=16 if _is_macos() else 14)
        frm.pack(fill="both", expand=True)

        tk.Label(frm,
                 text=tr("Сайты из списка открываются напрямую (минуя прокси).\n"
                      "Можно вставлять целиком URL или host:port — само «почистится».\n"
                      "Изменения применяются сразу, перезапуск не нужен."),
                 bg=_window_bg(), fg=_secondary_text_color(),
                 font=B["font_small"], justify="left").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        self.listbox = tk.Listbox(
            frm, width=54, height=12,
            bg=_control_bg(), fg=_text_color(),
            selectbackground="systemSelectedContentBackgroundColor" if _is_macos() else MINT,
            selectforeground=WHITE if _is_macos() else NAVY,
            relief="solid", bd=0 if _is_macos() else 1,
            highlightthickness=0, font=B["font"])
        self.listbox.grid(row=1, column=0, columnspan=3, sticky="nsew")
        scroll = ttk.Scrollbar(frm, orient="vertical", command=self.listbox.yview)
        scroll.grid(row=1, column=3, sticky="ns")
        self.listbox.configure(yscrollcommand=scroll.set)

        tk.Label(frm, text=tr("Новое исключение:"), bg=_window_bg(), fg=_text_color(),
                 font=B["font"]).grid(row=2, column=0, sticky="e", pady=(8, 0), padx=(0, 6))
        if _is_macos():
            self.entry = ttk.Entry(frm, width=32, font=B["font"])
        else:
            self.entry = tk.Entry(
                frm, width=32, bg=WHITE, fg=NAVY, relief="solid", bd=1,
                insertbackground=GRAPHITE, font=B["font"])
        self.entry.grid(row=2, column=1, pady=(8, 0), sticky="w")
        self.entry.bind("<Return>", lambda e: self._add())
        _bind_clipboard_paste(self.entry)
        ttk.Button(
            frm, text=tr("Добавить"), style=_button_style(primary=True, compact=True),
            command=self._add).grid(row=2, column=2, pady=(8, 0), padx=(6, 0))

        btns = tk.Frame(frm, bg=_window_bg())
        btns.grid(row=3, column=0, columnspan=4, sticky="w", pady=(8, 0))
        ttk.Button(
            btns, text=tr("Удалить выбранное"), style=_button_style(compact=True),
            command=self._remove).grid(row=0, column=0, padx=3)
        ttk.Button(
            btns, text=tr("Очистить всё"), style=_button_style(compact=True),
            command=self._clear).grid(row=0, column=1, padx=3)

        foot = tk.Frame(frm, bg=_window_bg())
        foot.grid(row=4, column=0, columnspan=4, sticky="e", pady=(10, 0))
        ttk.Button(
            foot, text=tr("Сохранить"), style=_button_style(primary=True), command=self._save
        ).grid(row=0, column=0, padx=4)
        ttk.Button(
            foot, text=tr("Отмена"), style=_button_style(), command=self.destroy
        ).grid(row=0, column=1)

        self._refresh()

    def _refresh(self):
        self.listbox.delete(0, tk.END)
        for d in self.domains:
            self.listbox.insert(tk.END, "  " + d)

    def _add(self):
        raw = self.entry.get()
        d = core.clean_domain(raw)
        if not d:
            return
        if d not in self.domains:
            self.domains.append(d)
        self.entry.delete(0, tk.END)
        self._refresh()

    def _remove(self):
        sel = self.listbox.curselection()
        for idx in reversed(sel):
            self.domains.pop(idx)
        self._refresh()

    def _clear(self):
        self.domains = []
        self._refresh()

    def _save(self):
        self.domains = sorted(set(self.domains))
        core.save_no_proxy(self.domains)
        if core.is_running():
            if not core.sync_client_no_proxy():
                messagebox.showwarning(
                    APP_NAME,
                    tr("Исключения сохранены, но системный NO_PROXY не удалось обновить. "
                    "Перезапустите прокси и проверьте «Журнал»."),
                    parent=self)
            core._refresh_internet()
        self.destroy()


class ApplicationExclusionsDialog(tk.Toplevel):
    """Manage Windows executable exclusions from the Arvectum proxy."""

    def __init__(self, master):
        super().__init__(master)
        self.title(tr("\u0418\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u044f \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0439 \u2014 ") + APP_NAME)
        self.configure(bg=_window_bg())
        self.grab_set()
        self.resizable(True, True)
        self.result = False
        self._loaded_identities = None
        try:
            self._loaded_identities = tuple(core.load_application_exclusions())
            self.identities = list(self._loaded_identities)
        except Exception as exc:
            self.identities = []
            messagebox.showerror(
                APP_NAME,
                tr("\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u043f\u0440\u043e\u0447\u0438\u0442\u0430\u0442\u044c \u0441\u043f\u0438\u0441\u043e\u043a \u0438\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u0439: %s") % exc,
                parent=self,
            )
        self._build()
        self._center(master)

    def _center(self, master):
        self.update_idletasks()
        try:
            x = master.winfo_rootx() + 70
            y = master.winfo_rooty() + 70
            self.geometry("+%d+%d" % (x, y))
        except Exception:
            pass

    def _build(self):
        _header_title(self, tr("\u0418\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u044f \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0439"))
        frm = tk.Frame(self, bg=_window_bg(), padx=18 if _is_macos() else 16,
                       pady=16 if _is_macos() else 14)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(0, weight=1)
        frm.rowconfigure(2, weight=1)

        capability = core.application_exclusion_capability(sys.platform)
        state = str(capability.get("state") or "")
        if capability.get("live_enforcement_supported"):
            if state == "preview_ready":
                status_text = (
                    tr("\u041f\u0440\u0435\u0432\u044c\u044e \u0433\u043e\u0442\u043e\u0432\u043e: \u0432\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0435 \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u044f "
                    "\u0431\u0443\u0434\u0443\u0442 \u043e\u0431\u0445\u043e\u0434\u0438\u0442\u044c \u043f\u0440\u043e\u043a\u0441\u0438.")
                )
            else:
                status_text = (
                    tr("\u0413\u043e\u0442\u043e\u0432\u043e: \u0432\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0435 \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u044f "
                    "\u0431\u0443\u0434\u0443\u0442 \u043e\u0431\u0445\u043e\u0434\u0438\u0442\u044c \u043f\u0440\u043e\u043a\u0441\u0438.")
                )
        else:
            status_text = (
                tr("\u041c\u0435\u0445\u0430\u043d\u0438\u0437\u043c \u043c\u0430\u0440\u0448\u0440\u0443\u0442\u0438\u0437\u0430\u0446\u0438\u0438 \u043f\u043e\u043a\u0430 \u043d\u0435 \u0433\u043e\u0442\u043e\u0432: %s")
                % (capability.get("reason") or state or tr("\u043d\u0435\u0438\u0437\u0432\u0435\u0441\u0442\u043d\u043e"))
            )

        tk.Label(
            frm,
            text=status_text,
            bg=_window_bg(),
            fg=_secondary_text_color(),
            font=B["font_small"],
            justify="left",
            wraplength=680,
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        tk.Label(
            frm,
            text=(
                tr("\u0414\u043e\u0431\u0430\u0432\u044c\u0442\u0435 .exe, \u043a\u043e\u0442\u043e\u0440\u044b\u0435 \u0434\u043e\u043b\u0436\u043d\u044b \u0445\u043e\u0434\u0438\u0442\u044c \u0432 \u0438\u043d\u0442\u0435\u0440\u043d\u0435\u0442 \u043d\u0430\u043f\u0440\u044f\u043c\u0443\u044e. "
                "\u0418\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u044f \u0441\u0430\u0439\u0442\u043e\u0432 no_proxy \u043f\u0440\u0438 \u044d\u0442\u043e\u043c \u043e\u0441\u0442\u0430\u044e\u0442\u0441\u044f \u0431\u0435\u0437 \u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0439.")
            ),
            bg=_window_bg(),
            fg=_text_color(),
            font=B["font"],
            justify="left",
            wraplength=680,
        ).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 10))

        self.listbox = tk.Listbox(
            frm,
            width=78,
            height=12,
            bg=_control_bg(),
            fg=_text_color(),
            selectbackground="systemSelectedContentBackgroundColor" if _is_macos() else MINT,
            selectforeground=WHITE if _is_macos() else NAVY,
            relief="solid",
            bd=0 if _is_macos() else 1,
            highlightthickness=0,
            font=B["font"],
        )
        self.listbox.grid(row=2, column=0, columnspan=2, sticky="nsew")
        scroll = ttk.Scrollbar(frm, orient="vertical", command=self.listbox.yview)
        scroll.grid(row=2, column=2, sticky="ns")
        self.listbox.configure(yscrollcommand=scroll.set)

        actions = tk.Frame(frm, bg=_window_bg())
        actions.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(10, 0))
        ttk.Button(
            actions,
            text=tr("\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c .exe\u2026"),
            style=_button_style(primary=True, compact=True),
            command=self._add,
        ).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(
            actions,
            text=tr("\u0423\u0434\u0430\u043b\u0438\u0442\u044c \u0432\u044b\u0431\u0440\u0430\u043d\u043d\u043e\u0435"),
            style=_button_style(compact=True),
            command=self._remove,
        ).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(
            actions,
            text=tr("\u041e\u0447\u0438\u0441\u0442\u0438\u0442\u044c"),
            style=_button_style(compact=True),
            command=self._clear,
        ).grid(row=0, column=2)

        foot = tk.Frame(frm, bg=_window_bg())
        foot.grid(row=4, column=0, columnspan=3, sticky="e", pady=(12, 0))
        ttk.Button(
            foot,
            text=tr("\u0421\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c"),
            style=_button_style(primary=True),
            command=self._save,
        ).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(
            foot,
            text=tr("\u041e\u0442\u043c\u0435\u043d\u0430"),
            style=_button_style(),
            command=self.destroy,
        ).grid(row=0, column=1)
        self._refresh()

    def _refresh(self):
        self.listbox.delete(0, tk.END)
        for identity in self.identities:
            path = identity.executable_path
            name = identity.display_name or os.path.basename(path) or path
            self.listbox.insert(tk.END, "%s  \u2014  %s" % (name, path))

    def _add(self):
        if os.name != "nt":
            messagebox.showwarning(
                APP_NAME,
                tr("\u0418\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u044f \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0439 \u0432 \u044d\u0442\u043e\u0439 \u0432\u0435\u0440\u0441\u0438\u0438 \u0434\u043e\u0441\u0442\u0443\u043f\u043d\u044b \u0442\u043e\u043b\u044c\u043a\u043e \u0432 Windows."),
                parent=self,
            )
            return
        path = filedialog.askopenfilename(
            parent=self,
            title=tr("\u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0435"),
            filetypes=[
                ("Windows applications", "*.exe"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return
        path = os.path.normpath(os.path.abspath(path))
        if not os.path.isfile(path):
            messagebox.showerror(APP_NAME, tr("\u0424\u0430\u0439\u043b \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d."), parent=self)
            return
        try:
            identity = ApplicationIdentity(
                "windows",
                executable_path=path,
                display_name=os.path.basename(path),
            )
        except Exception as exc:
            messagebox.showerror(APP_NAME, str(exc), parent=self)
            return
        if any(item.stable_id == identity.stable_id for item in self.identities):
            return
        self.identities.append(identity)
        self._refresh()

    def _remove(self):
        for idx in reversed(self.listbox.curselection()):
            self.identities.pop(idx)
        self._refresh()

    def _clear(self):
        self.identities = []
        self._refresh()

    def _exclusion_snapshot_current(self):
        try:
            return (self._loaded_identities is not None and
                    tuple(core.load_application_exclusions()) == self._loaded_identities)
        except Exception:
            return False

    def _save(self):
        if not self._exclusion_snapshot_current():
            messagebox.showerror(
                APP_NAME,
                tr("\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0441\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c \u0438\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u044f \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0439. %s") % "EXCLUSIONS_SNAPSHOT_CHANGED",
                parent=self,
            )
            return
        if os.name == "nt" and self.identities:
            capability = core.application_exclusion_capability(sys.platform)
            if (
                not capability.get("live_enforcement_supported")
                and capability.get("portable_bootstrap_available")
            ):
                try:
                    capability = (
                        core.prepare_windows_application_exclusion_backend()
                    )
                except Exception as exc:
                    capability = {
                        "live_enforcement_supported": False,
                        "reason": str(exc),
                    }
                if not capability.get("live_enforcement_supported"):
                    messagebox.showerror(
                        APP_NAME,
                        (
                            tr("\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u043f\u043e\u0434\u0433\u043e\u0442\u043e\u0432\u0438\u0442\u044c "
                            "\u043c\u0430\u0440\u0448\u0440\u0443\u0442\u0438\u0437\u0430\u0446\u0438\u044e \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0439. %s")
                            % (
                                capability.get("reason")
                                or tr("\u043d\u0435\u0438\u0437\u0432\u0435\u0441\u0442\u043d\u0430\u044f \u043e\u0448\u0438\u0431\u043a\u0430")
                            )
                        ),
                        parent=self,
                    )
                    return
        # Bootstrap may display UAC and take time. Revalidate the original
        # readable snapshot before persisting the user's edited list.
        if not self._exclusion_snapshot_current():
            messagebox.showerror(
                APP_NAME,
                tr("\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0441\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c \u0438\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u044f \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0439. %s") % "EXCLUSIONS_SNAPSHOT_CHANGED",
                parent=self,
            )
            return
        try:
            saved = core.save_application_exclusions(self.identities)
        except Exception as exc:
            saved = False
            error = str(exc)
        else:
            error = ""
        if not saved:
            messagebox.showerror(
                APP_NAME,
                tr("\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0441\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c \u0438\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u044f \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0439. %s") % error,
                parent=self,
            )
            return
        self.result = True
        self.destroy()

LEGACY_ORPHANED_PAC_DIAGNOSTIC = tr("ОБНАРУЖЕН СТАРЫЙ PAC ARVECTUM")


def _final_status_view(running, enabled, pending, orphaned_pac, stale_proxy,
                       platform_label="Windows", transport_health=None, routing_health=None):
    """Return the user-facing final state for the launcher.

    Single-instance activation keeps low-level engine/PAC details out of the primary status
    label and makes every stable state answer two questions: what is happening
    now, and what (if anything) the user should do next.
    """
    if routing_health == "degraded":
        return {
            "key": "routing_degraded",
            "label": tr("Application exclusions unverified"),
            "color": MINT_LIGHT,
            "hint": tr("WinDivert exclusions may not be active. Restore network settings and reconnect."),
            "can_on": False, "can_off": bool(running), "can_check": True,
            "restore_primary": True, "show_orphan_action": False,
        }
    if running and enabled and transport_health in ("unavailable", "degraded", "unknown"):
        messages = {
            "unavailable": (
                tr("ВНЕШНИЙ ПРОКСИ НЕДОСТУПЕН"),
                tr("Все настроенные серверы временно не отвечают. APL повторит подключение без обхода прокси."),
            ),
            "degraded": (
                tr("НЕСТАБИЛЬНОЕ СОЕДИНЕНИЕ"),
                tr("Некоторые соединения через внешний прокси завершились ошибкой. Проверьте журнал или резервный сервер."),
            ),
            "unknown": (
                tr("ПРОКСИ ЗАПУЩЕН · ПРОВЕРКА"),
                tr("Локальный прокси включён, но доступность внешнего сервера ещё не подтверждена."),
            ),
        }
        label, hint = messages[transport_health]
        return {
            "key": "upstream_" + transport_health,
            "label": label, "color": MINT_LIGHT, "hint": hint,
            "can_on": False, "can_off": True, "can_check": True,
            "restore_primary": False, "show_orphan_action": False,
        }
    if running and enabled:
        return {
            "key": "active",
            "label": tr("ПРОКСИ РАБОТАЕТ"),
            "color": MINT,
            "hint": (
                tr("Системный прокси %s включён и направлен через Arvectum Proxy Launcher. ") % platform_label
                + tr("Окно можно закрыть — прокси продолжит работать в фоне.")
            ),
            "can_on": False,
            "can_off": True,
            "can_check": True,
            "restore_primary": False,
            "show_orphan_action": False,
        }
    if running:
        return {
            "key": "engine_only",
            "label": tr("ПРОКСИ ЗАПУЩЕН · НЕ ПОДКЛЮЧЕН"),
            "color": MINT_LIGHT,
            "hint": (
                tr("Локальный прокси-процесс работает, но %s пока не направляет через него трафик. ") % platform_label
                + tr("Нажмите «Включить прокси», чтобы подключить системный прокси.")
            ),
            "can_on": True,
            "can_off": True,
            "can_check": True,
            "restore_primary": False,
            "show_orphan_action": False,
        }
    if pending:
        return {
            "key": "recovery_required",
            "label": tr("НУЖНО ВОССТАНОВИТЬ СЕТЬ"),
            "color": MINT_LIGHT,
            "hint": (
                tr("Предыдущий сеанс завершился некорректно. Нажмите "
                "«Восстановить сеть» прямо здесь, дождитесь успешного восстановления, "
                "а затем снова подключите прокси.")
            ),
            "can_on": False,
            "can_off": False,
            "can_check": True,
            "restore_primary": True,
            "show_orphan_action": False,
        }
    if orphaned_pac:
        return {
            "key": "orphaned_arvectum_pac",
            "label": tr("НУЖНО УДАЛИТЬ СТАРЫЕ НАСТРОЙКИ"),
            "color": MINT_LIGHT,
            "hint": (
                tr("%s использует локальные настройки Arvectum от предыдущего сеанса, ") % platform_label
                + tr("но прокси-процесс уже не работает и резервная копия недоступна. ")
                + tr("Можно безопасно удалить только старую настройку Arvectum, не изменяя остальные настройки системы.")
            ),
            "can_on": False,
            "can_off": False,
            "can_check": False,
            "restore_primary": False,
            "show_orphan_action": True,
        }
    if stale_proxy:
        return {
            "key": "diagnostics_required",
            "label": tr("НУЖНА ДИАГНОСТИКА СЕТИ"),
            "color": MINT_LIGHT,
            "hint": (
                tr("%s всё ещё использует настройки Arvectum, но Launcher не может безопасно подтвердить ") % platform_label
                + tr("предыдущий сеанс. Автоматический сброс не выполняется: откройте «Диагностика» или «Журнал».")
            ),
            "can_on": False,
            "can_off": False,
            "can_check": True,
            "restore_primary": False,
            "show_orphan_action": False,
        }
    return {
        "key": "off",
        "label": tr("ПРОКСИ ВЫКЛЮЧЕН"),
        "color": SOFT_GRAY,
        "hint": (
            tr("Сеанс Arvectum не активен. Исходные сетевые настройки используются без изменений. "
            "Нажмите «Включить прокси», когда он понадобится.")
        ),
        "can_on": True,
        "can_off": False,
        "can_check": True,
        "restore_primary": False,
        "show_orphan_action": False,
    }


class Launcher:
    def __init__(self, root):
        self.root = root
        # Tk has no automatic full widget mirroring. Use right-justified
        # Persian labels while keeping IP/host/port entry fields LTR.
        if __import__("desktop_i18n").LANGUAGE in ("fa", "ar", "ur", "he"):
            root.option_add("*Label.justify", "right")
            root.option_add("*Label.anchor", "e")
            ttk.Style(root).configure("TLabel", anchor="e", justify="right")
        self._mac_ui = _is_macos()
        root.title(APP_NAME)
        root.resizable(False, False)
        if self._mac_ui:
            root.configure(bg="systemWindowBackgroundColor")
            root.option_add("*tearOff", False)
        else:
            root.configure(bg=WHITE)

        core._ensure_local_files()
        setup_brand(root)
        self._images = []
        self._recovery_prompt_shown = False
        self._status_dot = None
        self._ui_heartbeat_wall = time.time()
        self._mac_wake_guard_until = 0.0
        self._off_confirmation_pending = False
        self._lifecycle_action_pending = None
        self._lifecycle_action_started_wall = None
        self._set_window_icon()

        if self._mac_ui:
            self._build_macos_main()
        else:
            self._build_classic_main()

        self.refresh_status()
        self.root.bind("<FocusIn>", self._refresh_status_on_focus, add="+")
        self.root.after(MAC_WAKE_GUARD_HEARTBEAT_MS, self._ui_heartbeat)
        if os.name == "nt":
            self.root.after(10000, self._windows_status_poll)
        _center_window(self.root)
        self._maybe_first_run()
        self.root.after(200, self._maybe_prompt_recovery)

    def _build_macos_main(self):
        self._build_adaptive_desktop_main(native_macos=True)

    def _build_classic_main(self):
        self._build_adaptive_desktop_main(native_macos=False)

    @staticmethod
    def _fit_desktop_wrap(label):
        """Fit wrapped labels to the actual stretched grid cell."""
        def resize(event):
            if event.width <= 4:
                return
            width = min(650, event.width - 4)
            if int(str(label.cget("wraplength"))) != width:
                label.configure(wraplength=width)
        label.bind("<Configure>", resize, add="+")

    def _build_adaptive_desktop_main(self, native_macos=False):
        """Shared adaptive information architecture with platform-native styling."""
        self.root.resizable(True, True)
        try:
            self.root.minsize(720, 600)
        except Exception:
            pass

        outer = ttk.Frame(self.root, padding=(24, 20, 24, 18))
        outer.pack(fill="both", expand=True)

        if native_macos:
            header = ttk.Frame(outer)
            header.pack(fill="x", pady=(0, 14))
            identity = ttk.Frame(header)
            identity.pack(side="left")
            ttk.Label(identity, text="ARVECTUM", style="MacEyebrow.TLabel").pack(anchor="w")
            ttk.Label(identity, text="Proxy Launcher", style="MacTitle.TLabel").pack(anchor="w")
            ttk.Label(
                header, text="%s · %s" % (_platform_label(), APP_VERSION),
                style="MacMeta.TLabel",
            ).pack(side="right", anchor="n", pady=(6, 0))
        else:
            header = tk.Frame(outer, bg=NAVY, padx=18, pady=13)
            header.pack(fill="x", pady=(0, 14))
            brand = tk.Frame(header, bg=NAVY)
            brand.pack(side="left")
            tk.Label(
                brand, text="ARVECTUM", bg=NAVY, fg=MINT,
                font=B["font_bold"], anchor="w",
            ).pack(anchor="w")
            tk.Label(
                brand, text="Proxy Launcher", bg=NAVY, fg=WHITE,
                font=B["font_brand"], anchor="w",
            ).pack(anchor="w")
            tk.Label(
                header, text="%s · %s" % (_platform_label(), APP_VERSION),
                bg=NAVY_SOFT, fg=MINT_LIGHT, font=B["font_small"],
                padx=10, pady=5,
            ).pack(side="right", pady=(7, 0))

        notebook = ttk.Notebook(outer)
        notebook.pack(fill="both", expand=True)
        tabs = {}
        for key, title in (
            ("home", tr("Главная")),
            ("profiles", tr("Профили")),
            ("activity", tr("Активность")),
            ("settings", tr("Настройки")),
        ):
            frame = ttk.Frame(notebook, padding=(18, 18, 18, 16))
            notebook.add(frame, text=title)
            tabs[key] = frame
        self.navigation = notebook
        home = tabs["home"]
        home.columnconfigure(0, weight=1)
        status = ttk.Frame(home)
        status.grid(row=0, column=0, sticky="ew")
        status.columnconfigure(1, weight=1)
        self._status_dot = None
        if native_macos:
            self._status_dot = tk.Label(
                status, text="●", bg="systemWindowBackgroundColor",
                fg="#8E8E93", font=(B["title"], 14), padx=0, pady=0,
            )
            self._status_dot.grid(row=0, column=0, sticky="w", padx=(0, 8))
            self.chip = ttk.Label(status, text="", style="MacStatus.TLabel")
        else:
            self.chip = tk.Label(
                status, text="", bg=SOFT_GRAY, fg=NAVY,
                font=B["font_bold"], padx=11, pady=5,
            )
        self.chip.grid(row=0, column=1, sticky="w")

        self.profile_summary = ttk.Label(
            home,
            text=self._desktop_profile_summary(),
            style="MacSection.TLabel" if native_macos else "TLabel",
        )
        self.profile_summary.grid(row=1, column=0, sticky="w", pady=(18, 0))
        self.status_hint = ttk.Label(
            home, text="", justify="left", anchor="w", wraplength=600,
            style="MacSecondary.TLabel" if native_macos else "TLabel",
        )
        self.status_hint.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        self._fit_desktop_wrap(self.status_hint)
        self.btn_primary = ttk.Button(
            home,
            text=tr("Подключиться"),
            style="MacPrimary.TButton" if native_macos else "Mint.TButton",
            command=self.on,
        )
        self.btn_primary.grid(row=3, column=0, sticky="ew", pady=(22, 0), ipady=3)
        self.btn_orphan_pac = ttk.Button(
            home,
            text=tr("Удалить старый PAC и продолжить"),
            style="MacSecondary.TButton" if native_macos else "Ghost.TButton",
            command=self.clear_orphaned_pac,
        )
        self.btn_orphan_pac.grid(row=4, column=0, sticky="ew", pady=(9, 0))
        self.btn_orphan_pac.grid_remove()

        profiles = tabs["profiles"]
        profiles.columnconfigure(0, weight=1)
        ttk.Label(
            profiles, text=tr("Профили прокси"),
            style="MacSection.TLabel" if native_macos else "TLabel",
        ).grid(row=0, column=0, sticky="w")
        profile_help = ttk.Label(
            profiles,
            text=tr("Управляйте прокси и их приоритетом. На Главной остаётся только текущий контекст подключения."),
            justify="left", wraplength=600,
            style="MacSecondary.TLabel" if native_macos else "TLabel",
        )
        profile_help.grid(row=1, column=0, sticky="ew", pady=(7, 14))
        self._fit_desktop_wrap(profile_help)
        ttk.Button(
            profiles, text=tr("Профили прокси…"),
            style="MacPrimary.TButton" if native_macos else "Mint.TButton",
            command=self.settings,
        ).grid(row=2, column=0, sticky="ew")
        activity = tabs["activity"]
        activity.columnconfigure(0, weight=1)
        ttk.Label(
            activity, text=tr("Проверка соединения"),
            style="MacSection.TLabel" if native_macos else "TLabel",
        ).grid(row=0, column=0, sticky="w")
        check_row = ttk.Frame(activity)
        check_row.grid(row=1, column=0, sticky="ew", pady=(9, 0))
        check_row.columnconfigure(0, weight=1)
        self.check_url_var = tk.StringVar(value="https://arvectum.com")
        check_entry = ttk.Entry(check_row, textvariable=self.check_url_var, font=B["font_mono"])
        check_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        _bind_clipboard_paste(check_entry)
        self.btn_check = ttk.Button(
            check_row, text=tr("Проверить"),
            style="MacCompact.TButton" if native_macos else "Ghost.TButton",
            command=self.check,
        )
        self.btn_check.grid(row=0, column=1)
        activity_actions = ttk.Frame(activity)
        activity_actions.grid(row=2, column=0, sticky="ew", pady=(18, 0))
        activity_actions.columnconfigure(0, weight=1)
        activity_actions.columnconfigure(1, weight=1)
        ttk.Button(
            activity_actions, text=tr("Журнал"),
            style="MacCompact.TButton" if native_macos else "Ghost.TButton",
            command=self.show_log,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.btn_doctor = ttk.Button(
            activity_actions, text=tr("Диагностика"),
            style="MacCompact.TButton" if native_macos else "Ghost.TButton",
            command=self.doctor,
        )
        self.btn_doctor.grid(row=0, column=1, sticky="ew", padx=(5, 0))

        settings = tabs["settings"]
        settings.columnconfigure(0, weight=1)
        ttk.Label(
            settings, text=tr("Настройки"),
            style="MacSection.TLabel" if native_macos else "TLabel",
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            settings, text=tr("Настройки и сервис"),
            style="MacSecondary.TLabel" if native_macos else "TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))
        ttk.Label(
            settings, text=tr("Маршрутизация и восстановление"),
            style="MacSecondary.TLabel" if native_macos else "TLabel",
        ).grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Button(
            settings, text=tr("Исключения сайтов…"),
            style="MacCompact.TButton" if native_macos else "Ghost.TButton",
            command=self.exceptions,
        ).grid(row=3, column=0, sticky="ew", pady=(10, 7))
        self.btn_app_exclusions = ttk.Button(
            settings,
            text=tr("Исключения приложений…"),
            style="MacCompact.TButton" if native_macos else "Ghost.TButton",
            command=self.application_exclusions,
        )
        self.btn_app_exclusions.grid(row=4, column=0, sticky="ew", pady=(0, 7))
        if os.name != "nt":
            self.btn_app_exclusions.state(["disabled"])
        self.btn_restore = ttk.Button(
            settings, text=tr("Восстановить настройки сети"),
            style="MacSecondary.TButton" if native_macos else "Ghost.TButton",
            command=self.restore_network,
        )
        self.btn_restore.grid(row=5, column=0, sticky="ew")

        portable_fallback = _portable_fallback_active()
        self.auto_var = tk.BooleanVar(
            value=False if portable_fallback else self._autostart_enabled()
        )
        self.autostart_check = ttk.Checkbutton(
            settings,
            text=_autostart_label(),
            variable=self.auto_var,
            command=self._toggle_autostart,
            style="Mac.TCheckbutton" if native_macos else "Brand.TCheckbutton",
        )
        self.autostart_check.grid(row=6, column=0, sticky="w", pady=(18, 0))
        if portable_fallback:
            self.autostart_check.state(["disabled"])
        maintenance_help = ttk.Label(
            settings,
            text=tr("Сервисные действия вынесены с Главной, чтобы ежедневное подключение оставалось простым."),
            justify="left", wraplength=600,
            style="MacFooter.TLabel" if native_macos else "TLabel",
        )
        maintenance_help.grid(row=7, column=0, sticky="ew", pady=(9, 0))
        self._fit_desktop_wrap(maintenance_help)
        footer_text = (
            "Arvectum · %s · arvectum.com" % APP_VERSION
            if native_macos
            else "ARVECTUM  ·  %s  ·  arvectum.com" % APP_VERSION
        )
        ttk.Label(
            settings,
            text=footer_text,
            style="MacFooter.TLabel" if native_macos else "TLabel",
        ).grid(row=8, column=0, sticky="w", pady=(14, 0))

    def _desktop_profile_summary(self):
        configured = [
            item for item in (core.load_settings().get("upstream") or [])
            if str(item.get("host") or "").strip()
        ]
        if not configured:
            return tr("Профиль · не настроен")
        if len(configured) == 1:
            item = configured[0]
            return tr("Профиль · %s:%s") % (item.get("host"), item.get("port"))
        return tr("Профиль · Авто · %d прокси") % len(configured)

    def _apply_primary_action(self, view):
        can_off = bool(view.get("can_off"))
        can_on = bool(view.get("can_on"))
        restore_primary = bool(view.get("restore_primary"))
        if restore_primary:
            text = tr("Восстановить сеть")
            command = self.restore_network
            style = "MacPrimary.TButton" if self._mac_ui else "Mint.TButton"
            enabled = True
        elif can_off:
            text = tr("Отключить")
            command = self.off
            style = "MacSecondary.TButton" if self._mac_ui else "Navy.TButton"
            enabled = True
        elif can_on:
            text = tr("Подключиться")
            command = self.on
            style = "MacPrimary.TButton" if self._mac_ui else "Mint.TButton"
            enabled = True
        else:
            text = tr("Подключение недоступно")
            command = self.on
            style = "MacSecondary.TButton" if self._mac_ui else "Ghost.TButton"
            enabled = False
        self.btn_primary.configure(text=text, command=command, style=style)
        self.btn_primary.state(["!disabled"] if enabled else ["disabled"])

    def _set_window_icon(self):
        try:
            if os.name == "nt":
                ico = _asset_path("arvectum.ico")
                if ico:
                    self.root.iconbitmap(ico)
            if _is_macos():
                icon = _load_photo("arvectum-icon-macos.png")
            else:
                icon = _load_photo("arvectum-icon.png", "arvectum-icon.gif")
            if icon:
                self._images.append(icon)
                self.root.iconphoto(False, icon)
        except Exception:
            pass

    # -- статус -------------------------------------------------------------

    def _arm_wake_guard_from_gap(self, now, source):
        """Arm the macOS wake guard from any observed GUI event-loop gap."""
        if not self._mac_ui:
            self._ui_heartbeat_wall = now
            return False
        previous = self._ui_heartbeat_wall
        gap = max(0.0, now - previous)
        self._ui_heartbeat_wall = now
        if gap < MAC_WAKE_GUARD_GAP_SECONDS:
            return False
        self._mac_wake_guard_until = max(
            self._mac_wake_guard_until,
            now + MAC_WAKE_GUARD_WINDOW_SECONDS,
        )
        try:
            core.structured_log(
                "macOS wake UI guard armed after event-loop gap",
                event="proxy_gui.wake_guard.armed",
                gap_seconds=round(gap, 3),
                guard_seconds=MAC_WAKE_GUARD_WINDOW_SECONDS,
                source=str(source),
            )
        except Exception:
            pass
        return True

    def _schedule_wake_guard_expiry_refresh(self, now=None):
        """Re-evaluate recovery controls after a macOS wake protection window.

        Never schedule a raw refresh: a second sleep before this callback must
        re-arm the guard before the primary recovery button becomes available.
        Ordinary Off remains actionable according to current UI policy.
        """
        if not self._mac_ui:
            return
        if now is None:
            now = time.time()
        delay_ms = max(250, int(max(0.0, self._mac_wake_guard_until - now) * 1000) + 100)
        self.root.after(delay_ms, self._refresh_after_wake_guard)

    def _refresh_after_wake_guard(self):
        """Reconcile the GUI even when no focus/status event follows wake."""
        now = time.time()
        armed = self._arm_wake_guard_from_gap(now, "guard_expiry")
        if self._wake_destructive_guard_active(now):
            # A queued callback could run after another sleep: leave guarded
            # recovery controls disabled and extend their expiry timer.
            if armed:
                try:
                    self.refresh_status()
                except tk.TclError:
                    pass
            self._schedule_wake_guard_expiry_refresh(now)
            return
        try:
            core.structured_log(
                "macOS wake guard expired; updating recovery controls",
                event="proxy_gui.wake_guard.expired",
            )
        except Exception:
            pass
        if self._reconcile_pending_lifecycle("guard_expiry", now=now):
            return
        try:
            self.refresh_status()
        except tk.TclError:
            pass

    def _begin_lifecycle_action(self, action):
        self._lifecycle_action_pending = str(action)
        self._lifecycle_action_started_wall = time.time()

    def _clear_lifecycle_action(self, action=None):
        pending = getattr(self, "_lifecycle_action_pending", None)
        if action is not None and pending != action:
            return False
        self._lifecycle_action_pending = None
        self._lifecycle_action_started_wall = None
        return True

    def _reconcile_pending_lifecycle(self, source, now=None):
        """Recover the GUI if a lifecycle timer callback was lost across sleep/wake."""
        if not getattr(self, "_mac_ui", False):
            return False
        action = getattr(self, "_lifecycle_action_pending", None)
        if not action:
            return False
        if now is None:
            now = time.time()
        started = getattr(self, "_lifecycle_action_started_wall", None)
        if started is None:
            self._lifecycle_action_started_wall = now
            return False
        age = max(0.0, now - started)
        if age < MAC_LIFECYCLE_RECONCILE_GRACE_SECONDS:
            return False

        terminal = False
        try:
            running = core.is_running()
            restore_pending = core.network_restore_pending()
            if action == "start":
                terminal = bool(running and core.system_proxy_enabled())
            elif action in ("stop", "rollback"):
                terminal = bool(not running and not restore_pending)
        except Exception as exc:
            try:
                core.structured_log(
                    "macOS lifecycle watchdog state probe failed",
                    level="WARNING",
                    event="proxy_gui.lifecycle.watchdog_probe_failed",
                    action=str(action),
                    source=str(source),
                    age_seconds=round(age, 3),
                    error=repr(exc),
                )
            except Exception:
                pass
            return False

        expired = age >= MAC_LIFECYCLE_PENDING_MAX_SECONDS
        if not terminal and not expired:
            return False

        self._clear_lifecycle_action(action)
        try:
            core.structured_log(
                "macOS lifecycle watchdog reconciled stale GUI busy state",
                level="WARNING" if expired and not terminal else "INFO",
                event="proxy_gui.lifecycle.watchdog_reconciled",
                action=str(action),
                source=str(source),
                age_seconds=round(age, 3),
                terminal=bool(terminal),
                expired=bool(expired),
            )
        except Exception:
            pass
        self.refresh_status()
        return True

    def _ui_heartbeat(self):
        """Arm a short wake guard and recover stale lifecycle UI state."""
        now = time.time()
        armed = self._arm_wake_guard_from_gap(now, "heartbeat")
        if armed:
            self._schedule_wake_guard_expiry_refresh(now)
        reconciled = self._reconcile_pending_lifecycle("heartbeat", now=now)
        if armed and not reconciled and not getattr(self, "_lifecycle_action_pending", None):
            try:
                self.refresh_status()
            except tk.TclError:
                pass
        self.root.after(MAC_WAKE_GUARD_HEARTBEAT_MS, self._ui_heartbeat)

    def _wake_destructive_guard_active(self, now=None):
        if not self._mac_ui:
            return False
        if now is None:
            now = time.time()
        return bool(now < self._mac_wake_guard_until)

    def _block_destructive_wake_action(self, action):
        now = time.time()
        # Tk/AppKit may deliver a queued HID/button action before the first
        # root.after() heartbeat callback after wake. Detect the stale event
        # loop synchronously inside the destructive handler so a wake-generated
        # action cannot outrun the timer-based guard.
        self._arm_wake_guard_from_gap(now, "destructive_action")
        if not self._wake_destructive_guard_active(now):
            return False
        remaining = max(0.0, self._mac_wake_guard_until - now)
        try:
            core.structured_log(
                "blocked destructive GUI action during macOS wake guard",
                level="WARNING",
                event="proxy_gui.wake_guard.blocked",
                action=str(action),
                remaining_seconds=round(remaining, 3),
            )
        except Exception:
            pass
        self.refresh_status()
        self._schedule_wake_guard_expiry_refresh(now)
        return True

    def _refresh_status_on_focus(self, _event=None):
        """Reconcile GUI actions after lifecycle changes outside this window."""
        if getattr(self, "_lifecycle_action_pending", None):
            self._reconcile_pending_lifecycle("focus")
            return
        try:
            self.refresh_status()
        except tk.TclError:
            pass

    def _windows_status_poll(self):
        """Refresh upstream state while the Windows UI is open."""
        try:
            if not self.root.winfo_exists():
                return
            self.refresh_status()
            self.root.after(10000, self._windows_status_poll)
        except tk.TclError:
            return

    def refresh_status(self):
        running = core.is_running()
        enabled = core.system_proxy_enabled()
        pending = core.network_restore_pending()
        orphaned_pac = core.orphaned_arvectum_pac()
        stale_proxy = False
        if not running and not pending and not orphaned_pac:
            stale_proxy = core.stale_system_proxy()

        routing_health = None
        if os.name == "nt":
            from windows_windivert_controller import routing_session_health
            routing_health = routing_session_health(core, running)
        view = _final_status_view(
            routing_health=routing_health,
            running=running,
            enabled=enabled,
            pending=pending,
            orphaned_pac=orphaned_pac,
            stale_proxy=stale_proxy,
            platform_label=_platform_label(),
            transport_health=(
                core.read_transport_health() if os.name == "nt" and running
                else None
            ),
        )

        self.btn_doctor.state(["!disabled"])
        self.btn_restore.state(["!disabled"])
        if self._mac_ui:
            self.btn_restore.configure(
                style="MacPrimary.TButton" if view["restore_primary"] else "MacSecondary.TButton")
        elif view["restore_primary"]:
            self.btn_restore.configure(style="Mint.TButton")
        else:
            self.btn_restore.configure(style="Ghost.TButton")
        self.btn_orphan_pac.grid_remove()

        if self._mac_ui:
            display_labels = {
                "active": tr("Прокси подключён"),
                "upstream_unknown": tr("Проверка подключения"),
                "upstream_degraded": tr("Соединение нестабильно"),
                "upstream_unavailable": tr("Прокси недоступен"),
                "engine_only": tr("Прокси запущен, но не подключён"),
                "recovery_required": tr("Нужно восстановить сеть"),
                "orphaned_arvectum_pac": tr("Нужно восстановить настройки"),
                "diagnostics_required": tr("Требуется диагностика"),
                "off": tr("Прокси выключен"),
            }
            dot_colors = {
                "active": MINT,
                "upstream_unknown": "#FF9F0A",
                "upstream_degraded": "#FF9F0A",
                "upstream_unavailable": "#FF453A",
                "engine_only": "#FF9F0A",
                "recovery_required": "#FF9F0A",
                "orphaned_arvectum_pac": "#FF9F0A",
                "diagnostics_required": "#FF453A",
                "off": "#8E8E93",
            }
            self.chip.configure(text=display_labels.get(view["key"], view["label"]))
            if self._status_dot is not None:
                self._status_dot.configure(fg=dot_colors.get(view["key"], "#8E8E93"))
            self.status_hint.configure(text=view["hint"])
        else:
            self.chip.config(text="  %s  " % view["label"], bg=view["color"], fg=NAVY)
            self.status_hint.configure(text=view["hint"])
        self.status_hint.grid()

        if hasattr(self, "profile_summary"):
            self.profile_summary.configure(text=self._desktop_profile_summary())
        self._apply_primary_action(view)
        self.btn_check.state(["!disabled"] if view["can_check"] else ["disabled"])
        if self._wake_destructive_guard_active():
            self.btn_restore.state(["disabled"])
            if view["restore_primary"]:
                self.btn_primary.state(["disabled"])

        if view["show_orphan_action"]:
            self.btn_orphan_pac.state(["!disabled"])
            self.btn_orphan_pac.grid()

    # -- действия ------------------------------------------------------------

    def _maybe_prompt_recovery(self, attempt=0):
        if self._recovery_prompt_shown:
            return
        if core.is_running() or not core.network_restore_pending():
            return
        if _is_macos() and attempt < 3:
            # Immediately after wake/unlock, localhost protocol probes and
            # SystemConfiguration reads can be briefly unsettled. Do not offer
            # a destructive rollback from one transient observation.
            self.root.after(
                750, lambda: self._maybe_prompt_recovery(attempt + 1)
            )
            return
        self._recovery_prompt_shown = True
        if messagebox.askyesno(
                APP_NAME,
                tr("Предыдущий сеанс proxy завершился некорректно.\n\n"
                "Чтобы сеть не осталась с устаревшими настройками proxy, "
                "сначала нужно восстановить исходные настройки сети.\n\n"
                "Восстановить сеть сейчас?"),
                icon="warning"):
            self.restore_network(confirm=False)

    def on(self):
        if getattr(self, "_lifecycle_action_pending", None):
            return
        s = core.load_settings()
        ok = any((u.get("host") or "").strip() for u in s.get("upstream") or [])
        if not ok:
            messagebox.showwarning(APP_NAME, tr("Сначала укажи IP/порт/логин/пароль внешнего прокси в «Настройки прокси»."))
            self.settings()
            return
        if core.is_running():
            if core.system_proxy_enabled():
                self.refresh_status()
                return
            self._begin_lifecycle_action("start")
            self._set_busy(tr("Включение PAC…"), MINT_LIGHT)
            _run_headless("--start")
            self.root.after(250, self._after_start)
            return
        self._begin_lifecycle_action("start")
        self._set_busy(tr("Запуск…"), MINT_LIGHT)
        _run_headless("--start")
        # Фоновому процессу нужно время на запуск и открытие трёх сокетов.
        self.root.after(250, self._after_start)

    def _after_start(self, attempt=0):
        if getattr(self, "_lifecycle_action_pending", None) != "start":
            return
        ok = core.is_running() and core.system_proxy_enabled()
        if not ok and attempt < 40:
            self.root.after(250, lambda: self._after_start(attempt + 1))
            return
        self._clear_lifecycle_action("start")
        self.refresh_status()
        if ok:
            messagebox.showinfo(
                APP_NAME,
                tr("Прокси подключён.\nСистемные настройки прокси применены.\n\n"
                "Если отдельное приложение не подхватило новые настройки, "
                "полностью закройте его и запустите заново."))
        else:
            messagebox.showerror(APP_NAME, tr("Не удалось запустить прокси. Подробности в «Журнал»."))

    def off(self):
        if self._mac_ui:
            if self._off_confirmation_pending:
                return
            self._off_confirmation_pending = True
            try:
                core.structured_log(
                    "macOS Off confirmation requested",
                    event="proxy_gui.off.confirmation_requested",
                    delay_ms=MAC_OFF_CONFIRM_DELAY_MS,
                )
            except Exception:
                pass
            self.btn_primary.state(["disabled"])
            # Never create a modal confirmation from inside the same AppKit
            # mouseUp callback that activated the Off button. On macOS the
            # originating trackpad event can otherwise be delivered into the
            # newly-created modal and accept it before the user can see it.
            self.root.after(MAC_OFF_CONFIRM_DELAY_MS, self._confirm_macos_off)
            return
        self._execute_stop()

    def _confirm_macos_off(self):
        if not self._off_confirmation_pending:
            return
        self._off_confirmation_pending = False
        confirmed = messagebox.askyesno(
            APP_NAME,
            tr("Выключить прокси и восстановить исходные настройки сети?"),
            icon="warning",
            default="no",
        )
        try:
            core.structured_log(
                "macOS Off confirmation resolved",
                event=(
                    "proxy_gui.off.confirmed"
                    if confirmed
                    else "proxy_gui.off.cancelled"
                ),
            )
        except Exception:
            pass
        if not confirmed:
            self.refresh_status()
            return
        self._execute_stop()

    def _execute_stop(self):
        self._begin_lifecycle_action("stop")
        self._set_busy(tr("Остановка…"), SOFT_GRAY)
        _run_headless("--stop")
        self.root.after(250, self._after_stop)

    def _after_stop(self, attempt=0):
        if getattr(self, "_lifecycle_action_pending", None) != "stop":
            return
        still_active = core.is_running() or core.network_restore_pending()
        if still_active and attempt < 32:
            self.root.after(250, lambda: self._after_stop(attempt + 1))
            return
        self._clear_lifecycle_action("stop")
        self.refresh_status()
        if core.is_running():
            messagebox.showerror(APP_NAME, tr("Прокси-процесс не удалось остановить. Подробности в «Журнал»."))
        elif core.network_restore_pending():
            messagebox.showerror(
                APP_NAME,
                tr("Прокси остановлен, но настройки сети восстановлены не полностью. "
                "Не удаляйте приложение: нажмите «Восстановить настройки сети» ещё раз и проверьте «Журнал»."))
        else:
            messagebox.showinfo(APP_NAME, tr("Прокси выключен, исходные настройки сети восстановлены."))

    def restore_network(self, confirm=True):
        if getattr(self, "_lifecycle_action_pending", None):
            return
        if self._block_destructive_wake_action("rollback"):
            return
        msg = tr("Восстановить исходные настройки сети и остановить proxy?") if os.name != "nt" else tr("Восстановить исходные настройки сети Windows и остановить proxy?")
        if confirm and not messagebox.askyesno(
                APP_NAME,
                msg,
                icon="warning"):
            return
        self._begin_lifecycle_action("rollback")
        self._set_busy(tr("Восстановление сети…"), MINT_LIGHT)
        _run_headless("--rollback")
        self.root.after(250, self._after_restore_network)

    def clear_orphaned_pac(self):
        self._set_busy(tr("Удаление старого PAC…"), MINT_LIGHT)
        if core.clear_orphaned_arvectum_pac():
            self.refresh_status()
            messagebox.showinfo(
                APP_NAME,
                tr("Старый PAC Arvectum удалён. Остальные настройки системы не изменялись. "
                "Теперь можно снова включить прокси."))
        else:
            self.refresh_status()
            messagebox.showerror(
                APP_NAME,
                tr("Старый PAC не был удалён: состояние сети изменилось или ownership "
                "не удалось подтвердить. См. «Журнал»."))

    def _after_restore_network(self, attempt=0):
        if getattr(self, "_lifecycle_action_pending", None) != "rollback":
            return
        still_active = core.is_running() or core.network_restore_pending()
        if still_active and attempt < 32:
            self.root.after(250, lambda: self._after_restore_network(attempt + 1))
            return
        self._clear_lifecycle_action("rollback")
        self.refresh_status()
        if core.is_running():
            messagebox.showerror(APP_NAME, tr("Proxy-процесс всё ещё работает. См. «Журнал»."))
        elif core.network_restore_pending():
            messagebox.showerror(
                APP_NAME,
                tr("Восстановление сети не завершено. Файлы резервной копии сохранены; "
                "повторите восстановление и не удаляйте приложение до успешного результата."))
        else:
            messagebox.showinfo(APP_NAME, tr("Сеть восстановлена. Теперь можно снова включить прокси."))

    def _set_busy(self, text, color):
        if self._mac_ui:
            self.chip.configure(text=text)
            if self._status_dot is not None:
                self._status_dot.configure(fg=MINT)
        else:
            self.chip.config(text="  %s  " % text, bg=color, fg=NAVY)
        self.btn_primary.configure(text=text)
        buttons = [
            self.btn_primary, self.btn_check, self.btn_doctor,
            self.btn_restore, self.btn_orphan_pac,
        ]
        for b in buttons:
            b.state(["disabled"])

    # -- проверка -------------------------------------------------------------

    def check(self):
        url = self.check_url_var.get().strip()
        if not url:
            messagebox.showwarning(APP_NAME, tr("Укажи URL для проверки."))
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        self._set_busy(tr("Проверка соединения…"), MINT_LIGHT)
        threading.Thread(target=self._do_check, args=(url,), daemon=True).start()

    def _do_check(self, url):
        try:
            report = connection_test_module.run_connection_test(url)
        except Exception as exc:
            try:
                core.structured_log(
                    "connection test failed",
                    event="diagnostics.connection_test_failed",
                    error=repr(exc),
                )
            except Exception:
                pass

            def show_error():
                self.refresh_status()
                messagebox.showerror(
                    APP_NAME,
                    tr("Встроенная проверка соединения завершилась внутренней ошибкой. "
                    "Состояние сети не изменялось. Подробности сохранены в «Журнал»."),
                )

            self.root.after(0, show_error)
            return

        def show():
            self.refresh_status()
            text = connection_test_module.format_report(report)
            overall = report.get("overall", connection_test_module.FAIL)
            if overall == connection_test_module.FAIL:
                messagebox.showerror(APP_NAME, text)
            elif overall == connection_test_module.WARN:
                messagebox.showwarning(APP_NAME, text)
            else:
                messagebox.showinfo(APP_NAME, text)

        self.root.after(0, show)

    # -- диалоги ---------------------------------------------------------------

    def settings(self):
        settings = core.load_settings()
        dlg = SettingsDialog(self.root, settings)
        dlg.wait_window()
        if dlg.result:
            if not core.save_settings(dlg.result):
                messagebox.showerror(
                    APP_NAME,
                    tr("Не удалось безопасно сохранить настройки proxy. "
                    "Пароль не записан в открытом виде. Подробности в «Журнал»."))
                return
            self._maybe_restart_after_settings()

    def _maybe_restart_after_settings(self):
        if not core.is_running():
            return
        if self._block_destructive_wake_action("settings_restart"):
            return
        if messagebox.askyesno(
                APP_NAME,
                tr("Настройки сохранены. Прокси сейчас работает — перезапустить, чтобы применить?"),
                icon="question"):
            self._set_busy(tr("Перезапуск…"), MINT_LIGHT)
            _run_headless("--stop")
            self.root.after(250, self._restart_after_stop)
        else:
            self.root.after(250, self.refresh_status)

    def _restart_after_stop(self, attempt=0):
        if core.is_running():
            if attempt < 20:
                self.root.after(250, lambda: self._restart_after_stop(attempt + 1))
                return
            self.refresh_status()
            messagebox.showerror(APP_NAME, tr("Не удалось остановить старый процесс для перезапуска. См. «Журнал»."))
            return
        _run_headless("--start")
        self.root.after(250, self._after_start)

    def exceptions(self):
        ExceptionsDialog(self.root)
        self.refresh_status()

    def application_exclusions(self):
        dlg = ApplicationExclusionsDialog(self.root)
        dlg.wait_window()
        if dlg.result:
            self._maybe_restart_after_settings()
        self.refresh_status()

    def show_log(self):
        path = core.log_path()
        if os.path.exists(path):
            try:
                os.startfile(path) if os.name == "nt" else subprocess.run(["open", path])
            except Exception as e:
                messagebox.showerror(APP_NAME, tr("Не удалось открыть журнал: %s") % e)
        else:
            messagebox.showinfo(APP_NAME, tr("Журнал пока пуст."))

    def doctor(self):
        """Run read-only support-bundle diagnostics checks without blocking the Tk event loop."""
        self._set_busy(tr("Диагностика…"), MINT_LIGHT)
        threading.Thread(target=self._do_doctor, daemon=True).start()

    def _do_doctor(self):
        try:
            report = doctor_module.run_doctor()
        except Exception as exc:
            try:
                core.structured_log(
                    "doctor failed",
                    event="diagnostics.doctor_failed",
                    error=repr(exc),
                )
            except Exception:
                pass

            def show_error():
                self.refresh_status()
                messagebox.showerror(
                    APP_NAME,
                    tr("Автоматическая диагностика завершилась внутренней ошибкой. "
                    "Состояние сети не изменялось. Подробности сохранены в «Журнал»."))
            self.root.after(0, show_error)
            return

        def show_result():
            self.refresh_status()
            overall = report.get("overall", doctor_module.FAIL)
            counts = report.get("counts") or {}
            problem_checks = [
                item for item in report.get("checks") or []
                if item.get("status") != doctor_module.PASS
            ]
            title = {
                doctor_module.PASS: tr("Диагностика: локальных проблем не обнаружено."),
                doctor_module.WARN: tr("Диагностика: есть предупреждения."),
                doctor_module.FAIL: tr("Диагностика: требуется действие."),
            }.get(overall, tr("Диагностика завершена."))
            lines = [
                title,
                "PASS %s · WARN %s · FAIL %s" % (
                    counts.get(doctor_module.PASS, 0),
                    counts.get(doctor_module.WARN, 0),
                    counts.get(doctor_module.FAIL, 0),
                ),
            ]
            if overall == doctor_module.PASS:
                lines.extend([
                    "",
                    tr("Доступность внешнего proxy и целевого сайта здесь не проверяется."),
                    tr("Для end-to-end проверки используйте «Проверка соединения»."),
                ])
            if problem_checks:
                lines.append("")
                lines.append(tr("Проверки, требующие внимания:"))
                for item in problem_checks[:8]:
                    summary = str(item.get("summary") or "").strip()
                    if summary:
                        lines.append("[%s] %s — %s" % (
                            item.get("status"), item.get("id"), summary))
                    else:
                        lines.append("[%s] %s" % (item.get("status"), item.get("id")))
            actions = report.get("recommended_actions") or []
            if actions:
                lines.append("")
                lines.append(tr("Рекомендуемые действия:"))
                for action in actions[:5]:
                    lines.append("• %s" % action)
            text = "\n".join(lines)
            if overall == doctor_module.FAIL:
                messagebox.showerror(APP_NAME, text)
            elif overall == doctor_module.WARN:
                messagebox.showwarning(APP_NAME, text)
            else:
                messagebox.showinfo(APP_NAME, text)

        self.root.after(0, show_result)

    # -- автозапуск -------------------------------------------------------------

    def _autostart_run_value(self):
        """Return the per-user Run value.

        Missing is represented by ``None``. Any other registry read failure is
        an unknown ownership state and therefore raises: production autostart
        must never treat "unreadable" as "safe to overwrite".
        """
        if os.name != "nt":
            return None
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_RUN_PATH) as key:
                value, _ = winreg.QueryValueEx(key, AUTOSTART_RUN_VALUE)
                return str(value or "")
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise RuntimeError(
                tr("Не удалось безопасно прочитать запись автозапуска Windows: %s") % exc
            ) from exc

    def _autostart_run_is_ours(self, value=None):
        value = self._autostart_run_value() if value is None else value
        if not value:
            return False
        return core.is_owned_arvectum_start_command(value)

    def _write_autostart_run_value(self, command):
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, AUTOSTART_RUN_PATH) as key:
            winreg.SetValueEx(key, AUTOSTART_RUN_VALUE, 0, winreg.REG_SZ, command)

    def _delete_owned_autostart_run_value(self):
        """Delete the Run value only after a live ownership re-check."""
        if os.name != "nt":
            return False
        import winreg
        try:
            with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    AUTOSTART_RUN_PATH,
                    0,
                    winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
                try:
                    live, _ = winreg.QueryValueEx(key, AUTOSTART_RUN_VALUE)
                except FileNotFoundError:
                    return False
                live = str(live or "")
                if not self._autostart_run_is_ours(live):
                    return False
                winreg.DeleteValue(key, AUTOSTART_RUN_VALUE)
                return True
        except FileNotFoundError:
            return False

    def _autostart_task_xml(self):
        try:
            result = subprocess.run(
                ["schtasks", "/Query", "/TN", TASK_NAME, "/XML"],
                capture_output=True, text=True)
            if result.returncode != 0:
                return None
            return result.stdout or ""
        except Exception:
            return None

    def _autostart_task_is_ours(self, xml=None):
        """Prove legacy task ownership from an Exec action, not arbitrary XML text."""
        xml = self._autostart_task_xml() if xml is None else xml
        if not xml:
            return False
        try:
            import xml.etree.ElementTree as ET
            # Task XML is produced locally by Windows schtasks for a fixed task name;
            # it is not remote/user-supplied XML. Keep ElementTree dependency-free.
            root = ET.fromstring(xml)  # nosec B314
        except Exception:
            return False

        for element in root.iter():
            if element.tag.rsplit("}", 1)[-1] != "Exec":
                continue
            command = ""
            arguments = ""
            for child in list(element):
                local = child.tag.rsplit("}", 1)[-1]
                if local == "Command":
                    command = (child.text or "").strip()
                elif local == "Arguments":
                    arguments = (child.text or "").strip()
            if not command:
                continue
            command_line = subprocess.list2cmdline([command])
            if arguments:
                command_line += " " + arguments
            if core.is_owned_arvectum_start_command(command_line):
                return True
        return False

    def _autostart_enabled(self):
        if _is_macos():
            if macos_autostart_module is None:
                return False
            try:
                return bool(macos_autostart_module.is_autostart_enabled())
            except Exception as exc:
                try:
                    core.structured_log(
                        "macOS autostart state unreadable",
                        event="autostart.state_unknown",
                        error=repr(exc),
                    )
                except Exception:
                    pass
                return False
        # Current Windows versions use HKCU\\...\\Run: no elevation is required.
        # A provably-owned legacy task still counts as enabled until migrated.
        try:
            if self._autostart_run_is_ours():
                return True
        except Exception as exc:
            try:
                core.structured_log(
                    "autostart Run state unreadable",
                    event="autostart.state_unknown",
                    error=repr(exc),
                )
            except Exception:
                pass
        return self._autostart_task_is_ours()

    def _toggle_autostart(self):
        requested = bool(self.auto_var.get())
        ok = self._enable_autostart() if requested else self._disable_autostart()
        # A checkbutton flips before invoking command. Always re-read the real
        # owned state so a refused/partial operation cannot leave a lying UI.
        self.auto_var.set(self._autostart_enabled())
        return ok

    def _enable_autostart(self):
        if _is_macos():
            if macos_autostart_module is None:
                self.auto_var.set(False)
                messagebox.showerror(
                    APP_NAME,
                    tr("Компонент автозапуска macOS недоступен. Запускайте приложение вручную.")
                )
                return False
            try:
                target = macos_autostart_module.enable_autostart()
                if not macos_autostart_module.is_autostart_enabled(target):
                    raise RuntimeError(tr("LaunchAgent не прошёл проверку после записи"))
            except Exception as exc:
                self.auto_var.set(False)
                messagebox.showerror(
                    APP_NAME,
                    tr("Не удалось добавить Launcher в автозапуск macOS: %s") % exc
                )
                return False
            messagebox.showinfo(
                APP_NAME,
                tr("Arvectum Proxy Launcher будет запускаться при входе в macOS.")
            )
            return True

        settings = core.load_settings()
        configured = any((u.get("host") or "").strip() for u in settings.get("upstream") or [])
        if not configured:
            messagebox.showwarning(APP_NAME, tr("Сначала настройте внешний прокси, затем включайте автозапуск."))
            return False
        if _portable_fallback_active():
            self.auto_var.set(False)
            messagebox.showwarning(
                APP_NAME,
                tr("Автозапуск временно недоступен: Windows не запустила "
                "постоянную копию Launcher. Текущую portable-версию можно "
                "использовать вручную; не переносите её и не удаляйте, пока "
                "proxy работает.")
            )
            return False

        try:
            existing_run = self._autostart_run_value()
        except Exception as exc:
            self.auto_var.set(False)
            messagebox.showerror(APP_NAME, str(exc))
            return False

        if existing_run is not None and not self._autostart_run_is_ours(existing_run):
            self.auto_var.set(False)
            messagebox.showerror(
                APP_NAME,
                tr("Запись автозапуска Windows с именем ArvectumProxyLauncher уже "
                "принадлежит другой команде. Она не будет перезаписана."))
            return False

        existing_task = self._autostart_task_xml()
        if existing_task is not None and not self._autostart_task_is_ours(existing_task):
            self.auto_var.set(False)
            messagebox.showerror(
                APP_NAME,
                tr("Задача Windows с именем ArvectumProxyLauncher уже существует, "
                "но её Exec-действие не принадлежит Arvectum Proxy Launcher. "
                "Она не будет изменена или удалена."))
            return False

        try:
            target = _autostart_target()
            self._write_autostart_run_value(target)
            verified = self._autostart_run_value()
        except Exception as exc:
            if existing_run is None:
                try:
                    self._delete_owned_autostart_run_value()
                except Exception:
                    pass
            self.auto_var.set(False)
            messagebox.showerror(APP_NAME, tr("Не удалось включить автозапуск: %s") % exc)
            return False

        if verified != target or not self._autostart_run_is_ours(verified):
            if existing_run is None:
                try:
                    self._delete_owned_autostart_run_value()
                except Exception:
                    pass
            self.auto_var.set(False)
            messagebox.showerror(
                APP_NAME,
                tr("Windows не подтвердила точную запись автозапуска Launcher. "
                "Изменение отменено; запускайте приложение вручную и проверьте «Журнал»."))
            return False

        # Migrate a provably-owned legacy task only after the canonical Run
        # value has been written and read back successfully.
        if existing_task is not None and self._autostart_task_is_ours(existing_task):
            result = subprocess.run(
                ["schtasks", "/Delete", "/F", "/TN", TASK_NAME],
                capture_output=True,
                text=True,
            )
            still_owned = self._autostart_task_is_ours(self._autostart_task_xml())
            if result.returncode != 0 or still_owned:
                # If this operation introduced the Run value, remove it again
                # so a failed migration cannot create two startup paths.
                if existing_run is None:
                    try:
                        self._delete_owned_autostart_run_value()
                    except Exception:
                        pass
                messagebox.showerror(
                    APP_NAME,
                    tr("Каноническая запись Run создана, но старую задачу автозапуска "
                    "не удалось безопасно удалить. Новый Run откатан, если он был "
                    "создан сейчас. Проверьте права Task Scheduler и повторите."))
                return False

        messagebox.showinfo(APP_NAME, tr("Прокси будет запускаться автоматически при входе в Windows."))
        return True

    def _disable_autostart(self):
        if _is_macos():
            if macos_autostart_module is None:
                messagebox.showerror(APP_NAME, tr("Компонент автозапуска macOS недоступен."))
                return False
            target = macos_autostart_module.default_launchagent_path()
            if not os.path.exists(target):
                return True
            if not macos_autostart_module.is_autostart_enabled(target):
                messagebox.showerror(
                    APP_NAME,
                    tr("Файл LaunchAgent существует, но не принадлежит Arvectum. "
                    "Он не будет изменён или удалён.")
                )
                return False
            try:
                removed = macos_autostart_module.disable_autostart(target)
                if not removed or os.path.exists(target):
                    raise RuntimeError(tr("LaunchAgent остался после удаления"))
                return True
            except Exception as exc:
                messagebox.showerror(
                    APP_NAME,
                    tr("Не удалось выключить автозапуск macOS: %s") % exc
                )
                return False

        errors = []

        try:
            current = self._autostart_run_value()
            if self._autostart_run_is_ours(current):
                if not self._delete_owned_autostart_run_value():
                    errors.append(tr("owned Run-запись не была удалена"))
                else:
                    remaining = self._autostart_run_value()
                    if self._autostart_run_is_ours(remaining):
                        errors.append(tr("owned Run-запись осталась после удаления"))
        except Exception as exc:
            errors.append(tr("не удалось безопасно проверить/удалить Run: %s") % exc)

        # Do not return after Run cleanup: old releases may have both mechanisms.
        task_xml = self._autostart_task_xml()
        if task_xml is not None and self._autostart_task_is_ours(task_xml):
            result = subprocess.run(
                ["schtasks", "/Delete", "/F", "/TN", TASK_NAME],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                errors.append(tr("legacy-задачу Task Scheduler не удалось удалить"))
            elif self._autostart_task_is_ours(self._autostart_task_xml()):
                errors.append(tr("legacy-задача Task Scheduler осталась после удаления"))

        if errors:
            messagebox.showerror(
                APP_NAME,
                tr("Автозапуск выключен не полностью:\n• ") + "\n• ".join(errors) +
                tr("\n\nЧужие записи не изменялись. Проверьте «Журнал» и повторите операцию.")
            )
            return False
        return True

    # -- прочее --------------------------------------------------------------------

    def _maybe_first_run(self):
        s = core.load_settings()
        configured = any((u.get("host") or "").strip() for u in s.get("upstream") or [])
        if not configured:
            messagebox.showinfo(
                APP_NAME,
                tr("Укажи данные внешнего прокси: IP адрес, порт, логин и пароль."))
            self.settings()


def main():
    # Doctor is intentionally evaluated before portable self-handoff: the exit
    # code/report must describe the exact executable the operator invoked.
    if len(sys.argv) > 1 and sys.argv[1] in ("--doctor", "--doctor-json"):
        if sys.argv[1] == "--doctor":
            return doctor_module.main([])
        doctor_args = ["--json"]
        if len(sys.argv) > 2:
            doctor_args.extend(["--output", sys.argv[2]])
        return doctor_module.main(doctor_args)

    # A portable launch first tries the permanent Documents location.
    # If Windows refuses that handoff, the already-running portable GUI remains
    # a valid manual P0 fallback for the current session.
    if core.handoff_to_stable_copy(sys.argv[1:]):
        return 0
    handoff_error = core.self_heal_error()
    portable_fallback = _portable_fallback_active()
    if len(sys.argv) > 1 and sys.argv[1] in ("--start", "--stop", "--status", "--rollback"):
        sys.argv = [sys.argv[0], sys.argv[1]]
        return core.main()

    # Only the interactive GUI is single-instance. Service/doctor commands above
    # remain callable while the GUI is open. Acquire before Tk and before local
    # or network repair side effects so a duplicate launch is inert.
    instance = single_instance_module.WindowsSingleInstance()
    try:
        primary = instance.acquire()
    except Exception as exc:
        core._log("single-instance mutex acquisition failed: %s" % exc)
        return 1
    if not primary:
        try:
            instance.notify_existing(APP_NAME)
        finally:
            instance.close()
        return 0
    atexit.register(instance.close)

    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    if not core._ensure_local_files():
        return 1
    if portable_fallback:
        core._log(
            "portable fallback active; Run entries left unchanged because "
            "canonical execution was not confirmed"
        )
    else:
        core.repair_portable_run_entries()
    root = tk.Tk()
    if handoff_error:
        messagebox.showerror(
            APP_NAME,
            handoff_error + tr("\n\nLauncher оставлен открытым из текущей папки. "
            "Закройте старую копию приложения и повторите запуск."),
        )
    elif portable_fallback:
        messagebox.showwarning(
            APP_NAME,
            tr("Не удалось запустить постоянную копию Launcher в Documents.\n\n"
            "Текущая portable-версия продолжит работать в этом сеансе. "
            "Автозапуск временно отключён: запускайте этот EXE вручную.")
        )
    _app = Launcher(root)
    _poll_single_instance_activation(root, instance)
    root.mainloop()
    instance.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())