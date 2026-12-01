"""Physical loopback acceptance; does not use actual proxy settings or ports."""
import os, sys, subprocess, socket, threading
from pathlib import Path
import proxy_core as core
from routing_ownership import RoutingOwnershipStore
from windows_windivert_controller import WindowsWinDivertController
from windows_windivert_backend import WinDivertApplicationPlan

root=Path(sys.argv[1]).resolve()
assert root.name=="apl-0217-native-physical-smoke"
assert core.is_running() and core.system_proxy_enabled()
assert not core.load_application_exclusions()
assert not (Path(core.runtime_dir())/"windows_windivert_routing_ownership.json").exists()
assert (root/"selected.exe").read_bytes()==(root/"unselected.exe").read_bytes()

def run(family, crash=False):
    af=socket.AF_INET if family=="ipv4" else socket.AF_INET6
    addr="127.0.0.1" if af==socket.AF_INET else "::1"
    stop=threading.Event()
    listeners=[]
    threads=[]
    def listen(marker):
        server=socket.socket(af,socket.SOCK_STREAM)
        server.bind((addr,0));server.listen(4);server.settimeout(.2)
        listeners.append(server)
        def worker():
            while not stop.is_set():
                try: conn,_=server.accept()
                except socket.timeout: continue
                except OSError: return
                with conn:
                    conn.settimeout(3)
                    try:
                        conn.recv(4096)
                        body=(marker+"\n").encode("ascii")
                        conn.sendall(b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: "+str(len(body)).encode()+b"\r\n\r\n"+body)
                    except OSError: pass
        thread=threading.Thread(target=worker,daemon=True);threads.append(thread);thread.start()
        return server.getsockname()[1]
    proxy_port=listen("PROXY")
    direct_port=listen("DIRECT")
    assert proxy_port not in (8080,1080,8082) and direct_port not in (8080,1080,8082)
    store=RoutingOwnershipStore(str(root/(family+(".crash" if crash else "")+".journal.json")))
    assert not store.exists()
    controller=WindowsWinDivertController(store)
    def client(name,expected):
        p=subprocess.run([str(root/(name+".exe")),"client",str(proxy_port),family],capture_output=True,text=True,timeout=8)
        assert p.returncode==(0 if expected=="DIRECT" else 30) and "CLIENT_RESULT="+expected in p.stdout, (family,name,p.returncode,p.stdout[-200:],p.stderr[-200:])
        print(f"{family} {name} {expected} PASS",flush=True)
    owner=None
    try:
        client("selected","PROXY")
        plan=WinDivertApplicationPlan("physical."+family,"physical."+family,str(root/"selected.exe"),proxy_port)
        # Keep listeners in the independent observer so owner death can be
        # distinguished from loss of the listening endpoint itself.
        if crash:
            owner=subprocess.Popen([sys.executable,"-B","-c","import time; time.sleep(60)"])
        state=controller.activate([plan],proxy_pid=owner.pid if owner else os.getpid(),direct_listener_port=direct_port)
        assert state.phase=="applied"
        print(f"{family} apply PASS",flush=True)
        client("selected","DIRECT")
        client("unselected","PROXY")
        if crash:
            owner.kill()
            owner.wait(timeout=5)
            # No restore RPC until the service's autonomous handle cleanup
            # has been demonstrated by an actual selected-client response.
            import time
            deadline=time.monotonic()+10
            while True:
                result=subprocess.run([str(root/"selected.exe"),"client",str(proxy_port),family],
                                      capture_output=True,text=True,timeout=3)
                if result.returncode==30 and "CLIENT_RESULT=PROXY" in result.stdout:
                    break
                if time.monotonic()>=deadline:
                    raise RuntimeError("autonomous route cleanup not verified")
                time.sleep(.25)
            assert store.load().phase=="applied"
            print(f"{family} owner death autonomous cleanup PASS",flush=True)
        assert controller.restore()
        assert not store.exists()
        print(f"{family} restore PASS",flush=True)
        client("selected","PROXY")
    finally:
        try:
            if store.exists():
                assert controller.restore()
        finally:
            if owner and owner.poll() is None:
                owner.kill();owner.wait(timeout=5)
            stop.set()
            for server in listeners: server.close()
            for thread in threads: thread.join(1)
if len(sys.argv)!=3 or sys.argv[2] not in ("normal","crash"):
    raise SystemExit("usage: run_windows_windivert_physical_smoke.py FIXTURE_DIR normal|crash")
for family in ("ipv4","ipv6"):run(family,crash=sys.argv[2]=="crash")
assert core.is_running() and core.system_proxy_enabled()
print("PHYSICAL_WINDIVERT_SMOKE PASS",flush=True)
