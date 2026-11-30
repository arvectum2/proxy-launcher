"""Windows physical routing: synthetic local upstream, no live config mutations."""
import hashlib, os, socket, subprocess, sys, threading
from contextlib import ExitStack
from pathlib import Path
from unittest import mock
import proxy_core as c
import application_runtime as runtime
from routing_ownership import RoutingOwnershipStore
from windows_windivert_controller import WindowsWinDivertController
from windows_windivert_backend import WinDivertApplicationPlan

def main(root):
    assert root.name == "apl-0217-controlled-upstream"
    assert c.is_running() and c.system_proxy_enabled()
    live_pid=c._read_pid()["pid"]
    assert not c.load_application_exclusions()
    assert not Path(runtime._windows_windivert_routing_ownership_path()).exists()
    assert (root/"selected.exe").read_bytes()==(root/"unselected.exe").read_bytes()
    journal=RoutingOwnershipStore(str(root/"fixture.journal.json"))
    assert not journal.exists()
    controller=WindowsWinDivertController(journal)
    events=[]
    errors=[]
    stop=threading.Event()
    servers=[]
    threads=[]
    engine=None
    def headers(conn):
        data=b""
        while b"\r\n\r\n" not in data:
            part=conn.recv(4096)
            if not part:raise RuntimeError("early close")
            data+=part
            assert len(data)<16384
        return data
    def listen(addr, role):
        s=socket.socket()
        s.bind((addr,0));s.listen(4);s.settimeout(.25)
        servers.append(s)
        def worker():
            while not stop.is_set():
                try:conn,_=s.accept()
                except socket.timeout:continue
                except OSError:return
                with conn:
                    try:
                        conn.settimeout(6)
                        data=headers(conn)
                        line=data.split(b"\r\n",1)[0]
                        if role=="UPSTREAM" and line.startswith(b"CONNECT "):
                            assert line==f"CONNECT 127.0.0.2:{origin_port} HTTP/1.1".encode()
                            assert b"Proxy-Authorization: Basic Og==" in data
                            events.append("UPSTREAM CONNECT")
                            conn.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                            data=headers(conn);line=data.split(b"\r\n",1)[0]
                            assert line==b"GET /fixture HTTP/1.1"
                        elif role=="UPSTREAM":
                            assert line==f"GET http://127.0.0.2:{origin_port}/fixture HTTP/1.1".encode()
                            assert b"Proxy-Authorization: Basic Og==" in data
                            events.append("UPSTREAM HTTP")
                        else:
                            assert line==b"GET /fixture HTTP/1.1"
                            assert b"Proxy-Authorization:" not in data
                            events.append("ORIGIN")
                        body=role.encode()
                        conn.sendall(b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: "+str(len(body)).encode()+b"\r\n\r\n"+body)
                    except Exception as exc:
                        errors.append(type(exc).__name__)
        t=threading.Thread(target=worker,daemon=True)
        threads.append(t);t.start()
        return s.getsockname()[1]
    try:
        origin_port=listen("127.0.0.2","ORIGIN")
        upstream_port=listen("127.0.0.1","UPSTREAM")
        with ExitStack() as stack:
            # Redirect only state/diagnostic persistence, not routing logic.
            stack.enter_context(mock.patch.object(c,"runtime_dir",return_value=str(root)))
            stack.enter_context(mock.patch.object(c,"no_proxy_path",return_value=str(root/"empty-no-proxy.txt")))
            stack.enter_context(mock.patch.object(c,"_log"))
            stack.enter_context(mock.patch.object(c,"structured_log"))
            assert not c.host_bypasses_proxy("127.0.0.2")
            engine=c.ProxyCore({"upstream":[{"host":"127.0.0.1","port":upstream_port}],
                                "local_http_port":0,"local_socks_port":0,"local_pac_port":0})
            assert engine.start()[0]
            http_port=engine._socks[0].getsockname()[1]
            ok,_,direct_port=engine.start_direct_listener();assert ok
            assert len({http_port,direct_port,origin_port,upstream_port,8080,8082,1080})==7
            plan=WinDivertApplicationPlan("controlled-selected","controlled-selected",str(root/"selected.exe"),http_port)
            def client(name,tunnel,expected):
                before=len(events)
                args=[str(root/(name+".exe")),"--noproxy","never-match.invalid","--proxy",f"http://127.0.0.1:{http_port}","--connect-timeout","5","--max-time","10","--silent","--show-error"]
                if tunnel:args.append("--proxytunnel")
                args.append(f"http://127.0.0.2:{origin_port}/fixture")
                result=subprocess.run(args,capture_output=True,timeout=12)
                assert result.returncode==0 and not result.stderr and result.stdout==expected.encode(),(name,tunnel,result.returncode,result.stdout[:80])
                assert events[before:]==[("UPSTREAM CONNECT" if tunnel else "UPSTREAM HTTP") if expected=="UPSTREAM" else "ORIGIN"],events[before:]
                assert not errors,errors
                print(name,"CONNECT" if tunnel else "HTTP",expected,"PASS",flush=True)
            for tunnel in (False,True):client("selected",tunnel,"UPSTREAM")
            assert controller.activate([plan],proxy_pid=os.getpid(),direct_listener_port=direct_port).phase=="applied"
            for tunnel in (False,True):
                client("selected",tunnel,"ORIGIN")
                client("unselected",tunnel,"UPSTREAM")
            assert controller.restore() and not journal.exists()
            for tunnel in (False,True):client("selected",tunnel,"UPSTREAM")
    finally:
        try:
            if journal.exists():assert controller.restore()
        finally:
            if engine:engine.stop()
            stop.set()
            for s in servers:s.close()
            for t in threads:t.join(1)
    assert c.is_running() and c._read_pid()["pid"]==live_pid and c.system_proxy_enabled()
    assert not journal.exists() and not errors
    print("CONTROLLED_UPSTREAM PASS",flush=True)
if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())
