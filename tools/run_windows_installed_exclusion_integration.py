import hashlib,json,os,socket,subprocess,sys,threading,time,tkinter as tk
from pathlib import Path
from unittest import mock
import proxy_core as c, proxy_gui as gui, application_runtime as runtime
from routing_ownership import RoutingOwnershipStore

root=Path(sys.argv[1]).resolve()
assert root.name=="integration" and root.parent.name=="apl-0217-exact-61336f62"
exe=Path(os.environ["LOCALAPPDATA"])/"Programs/ArvectumProxyLauncher/Arvectum Proxy Launcher.exe"
assert hashlib.sha256(exe.read_bytes()).hexdigest()=="ac06ba1ca233e70e857a674afc26be037c93bb5621223d2bfb9d0ddfb2154438"
p=Path(c.app_exclusions_path())
journal=RoutingOwnershipStore(runtime._windows_windivert_routing_ownership_path())
assert c.is_running() and c.system_proxy_enabled() and c.system_proxy_disable_preflight()
assert not p.exists() and not c.load_application_exclusions() and not journal.exists()
assert c.host_bypasses_proxy("127.0.0.1")
assert (root/"selected.exe").read_bytes()==(root/"unselected.exe").read_bytes()
def wait(label,fn,limit=15):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        if fn():return
        time.sleep(.25)
    raise RuntimeError(label)
def stop():
    if c.is_running():
        assert subprocess.run([str(exe),"--stop"],timeout=20).returncode==0
    wait("network not restored",lambda:not c.is_running() and not c.system_proxy_enabled() and not c.network_restore_pending() and not c.proxy_listener_active() and not journal.exists())
def start():
    subprocess.Popen([str(exe),"--start"],cwd=exe.parent)
    wait("single start not active",lambda:c.is_running() and c.system_proxy_enabled() and c.proxy_listener_active(),20)
def sockets(pid):
    command=f"@(Get-NetTCPConnection -OwningProcess {pid} -ErrorAction SilentlyContinue | Select-Object LocalPort,RemotePort,State) | ConvertTo-Json -Compress"
    raw=subprocess.check_output(["powershell.exe","-NoProfile","-Command",command],timeout=10,encoding="utf-8").strip()
    data=json.loads(raw) if raw else []
    return data if isinstance(data,list) else [data]
def listeners(pid):
    return {x["LocalPort"] for x in sockets(pid) if x["State"] in (2,"Listen")}
def request(name,expected,pid):
    server=socket.socket();server.bind(("127.0.0.1",0));server.listen(1);server.settimeout(8)
    port=server.getsockname()[1]
    ready=threading.Event();release=threading.Event();errors=[]
    def origin():
        try:
            with server.accept()[0] as conn:
                conn.settimeout(8);buf=b""
                while b"\r\n\r\n" not in buf:
                    part=conn.recv(4096)
                    if not part:raise RuntimeError("early close")
                    buf+=part
                    assert len(buf)<16384
                assert buf.startswith(b"GET /apl-fixture HTTP/")
                ready.set()
                assert release.wait(12)
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 11\r\nConnection: close\r\n\r\nAPL-FIXTURE")
        except Exception as e: errors.append(type(e).__name__)
    t=threading.Thread(target=origin,daemon=True);t.start()
    args=[str(root/(name+".exe")),"--noproxy","never-match.invalid","--proxy","http://127.0.0.1:8080","--connect-timeout","5","--max-time","18","--silent","--show-error",f"http://127.0.0.1:{port}/apl-fixture"]
    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        assert ready.wait(8),"origin did not receive request"
        entries=sockets(pid)
        active={x["LocalPort"] for x in entries if x["State"] in (5,"Established")}
        assert expected in active,(name,expected,sorted(active))
        # Only one fixture request at a time. Direct listener must have
        # no established connection for the unselected client.
        if expected==8080 and direct_port: assert direct_port not in active
        release.set()
        out,err=proc.communicate(timeout=8)
        assert proc.returncode==0 and out==b"APL-FIXTURE" and not err
        print(name,"accepted listener",expected,"payload PASS",flush=True)
    finally:
        release.set()
        if proc.poll() is None:proc.kill();proc.wait(timeout=5)
        server.close();t.join(2)
    assert not errors,errors
fixture_bytes=None
direct_port=None
try:
    stop()
    w=tk.Tk();w.withdraw();gui.setup_brand(w)
    try:
        with mock.patch.object(gui.filedialog,"askopenfilename",return_value=str(root/"selected.exe")),mock.patch.object(gui.messagebox,"showerror") as err:
            d=gui.ApplicationExclusionsDialog(w);d._add();d._save()
            assert d.result and not err.called
    finally:w.destroy()
    ids=c.load_application_exclusions();assert len(ids)==1 and ids[0].executable_path.lower()==str(root/"selected.exe").lower()
    fixture_bytes=p.read_bytes()
    print("Tk source dialog saved real single fixture rule PASS",flush=True)
    start()
    assert journal.load().phase=="applied"
    pid=c._read_pid()["pid"]
    extra=listeners(pid)-{8080,1080,8082}
    assert len(extra)==1,extra
    direct_port=extra.pop()
    request("selected",direct_port,pid)
    request("unselected",8080,pid)
    print("Installed native engine exact selected/unselected path PASS",flush=True)
finally:
    if fixture_bytes is not None:
        stop()
        assert p.read_bytes()==fixture_bytes,"foreign exclusions change"
        p.unlink()
        assert not journal.exists()
        start()
        assert not p.exists() and not c.load_application_exclusions()
        print("Original exclusion absence restored, ordinary worker running PASS",flush=True)
    elif not c.is_running() and not p.exists():
        start()
assert c.is_running() and c.system_proxy_enabled() and not journal.exists()
print("INTEGRATION PASS",flush=True)
