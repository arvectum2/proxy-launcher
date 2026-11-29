"""Run all bounded production-service cases on an explicitly disposable named API36 AVD.
Use APKs built by build.py OUT CI_PRIVATE_APK SHA256 --service. Removes only fixture apps.
Never use an existing device or grant consent through adb/appops.
"""
import subprocess, sys
from pathlib import Path

ADB=Path.home()/'Library/Android/sdk/platform-tools/adb'
SERIAL='emulator-5580'
OWNER='ru.arvectum.apl.acceptance'
CLIENT=OWNER+'.client'

def cmd(*args):
    return subprocess.check_output([str(ADB),'-s',SERIAL,*map(str,args)],text=True,timeout=180)
def remove():
    for package in (CLIENT,OWNER):
        if 'package:'+package in cmd('shell','pm','list','packages',package).splitlines():
            assert 'Success' in cmd('uninstall',package)
def check_target():
    assert cmd('emu','avd','name').splitlines()[0].strip()=='apl_native_service'
    assert cmd('shell','getprop','ro.kernel.qemu').strip()=='1'
    assert cmd('shell','getprop','ro.build.version.sdk').strip()=='36'
def install(root):
    check_target();remove()
    assert 'Success' in cmd('install',root/'acceptance.apk')
    assert 'Success' in cmd('install',root/'client.apk')
def run(phase):
    check_target()
    result=cmd('shell','am','instrument','-w','-r','-e','phase',phase,OWNER+'/.NativeServiceProbe')
    print(phase, result,flush=True)
    assert 'INSTRUMENTATION_RESULT: result=PASS\n' in result.replace('\r','')
    assert 'INSTRUMENTATION_CODE: 0' in result
    expected={'normal':9,'revoke':9,'auto':10,'live':12,'livefault':9,'reconnect':14,'livebefore':11,'liveafter':12,'abrupt':8,'ackkill':13,'unacknowledged':3,'pending':10,'fresh':1}[phase]
    assert sum(line.startswith('INSTRUMENTATION_RESULT: service_') and line.endswith('=PASS') for line in result.splitlines())==expected
if __name__=='__main__':
    assert len(sys.argv)==2
    root=Path(sys.argv[1]).resolve()
    assert all((root/name).is_file() for name in ('acceptance.apk','client.apk','ProxyVpnService.kt'))
    check_target()
    try:
        for phase in ('normal','revoke','auto','live','livefault','reconnect','livebefore','liveafter','abrupt','ackkill','unacknowledged','pending'):
            install(root);run(phase)
        run('fresh')
    finally:
        check_target();remove()
