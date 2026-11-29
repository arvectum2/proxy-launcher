"""Disposable AVD only: seed consent, then observe real live authority death outside instrumentation."""
import runpy,sys,time,subprocess
from pathlib import Path
m=runpy.run_path(str(Path(__file__).with_name('run-native-service.py')))
cmd=m['cmd'];owner=m['OWNER'];check=m['check_target'];remove=m['remove']
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('usage: run-live-authority.py BUILD')
    root=Path(sys.argv[1]).resolve()
    check()
    try:
        m['install'](root)
        result=cmd('shell','am','instrument','-w','-r','-e','phase','authorityseed',owner+'/.NativeServiceProbe')
        print(result,flush=True)
        if 'INSTRUMENTATION_RESULT: result=PASS:seed' not in result or 'INSTRUMENTATION_CODE: 0' not in result: raise RuntimeError('seed failed')
        print(cmd('shell','am','start','-n',owner+'/.LiveAuthorityObserver'),flush=True)
        until=time.monotonic()+120
        while time.monotonic()<until:
            try:
                result=cmd('shell','run-as',owner,'cat','files/live-authority-result').strip()
            except subprocess.CalledProcessError:
                time.sleep(2);continue
            if result:
                print(result,flush=True)
                if result!='PASS:payload,authority_pid,terminal_cleanup,durable_state,no_replay,reconcile':raise RuntimeError(result)
                break
        else: raise TimeoutError('observer result missing')
    finally:
        check();remove()
