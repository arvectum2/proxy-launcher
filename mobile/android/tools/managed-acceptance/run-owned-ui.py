"""Extended enabled UI smoke; fresh disposable build-enabled-ui APK, English locale."""
import runpy,time,re
from pathlib import Path
globals().update({k:v for k,v in runpy.run_path(str(Path(__file__).with_name('run-enabled-ui.py'))).items() if not k.startswith('__')})
def assert_environment():
    assert cmd('emu','avd','name').splitlines()[0].strip()=='apl_enabled_ui'
    assert cmd('shell','getprop','ro.kernel.qemu').strip()=='1'
    assert cmd('shell','getprop','ro.build.version.sdk').strip()=='36'
    info=cmd('shell','dumpsys','package',PACKAGE)
    assert 'android.permission.INTERNET: granted=true' not in info
    assert cmd('shell','pm','path',PACKAGE).startswith('package:')
def select_host(host):
    tap('⌄')
    labels=[n.get('text') for n in dump() if host in (n.get('text') or '')]
    assert len(labels)==1,host
    tap(labels[0])
def replace_field(index,value):
    edits=[n for n in dump() if n.get('class')=='android.widget.EditText']
    xy=list(map(int,re.findall(r'\d+',edits[index].get('bounds'))))
    cmd('shell','input','tap',str((xy[0]+xy[2])//2),str((xy[1]+xy[3])//2))
    cmd('shell','input','keyevent','123',*(['67']*48))
    cmd('shell','input','text',value);cmd('shell','input','keyevent','4');time.sleep(.2)
def restart():
    cmd('shell','am','force-stop',PACKAGE)
    cmd('shell','am','start','-W','-n',LAUNCHER);time.sleep(.5)
def probe(phase):
    out=cmd('shell','am','instrument','-w','-r','-e','phase',phase,PACKAGE+'/ru.arvectum.proxylauncher.EnabledUiProbe')
    assert 'result=PASS:'+phase in out and 'INSTRUMENTATION_CODE: 0' in out,out
def owned_main():
    assert_environment()
    cmd('shell','am','start','-W','-n',LAUNCHER)
    tap('Profiles');tap('+ New');field('E.g. Primary','A%sanchor');field('proxy.example.com','anchor.invalid');field('8000','8080')
    tap('Auto protocol');tap('HTTP/HTTPS (CONNECT)');tap('Priority for Auto mode');tap('Save')
    tap('HTTPS subscription');tap('SAVE URL');field('https://','https://example.com/apl-owned-fixture');tap('SAVE URL');tap('1. example.com');tap('Download')
    assert any('edit.invalid:8181' in (n.get('text') or '') and 'delete.invalid:8182' in (n.get('text') or '') for n in dump())
    saved()
    restart();tap('Profiles');select_host('edit.invalid:8181');tap('Edit')
    replace_field(0,'Z%sedited');replace_field(4,'changed-fixture')
    tap('Save')
    assert visible('Detach profile')
    assert node('CONFIRM').get('enabled')=='false'
    tap('I understand that the previous undo will no longer be available.');saved()
    report('ui_owned_edit')
    select_host('A anchor');subscription('Delete profile?')
    labels=[n.get('text') for n in dump() if 'delete.invalid:8182' in (n.get('text') or '')]
    assert len(labels)==1
    tap(labels[0]);assert visible('Remove');saved()
    report('ui_owned_delete')
    restart();tap('Profiles');tap('⌄')
    assert any('Z edited' in (n.get('text') or '') for n in dump())
    assert not any('delete.invalid' in (n.get('text') or '') for n in dump())
    cmd('shell','input','keyevent','4')
    cmd('shell','am','force-stop',PACKAGE);probe('seed')
    report('ui_restart_persistence')
    restart();tap('Profiles');tap('HTTPS subscription')
    assert visible('Storage recovery')
    assert visible('The previous state is verified. Confirmation removes the blocker without changing profiles.')
    saved()
    cmd('shell','am','force-stop',PACKAGE);probe('verify');report('ui_recovery_exact_before')
    probe('unknown');restart();tap('Profiles');tap('HTTPS subscription')
    assert visible('Storage recovery must be checked. Do not repeat the operation until checked.')
    assert not visible('CONFIRM')
    cmd('shell','am','force-stop',PACKAGE);probe('verify-unknown');report('ui_recovery_unknown_blocked')
    print('result=PASS',flush=True)
if __name__=='__main__':owned_main()
