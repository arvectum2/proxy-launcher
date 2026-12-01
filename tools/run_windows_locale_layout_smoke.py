"""Interactive Windows source-Tk layout QA; no production state or actions.

Only screenshots of the fixture's own HWND, never the full desktop.
Run with an empty disposable output directory.
"""
import argparse
from contextlib import ExitStack
import ctypes
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from unittest.mock import patch

import desktop_i18n as i18n
import proxy_gui as gui
import proxy_core as core
import windows_windivert_controller as routing

ROOT=Path(__file__).resolve().parents[1]
LANGS=json.loads((ROOT/"localization/apl-locales.json").read_text(encoding="utf-8"))["languages"]
CAPTURE={"en","ru","de","ar","fa","ja","hi","zh-Hans"}

def descendants(w):
    for child in w.winfo_children():
        yield child
        yield from descendants(child)

def inspect(root):
    findings=[]
    for widget in descendants(root):
        if not widget.winfo_ismapped() or not isinstance(widget,(tk.Label,ttk.Label,ttk.Button,ttk.Checkbutton)):
            continue
        w,h=widget.winfo_width(),widget.winfo_height()
        rw,rh=widget.winfo_reqwidth(),widget.winfo_reqheight()
        if rw>w+3 or rh>h+3:
            findings.append(dict(widget=widget.winfo_class(),text=str(widget.cget("text")),
                                 actual=[w,h],required=[rw,rh]))
        # Some children may have natural size but be clipped by a parent.
        p=widget.master
        x=widget.winfo_rootx()-p.winfo_rootx()
        y=widget.winfo_rooty()-p.winfo_rooty()
        if x<0 or y<0 or x+w>p.winfo_width()+2 or y+h>p.winfo_height()+2:
            findings.append(dict(widget=widget.winfo_class(),text=str(widget.cget("text")),
                                 reason="outside parent",bounds=[x,y,w,h]))
    return findings

def run(output,capture=False):
    from PIL import ImageGrab
    if not output.is_dir() or any(output.iterdir()):
        raise ValueError("empty disposable output required")
    results=[]
    for lang in LANGS:
        with ExitStack() as stack:
            stack.enter_context(patch.object(i18n,"LANGUAGE",lang))
            stack.enter_context(patch.object(core,"load_settings",return_value={"upstream":[{"host":"proxy.example","port":3128}]}))
            for name,value in (("is_running",True),("system_proxy_enabled",True),
                               ("network_restore_pending",False),("orphaned_arvectum_pac",False),
                               ("read_transport_health","available")):
                stack.enter_context(patch.object(core,name,return_value=value))
            stack.enter_context(patch.object(routing,"routing_session_health",return_value="degraded"))
            stack.enter_context(patch.object(gui,"_portable_fallback_active",return_value=False))
            stack.enter_context(patch.object(gui.Launcher,"_autostart_enabled",return_value=False))
            root=tk.Tk()
            root.withdraw()
            root.title("APL disposable QA "+lang)
            root.attributes("-alpha",0.0)
            try:
                if lang in ("fa","ar","ur","he"):
                    root.option_add("*Label.justify","right")
                    root.option_add("*Label.anchor","e")
                    ttk.Style(root).configure("TLabel",anchor="e",justify="right")
                gui.setup_brand(root)
                app=object.__new__(gui.Launcher)
                app.root=root
                app._mac_ui=False
                app._status_dot=None
                app._build_classic_main()
                app.refresh_status()
                root.geometry("720x600+20+20")
                root.deiconify()
                root.update()
                if app.chip.cget("text").strip()!=i18n.tr("Application exclusions unverified"):
                    raise AssertionError("warning translation mismatch")
                if "disabled" in app.btn_primary.state():
                    raise AssertionError("restore action not available")
                for size in ("720x600","900x700"):
                    root.geometry(size+"+20+20")
                    root.update()
                    for index,tab in enumerate(app.navigation.tabs()):
                        app.navigation.select(tab)
                        root.update()
                        results.append(dict(locale=lang,size=size,tab=index,findings=inspect(root)))
                        if capture and lang in CAPTURE and size=="720x600" and index==0:
                            root.attributes("-alpha",1.0)
                            root.update()
                            hwnd=ctypes.windll.user32.GetParent(root.winfo_id())
                            img=ImageGrab.grab(window=hwnd)
                            if img.width<600 or img.height<400 or img.getbbox() is None:
                                raise RuntimeError("own window capture invalid")
                            img.save(output/(lang+".png"))
                            root.attributes("-alpha",0.0)
            finally:
                root.destroy()
    (output/"layout.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    issues=[x for x in results if x["findings"]]
    print("Locales",len(LANGS),"mapped tab-size cases",len(results),"flagged cases",len(issues))
    for x in issues[:20]:
        print(json.dumps(x,ensure_ascii=True))
    print("Target-window screenshots",len(list(output.glob("*.png"))))
    if issues:
        raise SystemExit("layout clipping detected")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path)
    p.add_argument("--capture",action="store_true")
    args=p.parse_args()
    run(args.output,args.capture)
