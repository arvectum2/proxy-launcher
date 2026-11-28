package ru.arvectum.apl.acceptance

import android.app.Instrumentation
import android.app.Service
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.ServiceConnection
import android.os.*
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import ru.arvectum.proxylauncher.storage.*
import java.security.KeyStore
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey

private val before = mapOf<String,Any>("name" to "Synthetic <&> / тест", "port" to 80, "enabled" to true,
    "ids" to setOf("one","two"), "counter" to 7L, "ratio" to 1.25f)
private val after = before + ("port" to 81)
private const val ALIAS = "apl.disposable.acceptance.key"
private fun key(create:Boolean): SecretKey {
    val ks=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
    (ks.getKey(ALIAS,null) as? SecretKey)?.let { return it }
    check(create)
    return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore").apply {
        init(KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setKeySize(256).setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
    }.generateKey()
}
private fun prefs(c:Context)=c.getSharedPreferences("synthetic",Context.MODE_PRIVATE)
private fun disk(c:Context)=ManagedPreferenceDiskVerifier(c.dataDir.toPath().resolve("shared_prefs/synthetic.xml"))
private fun await(latch:CountDownLatch) { check(latch.await(8,TimeUnit.SECONDS)) { "bounded IPC timeout" } }

class Worker:Service() {
    private var crashLease:ManagedCrashGate.Lease?=null
    private val messenger=Messenger(Handler(Looper.getMainLooper()){msg ->
        when(msg.what) {
            1 -> {
                val status=ManagedVpnProcessLease.enter(managedProfileGate(this))
                msg.replyTo.send(Message.obtain(null,1,status.ordinal,Process.myPid()))
            }
            2 -> Process.killProcess(Process.myPid())
            5,6,7,8 -> {
                val op=msg.what;val reply=msg.replyTo
                Thread({
                val success=runCatching {
                    check(packageName=="ru.arvectum.apl.acceptance")
                    val remote=VpnProfileStore(this)
                    when(op) {
                        5 -> {
                            check(ManagedVpnProcessLease.enter(managedProfileGate(this))==ManagedCrashGate.Status.ACQUIRED)
                            check(runCatching { SecureProfileStore(this) }.isFailure)
                            check(remote.loadProfile("runtime-anchor")?.password=="fixture-password")
                            check(remote.listProfiles().map { it.id }.toSet()==setOf("runtime-anchor","runtime-secondary"))
                            remote.setLastAutoProfileId("runtime-secondary")
                            remote.markRecentlyFailedProfile("runtime-secondary",7L)
                            remote.setLastFailoverAtMs(8L)
                            remote.markVpnProcessRestartPending()
                        }
                        6 -> {
                            check(remote.listProfiles().any { it.id=="runtime-ordinary" && it.host=="edited.invalid" })
                            check(remote.getLastAutoProfileId()=="runtime-secondary" && remote.getRecentlyFailedProfileId()=="runtime-secondary")
                            check(remote.getRecentlyFailedAtMs()==7L && remote.getLastFailoverAtMs()==8L)
                            remote.setLastAutoProfileId("runtime-ordinary")
                            remote.clearRecentlyFailedProfile()
                            check(remote.consumeVpnProcessRestartPending())
                            check(!remote.consumeVpnProcessRestartPending())
                            remote.markRecentlyFailedProfile("runtime-ordinary",11L)
                            remote.setLastFailoverAtMs(12L)
                            remote.markVpnProcessRestartPending();remote.clearVpnProcessRestartPending()
                            check(!remote.consumeVpnProcessRestartPending())
                        }
                        7 -> check(runCatching { remote.markVpnProcessRestartPending() }.exceptionOrNull() is VpnProfileStoreUnavailable)
                        8 -> {
                            val rows=remote.listProfiles()
                            check(rows.size==2048 && rows.map {it.id}.toSet().size==2048)
                            check(rows.all {row ->
                                val index=row.id.removePrefix("capacity-").toInt()
                                index in 0..2047 && row.name=="fixture-$index-"+"x".repeat(1400) &&
                                    row.host=="row-$index.invalid" && row.port==8080 && row.passwordRef==null
                            })
                            check(rows.sumOf {it.name.length}>2_800_000)
                        }
                    }
                }.isSuccess
                reply.send(Message.obtain(null,op,if(success)1 else 0,Process.myPid()))
                },"fixture-runtime-ipc").start()
            }
            3,4 -> {
                val a=managedProfileGate(this).acquire()
                crashLease=a.lease
                check(crashLease!!.beginMutation(ManagedRecoveryEvidence.create(before,after).seal(key(false))))
                if (msg.what==4) check(prefs(this).edit().putInt("port",81).commit())
                msg.replyTo.send(Message.obtain(null,msg.what,a.status.ordinal,Process.myPid()))
            }
        }
        true
    })
    override fun onStartCommand(intent:Intent?,flags:Int,startId:Int):Int {
        check(packageName=="ru.arvectum.apl.acceptance")
        check(intent?.action=="fixture.authority-death")
        Thread({
            val outcome=runCatching {
                check(ManagedVpnProcessLease.enter(managedProfileGate(this))==ManagedCrashGate.Status.ACQUIRED)
                val client=VpnProfileStore(this)
                check(!client.isAutoProfileSelection())
                check(runCatching {client.markVpnProcessRestartPending()}.exceptionOrNull() is VpnProfileStoreUnavailable)
                check(runCatching {client.markVpnProcessRestartPending()}.exceptionOrNull() is VpnProfileStoreUnavailable)
                val evidence=ManagedRecoveryEvidence.open(filesDir.resolve("death-evidence").readBytes(),key(false))
                val raw=ManagedPreferenceDiskVerifier(dataDir.toPath().resolve("shared_prefs/apl_mobile_profiles_v1.xml")).readVerified()
                check(evidence.classify(raw)==ManagedRecoveryEvidence.State.AFTER)
                check(filesDir.resolve("death-attempts").readLines().size==1)
            }
            filesDir.resolve("death-observer-result").writeText(if(outcome.isSuccess) "PASS" else "FAIL:"+outcome.exceptionOrNull()?.javaClass?.simpleName)
            stopSelf()
            Process.killProcess(Process.myPid())
        },"fixture-death-observer").start()
        return START_NOT_STICKY
    }
    override fun onBind(intent:Intent):IBinder=messenger.binder
    override fun onDestroy() { noBackupFilesDir.resolve("worker-destroyed").writeText("destroyed");super.onDestroy() }
}

