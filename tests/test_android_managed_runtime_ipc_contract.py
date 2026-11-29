from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ANDROID=Path(__file__).resolve().parents[1]/'mobile/android'
BASE=ANDROID/'app/src/main/java/ru/arvectum/proxylauncher'
IPC=(BASE/'storage/VpnProfileStore.kt').read_text()
VPN=(BASE/'tunnel/ProxyVpnService.kt').read_text()
STORE=(BASE/'storage/SecureProfileStore.kt').read_text()
NS='{http://schemas.android.com/apk/res/android}'

class RuntimeIpcContract(unittest.TestCase):
    def test_single_authoritative_writer(self):
        self.assertNotIn('SecureProfileStore(',VPN)
        self.assertNotIn('getSharedPreferences',VPN)
        self.assertIn('requireProfileWriterProcess(it); it.getSharedPreferences',STORE)
        self.assertIn('name == context.packageName',IPC)
        self.assertLess(VPN.index('ManagedVpnProcessLease.enter'),VPN.index('store = VpnProfileStore(this)'))
        self.assertIn('synchronized(ManagedOrdinaryWriteGuard.monitor)',IPC)
        self.assertIn('managedBackend.read() == disk',STORE)
    def test_closed_same_uid_provider(self):
        for manifest in (ANDROID/'app/src/main/AndroidManifest.xml',ANDROID/'tools/managed-acceptance/AndroidManifest.xml'):
            nodes=[p for p in ET.parse(manifest).findall('application/provider') if p.get(NS+'name','').endswith('VpnProfileStoreProvider')]
            self.assertEqual(len(nodes),1)
            p=nodes[0]
            self.assertEqual(p.get(NS+'exported'),'false')
            self.assertEqual(p.get(NS+'grantUriPermissions'),'false')
            self.assertIsNone(p.get(NS+'process'))
            self.assertTrue(p.get(NS+'authorities').endswith('.vpnprofiles'))
        self.assertIn('Binder.getCallingUid() == Process.myUid()',IPC)
        self.assertIn('else -> error("Unknown profile IPC method")',IPC)
        self.assertIn('require(if (needsId)',IPC)
        self.assertIn('admit(extras,needsTime)',IPC)
        self.assertIn('MatrixCursor(PROFILE_COLUMNS',IPC)
        self.assertNotIn('"password"',re.search(r'private val PROFILE_COLUMNS = (.*)',IPC).group(1))
        self.assertIn('MAX_REPLY_BYTES',IPC)
        self.assertNotIn('MODE_MULTI_PROCESS',IPC)
    def test_runtime_failure_no_blind_retry(self):
        self.assertIn('throw VpnProfileStoreUnavailable()',IPC)
        self.assertIn('acquireUnstableContentProviderClient(uri)',IPC)
        self.assertNotIn('resolver.call(',IPC)
        self.assertIn('failed.set(true)',IPC)
        self.assertIn('future.get(remaining,TimeUnit.MILLISECONDS)',IPC)
        self.assertIn('operationLock.tryLock(queueBudget,TimeUnit.MILLISECONDS)',IPC)
        self.assertIn('deadline > now',IPC)
        self.assertIn('session >= newestSession',IPC)
        self.assertIn('private fun failStorage()',VPN)
        fail=VPN.split('private fun failStorage()',1)[1].split('private fun failStart',1)[0]
        self.assertNotIn('store.',fail.replace('store.invalidate()',''))
        self.assertIn('shutdownEngineSilently()',fail)
        self.assertIn('terminateVpnProcess()',fail)
        self.assertIn('require(loadProfileMetadata(id) != null && atMs >= 0)',STORE)
    def test_actual_fixture_checks_cross_process_state(self):
        probe=(ANDROID/'tools/managed-acceptance/Probe.kt').read_text()
        for case in ('ipc_writer_process_guard','ipc_runtime_fields','ipc_ordinary_edit_and_runtime_writes','ipc_managed_commit_after_exit','ipc_protocol_rejects_invalid','ipc_marker_blocks_writer'):
            self.assertIn(case,probe)
        self.assertIn('runCatching { SecureProfileStore(this) }.isFailure',probe)
        self.assertIn('ManagedCrashTransaction.Outcome.APPLIED',probe)

    def test_capacity_fixture_verifies_every_metadata_row(self):
        probe=(ANDROID/'tools/managed-acceptance/Probe.kt').read_text()
        self.assertIn('rows.size==2048',probe)
        self.assertIn('rows.map {it.id}.toSet().size==2048',probe)
        self.assertIn('rows.sumOf {it.name.length}>2_800_000',probe)
        self.assertIn('ipc_capacity_2048',probe)
        self.assertIn('check(disk.matches(baseline))',probe)

    def test_authority_death_fixture_has_independent_observer(self):
        build=(ANDROID/'tools/managed-acceptance/build.py').read_text()
        probe=(ANDROID/'tools/managed-acceptance/Probe.kt').read_text()
        runner=(ANDROID/'tools/managed-acceptance/run-authority-death.py').read_text()
        self.assertIn('fault-death-after-mark',build)
        self.assertIn('Process.killProcess(Process.myPid())',build)
        self.assertIn('fixture-death-observer',probe)
        self.assertIn('death-observer-result',probe)
        self.assertIn('death-launch-once',probe)
        self.assertIn('authority_no_replay',probe)
        self.assertIn('getHistoricalProcessExitReasons(c.packageName,dead,10)',probe)
        self.assertIn('check_target();remove()',runner)
        self.assertIn("OWNER+'/.AuthorityDeathActivity'",runner)
        self.assertIn('PASS:seed',runner)

    def test_bounded_ipc_and_lifecycle_fencing(self):
        self.assertIn('Looper.myLooper() == Looper.getMainLooper()',IPC)
        self.assertIn('putLong("deadline",deadline)',IPC)
        self.assertIn('putBinder("token",token)',IPC)
        self.assertIn('admit(extras,needsTime)',IPC)
        self.assertIn('token.isBinderAlive',IPC)
        self.assertIn('session >= newestSession',IPC)
        self.assertIn('generation != sessionGeneration || terminal',VPN)
        start=VPN.split('override fun onStartCommand',1)[1].split('override fun onRevoke',1)[0]
        self.assertNotIn('store.',start)
        self.assertIn('prepared.appExclusions',VPN)
        revoke=VPN.split('override fun onRevoke()',1)[1].split('override fun onDestroy()',1)[0]
        self.assertIn('mainHandler.post',revoke)
        destroy=VPN.split('override fun onDestroy()',1)[1].split('private fun',1)[0]
        self.assertIn('store.invalidate()',destroy)
        self.assertIn('terminateVpnProcess()',destroy)
        fail=VPN.split('private fun failStorage()',1)[1].split('private fun failStart',1)[0]
        self.assertLess(fail.index('stopSelf()'),fail.index('shutdownEngineSilently()'))

    def test_automatic_restart_requires_independent_one_shot_permit(self):
        permit=(BASE/'tunnel/TunnelRestartPermit.kt').read_text()
        self.assertIn('StandardOpenOption.CREATE_NEW',permit)
        self.assertIn('if(!discard() || bytes==null) return false',permit)
        self.assertIn('boot()==b',permit)
        self.assertIn('priorPid!=pid',permit)
        self.assertIn('issued<=started',permit)
        self.assertIn('MAX_AGE_MS=90_000L',permit)
        self.assertIn('Settings.Global.BOOT_COUNT',VPN)
        self.assertIn('!restartPermit.consume()',VPN)
        self.assertIn('!restartPermit.issue()',VPN)
        self.assertIn('TunnelServiceReconcileAction.START_TUNNEL -> startTunnel(sticky = true)',VPN)
        self.assertLess(VPN.index('!restartPermit.consume()'),VPN.index('store.consumeVpnProcessRestartPending()'))
        probe=(ANDROID/'tools/managed-acceptance/NativeServiceProbe.kt').read_text()
        self.assertIn('Process.killProcess(firstPid)',probe)
        self.assertIn('service_abrupt_unacknowledged_denied',probe)
        self.assertIn('service_unacknowledged_reconcile_denied',probe)

if __name__=='__main__': unittest.main()
