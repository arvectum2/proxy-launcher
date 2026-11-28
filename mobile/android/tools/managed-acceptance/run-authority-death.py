"""Actual default-process death in the disposable owner APK, observed by :worker and host.
Uses the --service fixture (no network access needed for this test).
Seeds via instrumentation, launches a separate activity/worker without instrumentation, then verifies in a fresh process.
"""
import runpy,sys,time,subprocess
from pathlib import Path

m=runpy.run_path(str(Path(__file__).with_name('run-native-service.py')))
cmd=m['cmd'];check_target=m['check_target'];remove=m['remove'];OWNER=m['OWNER']
def main():
    assert len(sys.argv)==2
    root=Path(sys.argv[1]).resolve()
    assert (root/'VpnProfileStore.kt').is_file() and (root/'acceptance.apk').is_file()
    check_target();remove()
    try:
        assert 'Success' in cmd('install',root/'acceptance.apk')
        first=cmd('shell','am','instrument','-w','-r','-e','phase','seed',OWNER+'/.AuthorityDeathProbe')
        assert 'INSTRUMENTATION_RESULT: result=PASS:seed' in first and 'INSTRUMENTATION_CODE: 0' in first
        # No instrumentation is active when the provider is terminated.
        cmd('shell','am','start','-n',OWNER+'/.AuthorityDeathActivity')
        deadline=time.monotonic()+20
        result=''
        while time.monotonic()<deadline:
            try:
                result=cmd('shell','run-as',OWNER,'cat','files/death-observer-result').strip()
            except subprocess.CalledProcessError:
                pass
            if result:break
            time.sleep(.5)
        assert result=='PASS',result
        # The fresh verifier must see the actual authority PID death record.
        final=cmd('shell','am','instrument','-w','-r','-e','phase','verify',OWNER+'/.AuthorityDeathProbe')
        print(final,flush=True)
        assert 'INSTRUMENTATION_RESULT: result=PASS' in final and 'INSTRUMENTATION_CODE: 0' in final
        assert sum(line.startswith('INSTRUMENTATION_RESULT: authority_') and line.endswith('=PASS') for line in final.splitlines())==4
    finally:
        check_target();remove()
if __name__=='__main__':main()
