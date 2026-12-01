import hashlib,json,os,socket,subprocess,sys,threading,time,tkinter as tk
from pathlib import Path
from unittest import mock
import proxy_core as c, proxy_gui as gui, application_runtime as runtime
from routing_ownership import RoutingOwnershipStore
from windows_windivert_controller import WindowsWinDivertController, routing_session_health, _bounded_status
from windows_windivert_service_contract import build_status_request
import uuid,contextlib,io


root=Path(sys.argv[1]).resolve()
assert root.name=="session-loss-retry" and root.parent.name=="apl-0217-exact-e7a36116"
exe=Path(os.environ["LOCALAPPDATA"])/"Programs/ArvectumProxyLauncher/Arvectum Proxy Launcher.exe"
assert hashlib.sha256(exe.read_bytes()).hexdigest()=="f61aa6e89e5716fce3891a87448ff3fb60de201f7a2470c3aad8f74b28efd595"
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
def doctor(label, expected):
    report=root/(label+".json")
    subprocess.run([str(exe),"--doctor-json",str(report)],timeout=15)
    data=json.loads(report.read_text(encoding="utf-8-sig"))
    item=next(x for x in data["checks"] if x["id"]=="state.engine_proxy")
    assert data["overall"]==expected and item["status"]==expected,(data["overall"],item["status"])
    if expected=="FAIL":
        assert item["details"]["application_routing_health"]=="degraded"
    print(label,"Doctor",expected,flush=True)
def wait_marker(name,limit):
    wait(name,lambda:(root/name).exists(),limit)
wait_marker("supervisor-ready",130)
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
    controller=WindowsWinDivertController(journal)
    state=journal.load()
    assert controller.session_verified()
    for sid,digest in [(str(uuid.uuid4()),state.plan_digest),(state.session_id,"0"*64)]:
        resp=_bounded_status(controller.client,build_status_request(session_id=sid,plan_digest=digest))
        assert resp and resp["status"]=="error" and "applied_resources" not in resp
    assert journal.load()==state
    print("matching live status and foreign session/digest rejection PASS",flush=True)
    doctor("before","PASS")
    ready={"exclusions_sha":hashlib.sha256(fixture_bytes).hexdigest(),"journal_sha":hashlib.sha256(Path(journal.path).read_bytes()).hexdigest(),"worker_pid":pid,"session":state.session_id}
    (root/"fixture-ready.tmp").write_text(json.dumps(ready),encoding="ascii")
    (root/"fixture-ready.tmp").replace(root/"fixture-ready")
    wait_marker("service-dead",15)
    try:
        wait("worker did not latch loss",lambda:journal.load().phase=="restoring",8)
        assert c.is_running() and c._read_pid()["pid"]==pid and c.system_proxy_enabled()
        assert routing_session_health(c,True)=="degraded"
        assert not controller.session_verified()
        assert journal.load().session_id==state.session_id
        view=gui._final_status_view(True,True,True,False,False,routing_health="degraded")
        assert view["key"]=="routing_degraded" and not view["can_on"] and view["restore_primary"]
        with contextlib.redirect_stdout(io.StringIO()) as cli:
            c._cmd_status()
        assert "application exclusions: degraded" in cli.getvalue()
        doctor("outage","FAIL")
        result=subprocess.run([str(exe),"--start"],timeout=8)
        assert result.returncode==1 and c._read_pid()["pid"]==pid and journal.load().phase=="restoring"
        assert not (root/"service-restored").exists()
        request("selected",8080,pid)
        print("service outage: durable restoring, degraded GUI view/CLI/Doctor, repeat start refused, actual fallback PASS",flush=True)
    finally:
        (root/"outage-observed").write_text("OBSERVED",encoding="ascii")
    wait_marker("service-restored",45)
    assert routing_session_health(c,True)=="degraded" and journal.load().phase=="restoring"
    print("new service does not silently reapply PASS",flush=True)
    stop();start()
    assert journal.load().session_id!=state.session_id
    assert routing_session_health(c,True)=="verified"
    pid=c._read_pid()["pid"]
    extra=listeners(pid)-{8080,1080,8082};assert len(extra)==1
    direct_port=extra.pop()
    request("selected",direct_port,pid);request("unselected",8080,pid)
    doctor("recovered","PASS")
    print("explicit restore and new verified session PASS",flush=True)

finally:
    if fixture_bytes is not None:
        if (root/"fixture-ready").exists() and not (root/"supervisor-finished").exists():
            (root/"outage-observed").write_text("CLEANUP",encoding="ascii")
            wait_marker("supervisor-finished",65)
        if (root/"service-dead").exists():
            assert (root/"service-restored").exists(),"service recovery failed"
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
doctor("final","PASS")
print("SESSION_LOSS_INTEGRATION PASS",flush=True)
