import os,sys,tkinter as tk
from pathlib import Path
from unittest import mock
import proxy_gui as gui
import proxy_core as core
root=Path(sys.argv[1]).resolve()
assert root.name=="apl-0217-native-physical-smoke"
p=root/"gui-fixture-exclusions.json"
assert not p.exists()
assert core.application_exclusion_capability(sys.platform).get("live_enforcement_supported")
window=tk.Tk();window.withdraw();gui.setup_brand(window)
try:
    with mock.patch.object(core,"app_exclusions_path",return_value=str(p)), \
         mock.patch.object(core,"_log"), \
         mock.patch.object(gui.messagebox,"showerror") as errors, \
         mock.patch.object(gui.filedialog,"askopenfilename",return_value=str(root/"selected.exe")):
        d=gui.ApplicationExclusionsDialog(window)
        window.update_idletasks()
        assert d.listbox.size()==0
        d._add();d._add()
        assert d.listbox.size()==1
        d._save()
        assert d.result and len(core.load_application_exclusions())==1
        print("actual Tk add/dedupe/save PASS",flush=True)
        d=gui.ApplicationExclusionsDialog(window)
        assert d.listbox.size()==1
        d.listbox.selection_set(0);d._remove()
        assert d.listbox.size()==0
        d._save()
        assert d.result and core.load_application_exclusions()==()
        print("actual Tk reload/remove/save PASS",flush=True)
        d=gui.ApplicationExclusionsDialog(window);d._add()
        p.write_bytes(b"invalid concurrent snapshot")
        d._save()
        assert not d.result and p.read_bytes()==b"invalid concurrent snapshot"
        d.destroy()
        print("actual Tk stale snapshot refused PASS",flush=True)
        d=gui.ApplicationExclusionsDialog(window)
        assert d._loaded_identities is None
        d._add();d._save()
        assert not d.result and p.read_bytes()==b"invalid concurrent snapshot"
        d.destroy()
        assert errors.call_count==3
        print("actual Tk corrupt snapshot refused PASS",flush=True)
finally:
    window.destroy()
    p.unlink(missing_ok=True)
print("GUI_FIXTURE PASS",flush=True)