class Probe:Instrumentation() {
    private var phase:String?=null
    override fun onCreate(arguments:Bundle?) { super.onCreate(arguments);phase=arguments?.getString("phase");start() }
    override fun onStart() {
        val c=targetContext
        val report=Bundle();var stage="init"
        val thread=HandlerThread("acceptance-ipc").apply { start() }
        var conn:ServiceConnection?=null
        try {
            check(c.packageName=="ru.arvectum.apl.acceptance")
            val gate=managedProfileGate(c)
            if (phase=="after") {
                stage="fresh_after"
                check(gate.acquire().status==ManagedCrashGate.Status.RECOVERY_REQUIRED)
                val durable={ disk(c).readVerified().also { check(prefs(c).all==it) } }
                val review=ManagedRecoveryReview.prepare(gate,{key(false)},durable,SystemClock::elapsedRealtime){true}!!
                check(review.state==ManagedRecoveryEvidence.State.AFTER)
                check(review.confirm(gate,{key(false)},durable){true})
                report.putString("fresh_after_recovery","PASS")
                stage="mixed"
                gate.acquire().lease!!.use { check(it.beginMutation(ManagedRecoveryEvidence.create(before,after).seal(key(false)))) }
                check(prefs(c).edit().putInt("port",82).commit())
                check(ManagedRecoveryReview.prepare(gate,{key(false)},durable,SystemClock::elapsedRealtime){true}==null)
                check(gate.acquire().status==ManagedCrashGate.Status.RECOVERY_REQUIRED)
                check(!gate.ordinaryWritesAllowed())
                report.putString("mixed_fail_closed","PASS");report.putString("result","PASS");finish(0,report);return
            }
            stage="xml"
            check(prefs(c).edit().putString("name",before["name"] as String).putInt("port",80)
                .putBoolean("enabled",true).putStringSet("ids",setOf("one","two")).putLong("counter",7L).putFloat("ratio",1.25f).commit())
            check(disk(c).matches(before));report.putString("xml_fsync","PASS")
            stage="keystore"
            val sealed=ManagedRecoveryEvidence.create(before,after).seal(key(true))
            check(ManagedRecoveryEvidence.open(sealed,key(false)).classify(disk(c).readVerified())==ManagedRecoveryEvidence.State.BEFORE)
            check(runCatching { ManagedRecoveryEvidence.open(sealed.copyOf().apply { this[20]=(this[20].toInt() xor 1).toByte() },key(false)) }.isFailure)
            report.putString("keystore","PASS")
            fun bind():IBinder {
                val ready=CountDownLatch(1);var binder:IBinder?=null
                val connection=object:ServiceConnection {
                    override fun onServiceConnected(n:ComponentName,b:IBinder) { binder=b;ready.countDown() }
                    override fun onServiceDisconnected(n:ComponentName) {}
                }
                check(c.bindService(Intent(c,Worker::class.java),connection,Context.BIND_AUTO_CREATE));conn=connection;await(ready)
                return checkNotNull(binder)
            }
            fun request(b:IBinder,op:Int):Pair<Int,Int> {
                val done=CountDownLatch(1);var result=0 to 0
                val reply=Messenger(Handler(thread.looper){m -> result=m.arg1 to m.arg2;done.countDown();true})
                Messenger(b).send(Message.obtain(null,op).apply { replyTo=reply });await(done);return result
            }
            fun unbind() { conn?.let { c.unbindService(it) };conn=null }
            fun kill(b:IBinder) { val dead=CountDownLatch(1);b.linkToDeath({dead.countDown()},0);Messenger(b).send(Message.obtain(null,2));await(dead);unbind() }
            stage="lease"
            var b=bind();val first=request(b,1);check(first.first==ManagedCrashGate.Status.ACQUIRED.ordinal)
            check(gate.acquire().status==ManagedCrashGate.Status.BUSY)
            val destroyed=c.noBackupFilesDir.resolve("worker-destroyed");destroyed.delete()
            unbind();val until=SystemClock.elapsedRealtime()+5000
            while (!destroyed.exists() && SystemClock.elapsedRealtime()<until) Thread.sleep(25)
            check(destroyed.exists());check(gate.acquire().status==ManagedCrashGate.Status.BUSY)
            b=bind();val second=request(b,1);check(second==first)
            check(gate.acquire().status==ManagedCrashGate.Status.BUSY);kill(b)
            gate.acquire().lease!!.use { check(it.isHeld()) };report.putString("process_lease","PASS")
            stage="crash"
            b=bind();check(request(b,3).first==ManagedCrashGate.Status.ACQUIRED.ordinal);kill(b)
            check(gate.acquire().status==ManagedCrashGate.Status.RECOVERY_REQUIRED)
            check(!gate.ordinaryWritesAllowed())
            val review=ManagedRecoveryReview.prepare(gate,{key(false)},{disk(c).readVerified()},SystemClock::elapsedRealtime){true}!!
            check(review.state==ManagedRecoveryEvidence.State.BEFORE)
            check(review.confirm(gate,{key(false)},{disk(c).readVerified()}){true})
            check(!review.confirm(gate,{key(false)},{disk(c).readVerified()}){true})
            gate.acquire().lease!!.use { check(it.isHeld()) };report.putString("crash_recovery","PASS")
            stage="cache"
            check(prefs(c).all["port"]==80)
            b=bind();check(request(b,4).first==ManagedCrashGate.Status.ACQUIRED.ordinal);kill(b)
            check(disk(c).matches(after));check(!disk(c).matches(before));report.putString("durable_change","PASS")
            check(prefs(c).all==before)
            val verified={ disk(c).readVerified().also { check(prefs(c).all==it) } }
            check(ManagedRecoveryReview.prepare(gate,{key(false)},verified,SystemClock::elapsedRealtime){true}==null)
            check(gate.acquire().status==ManagedCrashGate.Status.RECOVERY_REQUIRED)
            report.putString("stale_cache_blocked","PASS")
            report.putString("result","PASS");finish(0,report)
        } catch(t:Throwable) {
            report.putString("result","FAIL:$stage:${t.javaClass.simpleName}:${t.message?.take(160)}");finish(1,report)
        } finally { conn?.let { runCatching { c.unbindService(it) } };thread.quitSafely() }
    }
}

/** Separate worker exercises runtime IPC writes and the default-process profile authority. */
class RuntimeIpcProbe:Instrumentation() {
    private var phase=""
    override fun onCreate(arguments:Bundle?) {super.onCreate(arguments);phase=arguments?.getString("phase").orEmpty();start()}
    override fun onStart() {
        val c=targetContext;val report=Bundle();var stage="init"
        val thread=HandlerThread("runtime-ipc-test").apply {start()}
        var conn:ServiceConnection?=null
        fun onMain(block:()->Unit) {
            var failure:Throwable?=null
            runOnMainSync {try {block()} catch(t:Throwable){failure=t}}
            failure?.let {throw it}
        }
        fun bind():IBinder {
            val ready=CountDownLatch(1);var binder:IBinder?=null
            val connection=object:ServiceConnection {
                override fun onServiceConnected(n:ComponentName,b:IBinder) {binder=b;ready.countDown()}
                override fun onServiceDisconnected(n:ComponentName) {}
            }
            check(c.bindService(Intent(c,Worker::class.java),connection,Context.BIND_AUTO_CREATE));conn=connection;await(ready)
            return checkNotNull(binder)
        }
        fun request(b:IBinder,op:Int) {
            val done=CountDownLatch(1);var ok=false
            val reply=Messenger(Handler(thread.looper){m -> ok=m.arg1==1 && m.arg2!=Process.myPid();done.countDown();true})
            Messenger(b).send(Message.obtain(null,op).apply {replyTo=reply});check(done.await(25,TimeUnit.SECONDS));check(ok)
        }
        fun kill(b:IBinder) {
            val dead=CountDownLatch(1);b.linkToDeath({dead.countDown()},0)
            Messenger(b).send(Message.obtain(null,2));await(dead)
            conn?.let {c.unbindService(it)};conn=null
        }
        try {
            check(c.packageName=="ru.arvectum.apl.acceptance")
            val store=SecureProfileStore(c);val catalog=SecureSubscriptionStore(c)
            val gate=managedProfileGate(c)
            val disk=ManagedPreferenceDiskVerifier(c.dataDir.toPath().resolve("shared_prefs/apl_mobile_profiles_v1.xml"))
            if(phase=="capacity") {
                stage="capacity"
                // Seed only the disposable package with one exact old-schema XML transaction.
                val prefs=c.getSharedPreferences("apl_mobile_profiles_v1",Context.MODE_PRIVATE)
                check(prefs.all.isEmpty())
                val ids=(0..2047).map {"capacity-$it"}.toSet()
                val editor=prefs.edit().putStringSet("profile_ids",ids)
                for(i in 0..2047) {
                    val key="profile.capacity-$i."
                    editor.putString(key+"name","fixture-$i-"+"x".repeat(1400))
                        .putString(key+"host","row-$i.invalid").putInt(key+"port",8080)
                        .putString(key+"type","HTTP")
                }
                check(editor.commit())
                val baseline=disk.readVerified()
                check(store.listProfiles().size==2048)
                val worker=bind();request(worker,8);kill(worker)
                check(disk.matches(baseline))
                report.putString("ipc_capacity_2048","PASS")
                report.putString("result","PASS");finish(0,report);return
            }
            val anchor=ru.arvectum.proxylauncher.model.ProxyProfile("runtime-anchor","A anchor","anchor.invalid",8080,
                ru.arvectum.proxylauncher.model.ProxyType.HTTP,"fixture")
            val secondary=anchor.copy(id="runtime-secondary",name="B secondary",host="secondary.invalid",username=null)
            onMain {
                store.saveProfile(anchor,"fixture-password".toCharArray(),true)
                store.saveProfile(secondary,null,false);store.setPrimaryProfileId(anchor.id)
            }
            stage="first"
            var worker=bind();request(worker,5)
            check(gate.acquire().status==ManagedCrashGate.Status.BUSY)
            check(store.getLastAutoProfileId()==secondary.id && store.getRecentlyFailedProfileId()==secondary.id)
            check(store.getRecentlyFailedAtMs()==7L && store.getLastFailoverAtMs()==8L)
            check(disk.readVerified()["vpn_process_restart_pending"]==true)
            report.putString("ipc_writer_process_guard","PASS")
            report.putString("ipc_runtime_fields","PASS")
            stage="concurrent"
            val ordinary=secondary.copy(id="runtime-ordinary",name="Z ordinary",host="edited.invalid")
            onMain {store.saveProfile(ordinary,null,false)}
            request(worker,6)
            check(store.getLastAutoProfileId()==ordinary.id && store.getRecentlyFailedProfileId()==ordinary.id)
            check(store.getRecentlyFailedAtMs()==11L && store.getLastFailoverAtMs()==12L)
            check(disk.readVerified()["vpn_process_restart_pending"]==false)
            check(store.loadProfile(ordinary.id)?.profile?.host=="edited.invalid")
            report.putString("ipc_ordinary_edit_and_runtime_writes","PASS")
            kill(worker)
            gate.acquire().lease!!.use {check(it.isHeld())}
            stage="managed"
            val source=catalog.add("https://example.com/ipc-fixture")
            val items=listOf(ru.arvectum.proxylauncher.model.ImportedProxy("managed.invalid",8081,
                ru.arvectum.proxylauncher.model.ProxyType.HTTP,"","","Z managed"))
            onMain {
                val review=store.prepareManagedRefresh(catalog,catalog.managedFetchInput(source)!!,items,anchor.id){true}!!
                check(store.confirmManagedChange(review,catalog,{anchor.id},{true},false)==ManagedCrashTransaction.Outcome.APPLIED)
            }
            check(store.getLastAutoProfileId()==ordinary.id && store.getRecentlyFailedProfileId()==ordinary.id)
            check(store.getPrimaryProfileId()==anchor.id && store.loadProfile(anchor.id)?.password=="fixture-password")
            check(store.listProfiles().size==4)
            report.putString("ipc_managed_commit_after_exit","PASS")
            stage="protocol"
            val baseline=disk.readVerified()
            val uri=android.net.Uri.parse("content://"+c.packageName+".vpnprofiles")
            check(c.contentResolver.call(uri,"unknown",null,null)?.getBoolean("ok")==false)
            check(c.contentResolver.call(uri,"markRestart","unexpected",null)?.getBoolean("ok")==false)
            check(c.contentResolver.call(uri,"setFailoverAt",null,Bundle().apply{putString("at","bad")})?.getBoolean("ok")==false)
            check(runCatching {c.contentResolver.query(uri,null,null,null,null)?.close()}.isFailure)
            check(disk.matches(baseline))
            report.putString("ipc_protocol_rejects_invalid","PASS")
            stage="admission"
            val oldSession=SystemClock.elapsedRealtimeNanos()
            val oldToken=Binder()
            fun envelope(session:Long,token:IBinder,deadline:Long=SystemClock.elapsedRealtime()+3000)=Bundle().apply {
                putLong("session",session);putBinder("token",token);putLong("deadline",deadline)
            }
            check(c.contentResolver.call(uri,"auto",null,envelope(oldSession,oldToken))?.getBoolean("ok")==true)
            val newSession=SystemClock.elapsedRealtimeNanos()
            val newToken=Binder()
            check(newSession>oldSession)
            check(c.contentResolver.call(uri,"auto",null,envelope(newSession,newToken))?.getBoolean("ok")==true)
            for(request in listOf(envelope(oldSession,oldToken),envelope(newSession,oldToken),
                    envelope(newSession,newToken,SystemClock.elapsedRealtime()-1))) {
                check(c.contentResolver.call(uri,"markRestart",null,request)?.getBoolean("ok")==false)
            }
            check(disk.matches(baseline))
            report.putString("ipc_expired_and_stale_admission","PASS")
            stage="marker"
            gate.acquire().lease!!.use {check(it.beginMutation())}
            worker=bind();request(worker,7);kill(worker)
            check(!gate.ordinaryWritesAllowed() && disk.matches(baseline))
            report.putString("ipc_marker_blocks_writer","PASS")
            report.putString("result","PASS");finish(0,report)
        } catch(t:Throwable) {
            report.putString("result","FAIL:$stage:"+t.javaClass.simpleName+":"+t.message?.take(100));finish(1,report)
        } finally {conn?.let {runCatching {c.unbindService(it)}};thread.quitSafely()}
    }
}

/** Seed and verify in separate instrumentation invocations; do not run instrumentation
 * during the actual fault because Android force-stops the target on instrumentation death.
 */
class AuthorityDeathActivity:android.app.Activity() {
    override fun onCreate(state:Bundle?) {
        super.onCreate(state)
        check(packageName=="ru.arvectum.apl.acceptance")
        check(filesDir.resolve("fault-death-after-mark").isFile)
        check(filesDir.resolve("death-evidence").isFile)
        // Android may recreate this activity after the deliberate authority death.
        // Its restoration must never start a new observer/induce a second write.
        if (!filesDir.resolve("death-launch-once").createNewFile()) {
            finishAndRemoveTask()
            return
        }
        startService(Intent(this,Worker::class.java).setAction("fixture.authority-death"))
    }
}

class AuthorityDeathProbe:Instrumentation() {
    private var phase=""
    override fun onCreate(arguments:Bundle?) {super.onCreate(arguments);phase=arguments?.getString("phase").orEmpty();start()}
    override fun onStart() {
        val c=targetContext;val report=Bundle();var stage="init"
        try {
            check(c.packageName=="ru.arvectum.apl.acceptance")
            val store=SecureProfileStore(c);val catalog=SecureSubscriptionStore(c)
            val disk=ManagedPreferenceDiskVerifier(c.dataDir.toPath().resolve("shared_prefs/apl_mobile_profiles_v1.xml"))
            val gate=managedProfileGate(c)
            if(phase=="seed") {
                stage="seed"
                check(store.listProfiles().isEmpty())
                val profile=ru.arvectum.proxylauncher.model.ProxyProfile("death-anchor","Death fixture","anchor.invalid",8080,ru.arvectum.proxylauncher.model.ProxyType.HTTP,"fixture")
                store.saveProfile(profile,"fixture-password".toCharArray(),true)
                store.setPrimaryProfileId(profile.id)
                catalog.add("https://example.com/authority-death")
                val baseline=disk.readVerified()
                check("vpn_process_restart_pending" !in baseline)
                val evidence=ManagedRecoveryEvidence.create(baseline,baseline+("vpn_process_restart_pending" to true)).seal(key(true))
                c.filesDir.resolve("death-evidence").writeBytes(evidence)
                c.filesDir.resolve("fault-death-after-mark").writeText("enabled")
                report.putString("result","PASS:seed");finish(0,report);return
            }
            check(phase=="verify")
            stage="verify"
            check(c.filesDir.resolve("death-observer-result").readText()=="PASS")
            val dead=c.filesDir.resolve("death-attempts").readLines().single().toInt()
            check(dead!=Process.myPid())
            val manager=c.getSystemService(android.app.ActivityManager::class.java)
            val exits=manager.getHistoricalProcessExitReasons(c.packageName,dead,10)
            check(exits.any {it.pid==dead && it.processName==c.packageName})
            val raw=disk.readVerified()
            check(ManagedRecoveryEvidence.open(c.filesDir.resolve("death-evidence").readBytes(),key(false)).classify(raw)==ManagedRecoveryEvidence.State.AFTER)
            check(store.loadProfile("death-anchor")?.password=="fixture-password")
            check(store.getPrimaryProfileId()=="death-anchor" && raw["vpn_process_restart_pending"]==true)
            check(c.filesDir.resolve("fault-death-after-mark").delete())
            gate.acquire().lease!!.use {check(it.isHeld())}
            check(store.consumeVpnProcessRestartPending())
            check(!store.consumeVpnProcessRestartPending())
            val source=catalog.list().single()
            val items=listOf(ru.arvectum.proxylauncher.model.ImportedProxy("managed.invalid",8081,ru.arvectum.proxylauncher.model.ProxyType.HTTP,"","","Z managed"))
            stage="managed_after_death"
            var failure:Throwable?=null
            runOnMainSync {
                try {
                    val review=checkNotNull(store.prepareManagedRefresh(catalog,catalog.managedFetchInput(source)!!,items,"death-anchor"){true})
                    check(store.confirmManagedChange(review,catalog,{"death-anchor"},{true},false)==ManagedCrashTransaction.Outcome.APPLIED)
                } catch(t:Throwable){failure=t}
            }
            failure?.let {throw it}
            check(store.loadProfile("death-anchor")?.password=="fixture-password")
            report.putString("authority_death_observed","PASS")
            report.putString("authority_no_replay","PASS")
            report.putString("authority_durable_after","PASS")
            report.putString("authority_fresh_review","PASS")
            report.putString("result","PASS");finish(0,report)
        } catch(t:Throwable) {
            report.putString("result","FAIL:$stage:"+t.javaClass.simpleName+":"+t.message?.take(100));finish(1,report)
        }
    }
}
