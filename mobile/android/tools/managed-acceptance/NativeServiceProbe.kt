package ru.arvectum.apl.acceptance

import android.app.*
import android.content.*
import android.net.*
import android.os.*
import android.view.accessibility.AccessibilityNodeInfo
import ru.arvectum.proxylauncher.MainActivity
import ru.arvectum.proxylauncher.model.*
import ru.arvectum.proxylauncher.tunnel.*
import ru.arvectum.proxylauncher.storage.*
import java.net.*
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference
import kotlin.concurrent.thread

/** Normal Android consent dialog, disposable AVD only. */
class NativeServiceProbe:Instrumentation() {
    private var revoke=false
    private var phase=""
    override fun onCreate(arguments:Bundle?) { super.onCreate(arguments);phase=arguments?.getString("phase").orEmpty();revoke=phase=="revoke";start() }
    override fun onStart() {
        val report=Bundle();var stage="init";var activity:MainActivity?=null;var server:ServerSocket?=null
        var started=false;var failure:Throwable?=null;var receiver:BroadcastReceiver?=null
        var primaryServer:ServerSocket?=null
        fun onMain(block:()->Unit) {
            var error:Throwable?=null
            runOnMainSync { try { block() } catch(t:Throwable) { error=t } }
            error?.let { throw it }
        }
        val service=ProxyVpnService::class.java
        var stateReceiver:BroadcastReceiver?=null
        try {
            val c=targetContext;check(c.packageName=="ru.arvectum.apl.acceptance")
            if(phase=="fresh") {
                stage="fresh"
                val disk=ManagedPreferenceDiskVerifier(c.dataDir.toPath().resolve("shared_prefs/apl_mobile_profiles_v1.xml"))
                val raw=disk.readVerified()
                check(raw["vpn_process_restart_pending"]==false)
                onMain {
                    val store=SecureProfileStore(c);val catalog=SecureSubscriptionStore(c)
                    val profile=store.listProfiles().single { it.id=="fixture-anchor" }
                    check(profile.host=="127.0.0.1")
                    val source=catalog.list().single()
                    val items=listOf(ImportedProxy("managed.invalid",8081,ProxyType.HTTP,"fixture","synthetic","Z managed"))
                    val next=store.prepareManagedRefresh(catalog,catalog.managedFetchInput(source)!!,items,profile.id){true}
                    check(next!=null) { "Review unavailable in restarted default process" };next.cancel()
                }
                check(disk.matches(raw))
                report.putString("service_cache_restart","PASS")
                report.putString("result","PASS");finish(0,report);return
            }
            stage="jni"
            Class.forName("com.github.shadowsocks.bg.Tun2proxy",true,c.classLoader)
            report.putString("service_jni_load","PASS")
            val a=startActivitySync(Intent(c,MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) as MainActivity
            activity=a;waitForIdleSync()
            stage="consent"
            val permission=VpnService.prepare(a) ?: error("Fresh fixture must start without VPN consent")
            onMain { a.startActivityForResult(permission,923) }
            fun button(node:AccessibilityNodeInfo?):AccessibilityNodeInfo? {
                if(node==null) return null
                if(node.packageName?.toString()=="com.android.vpndialogs" && node.viewIdResourceName=="android:id/button1") return node
                for(i in 0 until node.childCount) button(node.getChild(i))?.let{return it}
                return null
            }
            fun acceptConsent() {
                val deadline=SystemClock.elapsedRealtime()+8000
                var clicked=false
                while(!clicked && SystemClock.elapsedRealtime()<deadline) {
                    val node=button(uiAutomation.rootInActiveWindow)
                    if(node!=null) clicked=node.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                    if(!clicked) Thread.sleep(100)
                }
                check(clicked) { "Expected Android VPN consent dialog not found" }
            }
            acceptConsent()
            val consentDeadline=SystemClock.elapsedRealtime()+8000
            while(VpnService.prepare(a)!=null && SystemClock.elapsedRealtime()<consentDeadline) Thread.sleep(100)
            check(VpnService.prepare(a)==null);report.putString("service_consent","PASS")
            if(phase=="authorityseed") {
                val store=SecureProfileStore(c);val catalog=SecureSubscriptionStore(c)
                onMain {
                    store.saveProfile(ProxyProfile("fixture-anchor","Z backup","127.0.0.1",18082,ProxyType.HTTP),null,true)
                    store.saveProfile(ProxyProfile("fixture-primary","A primary","127.0.0.1",18081,ProxyType.HTTP),null,false)
                    store.setPrimaryProfileId("fixture-primary");store.setActiveProfile("fixture-anchor")
                    store.setAutoProfileSelection(true)
                    catalog.add("https://example.com/live-authority-fixture")
                }
                report.putString("result","PASS:seed");finish(0,report);return
            }
            stage="loopback_proxy"
            val local=ServerSocket(0,2,InetAddress.getByName("127.0.0.1"));server=local;local.soTimeout=if(phase=="abrupt" || phase=="ackkill") 150000 else 55000
            val proxyError=AtomicReference<String?>();val proxyDone=CountDownLatch(1)
            val backupAccepts=java.util.concurrent.atomic.AtomicInteger()
            thread(isDaemon=true,name="synthetic-loopback-proxy") {
                try { for(expected in listOf("CONNECT example.com:443 ","CONNECT 192.0.2.17:18080 ")) local.accept().use { socket ->
                    backupAccepts.incrementAndGet()
                    socket.soTimeout=8000;val input=socket.getInputStream().buffered();val output=socket.getOutputStream()
                    val headers=java.io.ByteArrayOutputStream();var end=false
                    while(headers.size()<4096) {
                        val byte=input.read();check(byte>=0);headers.write(byte)
                        if(headers.size()>=4 && headers.toString("US-ASCII").endsWith("\r\n\r\n")) { end=true;break }
                    }
                    check(end && headers.toString("US-ASCII").startsWith(expected))
                    output.write("HTTP/1.1 200 Connection Established\r\n\r\n".toByteArray());output.flush()
                    if(expected.startsWith("CONNECT 192.")) {
                        check(input.readNBytes(9).contentEquals("APL-PROBE".toByteArray()))
                        output.write("APL-REPLY".toByteArray());output.flush()
                    }
                } } catch(t:Throwable) { proxyError.set(t.javaClass.simpleName+":"+t.message?.take(80)) }
                finally { proxyDone.countDown() }
            }
            val store=SecureProfileStore(c);val catalog=SecureSubscriptionStore(c)
            val profile=ProxyProfile("fixture-anchor","A local fixture","127.0.0.1",local.localPort,ProxyType.HTTP)
            val source=catalog.add("https://example.com/native-service-fixture")
            val items=listOf(ImportedProxy("managed.invalid",8081,ProxyType.HTTP,"fixture","synthetic","Z managed"))
            val reconnect=phase=="reconnect"
            val beforeAdmission=phase=="livebefore"
            val abrupt=phase=="abrupt"
            val afterCommit=phase=="liveafter" || abrupt
            val stalled=beforeAdmission || afterCommit
            val fault=phase=="livefault" || reconnect || stalled
            val ackKill=phase=="ackkill"
            val live=phase=="live" || ackKill || fault
            val auto=phase=="auto" || live
            val rejected=CountDownLatch(1)
            val primaryPayload=CountDownLatch(1)
            val primary=if(auto) {
                val unavailable=ServerSocket(0,1,InetAddress.getByName("127.0.0.1"))
                primaryServer=unavailable;unavailable.soTimeout=15000
                thread(isDaemon=true,name="local-primary-reject") {
                    runCatching {
                        for(expected in if(live) listOf("CONNECT example.com:443 ","CONNECT 192.0.2.17:18080 ") else listOf("CONNECT example.com:443 ")) {
                            unavailable.accept().use { socket ->
                                socket.soTimeout=8000
                                val input=socket.getInputStream().buffered()
                                val headers=java.io.ByteArrayOutputStream()
                                while(headers.size()<4096) {
                                    val byte=input.read();check(byte>=0);headers.write(byte)
                                    if(headers.size()>=4 && headers.toString("US-ASCII").endsWith("\r\n\r\n")) break
                                }
                                check(headers.toString("US-ASCII").startsWith(expected))
                                val output=socket.getOutputStream()
                                output.write((if(live) "HTTP/1.1 200 Connection Established\r\n\r\n" else "HTTP/1.1 503 Unavailable\r\n\r\n").toByteArray())
                                output.flush()
                                if(expected.startsWith("CONNECT 192.")) {
                                    check(input.readNBytes(9).contentEquals("APL-PROBE".toByteArray()))
                                    output.write("APL-REPLY".toByteArray());output.flush();primaryPayload.countDown()
                                }
                            }
                        }
                        if(!live) rejected.countDown()
                    }
                }
                ProxyProfile("fixture-primary","A unavailable primary","127.0.0.1",unavailable.localPort,ProxyType.HTTP)
            } else profile
            var review:ManagedChangeReview?=null
            onMain {
                store.saveProfile(profile,null,true)
                if(auto) store.saveProfile(primary,null,false)
                store.setPrimaryProfileId(primary.id);store.setActiveProfile(profile.id)
                if(auto) store.setAutoProfileSelection(true)
                if(phase=="pending" || phase=="unacknowledged") store.markVpnProcessRestartPending()
                review=store.prepareManagedRefresh(catalog,catalog.managedFetchInput(source)!!,items,profile.id){true}
            }
            check(review!=null)
            val gate=managedProfileGate(c)
            val manager=c.getSystemService(ActivityManager::class.java)
            val notifications=c.getSystemService(NotificationManager::class.java)
            val ui=PoolUiStateStore(c)
            val state=AtomicReference("");val detail=AtomicReference("")
            val begun=System.currentTimeMillis()
            fun waitUntil(label:String,timeout:Long=12000,condition:()->Boolean) {
                val deadline=SystemClock.elapsedRealtime()+timeout
                while(!condition() && SystemClock.elapsedRealtime()<deadline) Thread.sleep(100)
                check(condition()){label}
            }
            val sr=object:BroadcastReceiver() {
                override fun onReceive(context:Context,intent:Intent) {
                    detail.set(intent.getStringExtra(ProxyVpnService.EXTRA_DETAIL).orEmpty())
                    state.set(intent.getStringExtra(ProxyVpnService.EXTRA_STATE).orEmpty())
                }
            }
            stateReceiver=sr
            c.registerReceiver(sr,IntentFilter(ProxyVpnService.ACTION_STATE),Context.RECEIVER_NOT_EXPORTED)
            val disk=ManagedPreferenceDiskVerifier(c.dataDir.toPath().resolve("shared_prefs/apl_mobile_profiles_v1.xml"))
            val initial=disk.readVerified()
            if(phase=="pending" || phase=="unacknowledged") check(initial["vpn_process_restart_pending"]==true)
            else check("vpn_process_restart_pending" !in initial)
            if(phase=="unacknowledged") {
                stage="unacknowledged_reconcile"
                onMain {c.startForegroundService(Intent(c,service).setAction(ProxyVpnService.ACTION_RECONCILE))}
                waitUntil("Unauthorized reconcile did not stop"){
                    state.get()==ProxyVpnService.STATE_DISCONNECTED &&
                        manager.runningAppProcesses?.none {it.processName==c.packageName+":vpn"}==true
                }
                check(backupAccepts.get()==0 && disk.matches(initial))
                check(!c.noBackupFilesDir.resolve("vpn-restart-permit-v1").exists())
                gate.acquire().lease!!.use {check(it.isHeld())}
                report.putString("service_unacknowledged_reconcile_denied","PASS")
                report.putString("result","PASS");finish(0,report);return
            }
            stage="connect"
            onMain { c.startForegroundService(Intent(c,service).setAction(ProxyVpnService.ACTION_CONNECT)) };started=true
            waitUntil("Service connect timeout"){state.get()==ProxyVpnService.STATE_CONNECTED || state.get()==ProxyVpnService.STATE_ERROR}
            check(state.get()==ProxyVpnService.STATE_CONNECTED){detail.get()}
            waitUntil("Relay did not report CONNECTED"){ui.getTunnelState("")==ProxyVpnService.STATE_CONNECTED}
            report.putString("service_connected","PASS")
            stage="lease"
            val before=disk.readVerified()
            val expected=when {
                phase=="pending" -> initial+("vpn_process_restart_pending" to false)
                auto -> initial+("last_auto_profile_id" to if(live) primary.id else profile.id)
                else -> initial
            }
            if(auto && !live) {
                check(rejected.await(3,TimeUnit.SECONDS))
                check(store.getLastAutoProfileId()==profile.id && store.getPrimaryProfileId()==primary.id)
                check(detail.get().contains(profile.name))
                report.putString("service_auto_fallback","PASS")
            }
            check(before==expected) { "Unexpected profile write during explicit connect" }
            val blocked=gate.acquire();blocked.lease?.close()
            check(blocked.status==ManagedCrashGate.Status.BUSY)
            onMain {
                check(store.prepareManagedRefresh(catalog,catalog.managedFetchInput(source)!!,items,profile.id){true}==null)
                check(store.confirmManagedChange(review!!,catalog,{profile.id},{true},true)==ManagedCrashTransaction.Outcome.STALE)
            }
            check(disk.matches(before))
            report.putString("service_managed_lease","PASS")
            val ordinary=ProxyProfile("fixture-ordinary","Z ordinary","127.0.0.1",8082,ProxyType.HTTP)
            onMain { store.saveProfile(ordinary,null,false) }
            var edited=disk.readVerified()
            check(edited["profile.fixture-ordinary.host"]=="127.0.0.1")
            report.putString("service_ordinary_write","PASS")
            stage="client"
            val clientPackage="ru.arvectum.apl.acceptance.client"
            val clientUid=c.packageManager.getApplicationInfo(clientPackage,0).uid
            check(clientUid!=android.os.Process.myUid())
            val results=java.util.concurrent.LinkedBlockingQueue<String>()
            val r=object:BroadcastReceiver() {
                override fun onReceive(context:Context,intent:Intent) {
                    if(intent.getIntExtra("uid",-1)==clientUid) {
                        results.offer(intent.getStringExtra("result").orEmpty())
                    }
                }
            }
            receiver=r
            c.registerReceiver(r,IntentFilter(c.packageName+".CLIENT_RESULT"),c.packageName+".FIXTURE",null,Context.RECEIVER_EXPORTED)
            fun clientRoundtrip() {
                onMain { a.startActivity(Intent().setClassName(clientPackage,clientPackage+".NativeClient").putExtra("revoke",revoke)) }
                val result=results.poll(20,TimeUnit.SECONDS)
                check(result=="PASS") { result ?: "Client result timed out" }
            }
            if(live) {
                stage="live_initial"
                val firstPid=manager.runningAppProcesses.single {it.processName==c.packageName+":vpn"}.pid
                check(store.getLastAutoProfileId()==primary.id && detail.get().contains(primary.name))
                clientRoundtrip();check(primaryPayload.await(3,TimeUnit.SECONDS))
                report.putString("service_live_primary_payload","PASS")
                // Simulate genuine loss of the previously functioning loopback proxy.
                if(fault) c.filesDir.resolve(when {
                    beforeAdmission -> "fault-before-admission"
                    afterCommit -> "fault-after-commit-stall"
                    else -> "fault-after-mark"
                }).writeText("enabled")
                if(ackKill) c.filesDir.resolve("fault-after-permit").writeText("enabled")
                primaryServer!!.close()
                if(abrupt) {
                    stage="abrupt_before_ack"
                    waitUntil("Provider did not commit",45000) {c.filesDir.resolve("stall-at").exists()}
                    val raw=disk.readVerified()
                    check(raw["vpn_process_restart_pending"]==true)
                    check(!c.noBackupFilesDir.resolve("vpn-restart-permit-v1").exists())
                    check(!c.filesDir.resolve("stall-returned").exists())
                    Process.killProcess(firstPid)
                    waitUntil("Original process survived") {
                        manager.runningAppProcesses?.none {it.pid==firstPid}==true
                    }
                    waitUntil("Provider did not return",15000) {c.filesDir.resolve("stall-returned").exists()}
                    // External SIGKILL need not trigger immediate sticky scheduling.
                    // Exercise the real fresh ACTION_RECONCILE used by the foreground UI.
                    // If Android already denied a sticky restart, verify that as well.
                    if(state.get()!=ProxyVpnService.STATE_DISCONNECTED) {
                        onMain {c.startForegroundService(Intent(c,service).setAction(ProxyVpnService.ACTION_RECONCILE))}
                    }
                    waitUntil("Fresh recovery not denied",20000) {
                        state.get()==ProxyVpnService.STATE_DISCONNECTED &&
                            manager.runningAppProcesses?.none {it.processName==c.packageName+":vpn"}==true
                    }
                    started=false
                    check(c.filesDir.resolve("stall-returned").exists())
                    check(c.filesDir.resolve("fault-attempts").readLines()==listOf("markRestart"))
                    check(disk.matches(raw) && backupAccepts.get()==0)
                    check(!c.noBackupFilesDir.resolve("vpn-restart-permit-v1").exists())
                    waitUntil("Missing exit records") {
                        val exits=manager.getHistoricalProcessExitReasons(c.packageName,0,20).filter {
                            it.timestamp>=begun && it.processName==c.packageName+":vpn"
                        }
                        exits.any {it.pid==firstPid} && exits.any {it.pid!=firstPid}
                    }
                    gate.acquire().lease!!.use {check(it.isHeld())}
                    report.putString("service_abrupt_unacknowledged_denied","PASS")
                    report.putString("service_abrupt_durable_state_preserved","PASS")
                    report.putString("result","PASS");finish(0,report);return
                }
                if(fault) {
                    stage="uncertain_handoff"
                    if(afterCommit) {
                        // Provider owns the lock while the UI attempts an ordinary save.
                        // Refuse promptly rather than enqueue a write after the caller timed out.
                        waitUntil("No admitted provider stall",45000) {
                            c.filesDir.resolve("stall-at").isFile
                        }
                        val busyRaw=disk.readVerified()
                        val start=SystemClock.elapsedRealtime()
                        onMain {
                            val error=runCatching {store.saveProfile(ordinary.copy(host="busy.invalid"),null,false)}.exceptionOrNull()
                            check(error is ProfileAuthorityBusyException)
                            check(store.listProfiles().any{it.id==ordinary.id && it.host=="127.0.0.1"})
                            check(store.prepareManagedRefresh(catalog,catalog.managedFetchInput(source)!!,items,profile.id){true}==null)
                        }
                        check(SystemClock.elapsedRealtime()-start<1000)
                        check(!c.filesDir.resolve("stall-returned").exists() && disk.matches(busyRaw))
                        report.putString("service_ui_busy_refusal","PASS")
                    }
                    waitUntil("No terminal IPC failure",45000) {
                        state.get()==ProxyVpnService.STATE_ERROR &&
                            manager.runningAppProcesses?.none {it.processName==c.packageName+":vpn"}==true
                    }
                    waitUntil("Relay error missing"){ui.getTunnelState("")==ProxyVpnService.STATE_ERROR}
                    started=false
                    if(stalled) {
                        val elapsed=SystemClock.elapsedRealtime()-c.filesDir.resolve("stall-at").readText().toLong()
                        check(elapsed in 3200L..6800L) { "Timeout cleanup took $elapsed ms" }
                        check(!c.filesDir.resolve("stall-returned").exists())
                        report.putString("service_ipc_bounded_cleanup","PASS")
                    }
                    check(c.filesDir.resolve("fault-attempts").readLines()==listOf("markRestart"))
                    check(backupAccepts.get()==0)
                    val raw=disk.readVerified()
                    val expectedFailure=edited+mapOf("pool_recently_failed_profile_id" to primary.id,
                        "pool_recently_failed_at" to store.getRecentlyFailedAtMs(),
                        "pool_last_failover_at" to store.getLastFailoverAtMs())
                    check(raw==if(beforeAdmission) expectedFailure else expectedFailure+("vpn_process_restart_pending" to true))
                    check(store.getLastAutoProfileId()==primary.id && store.getRecentlyFailedProfileId()==primary.id)
                    check(notifications.activeNotifications.none {it.id==1001})
                    gate.acquire().lease!!.use {check(it.isHeld())}
                    // An already-admitted write may still own the authority monitor.
                    // Observe its eventual completion before asking the UI to review.
                    if(stalled) waitUntil("Stalled provider did not return",12000) {
                        c.filesDir.resolve("stall-returned").exists()
                    }
                    onMain {
                        val next=store.prepareManagedRefresh(catalog,catalog.managedFetchInput(source)!!,items,profile.id){true}
                        check(next!=null);next.cancel()
                    }
                    check(disk.matches(raw))
                    // A sticky restart normally occurs after ~9s on this AVD. Observe beyond that window.
                    Thread.sleep(12000)
                    check(manager.runningAppProcesses?.none {it.processName==c.packageName+":vpn"}==true)
                    check(backupAccepts.get()==0 && disk.matches(raw))
                    check(c.filesDir.resolve("fault-attempts").readLines()==listOf("markRestart"))
                    val exits=manager.getHistoricalProcessExitReasons(c.packageName,0,20).filter {it.timestamp>=begun && it.processName==c.packageName+":vpn"}
                    check(exits.isNotEmpty() && exits.none {it.reason in setOf(ApplicationExitInfo.REASON_CRASH,ApplicationExitInfo.REASON_CRASH_NATIVE,ApplicationExitInfo.REASON_ANR)})
                    report.putString("service_uncertain_write_no_retry","PASS")
                    report.putString("service_uncertain_terminal_cleanup","PASS")
                    report.putString("service_uncertain_state_preserved","PASS")
                    if(stalled) report.putString(if(beforeAdmission) "service_expired_admission_rejected" else "service_late_commit_preserved","PASS")
                    if(!reconnect) {
                        report.putString("result","PASS");finish(0,report);return
                    }
                    stage="explicit_reconnect"
                    check(c.filesDir.resolve("fault-after-mark").delete())
                    onMain {c.startForegroundService(Intent(c,service).setAction(ProxyVpnService.ACTION_CONNECT))};started=true
                    waitUntil("Explicit reconnect did not complete",15000) {
                        state.get()==ProxyVpnService.STATE_CONNECTED && detail.get().contains(profile.name) &&
                            manager.runningAppProcesses?.any {it.processName==c.packageName+":vpn" && it.pid!=firstPid}==true
                    }
                    check(disk.readVerified()==raw+mapOf("vpn_process_restart_pending" to false,"last_auto_profile_id" to profile.id))
                    check(c.filesDir.resolve("fault-attempts").readLines()==listOf("markRestart"))
                    edited=disk.readVerified()
                    report.putString("service_explicit_reconnect","PASS")
                } else {
                stage="live_handoff"
                if(ackKill) {
                    waitUntil("No acknowledged permit kill",45000) {c.filesDir.resolve("ack-killed-pid").exists()}
                    waitUntil("Original acknowledged process survived") {
                        manager.runningAppProcesses?.none {it.pid==firstPid}==true
                    }
                    if(state.get()!=ProxyVpnService.STATE_CONNECTED) {
                        onMain {c.startForegroundService(Intent(c,service).setAction(ProxyVpnService.ACTION_RECONCILE))}
                    }
                }
                waitUntil("VPN handoff did not complete",45000) {
                    state.get()==ProxyVpnService.STATE_CONNECTED && detail.get().contains(profile.name) &&
                        manager.runningAppProcesses?.any {it.processName==c.packageName+":vpn" && it.pid!=firstPid}==true
                }
                check(store.getRecentlyFailedProfileId()==primary.id)
                check(store.getRecentlyFailedAtMs()>0 && store.getLastFailoverAtMs()>0)
                check(store.getLastAutoProfileId()==profile.id && store.getPrimaryProfileId()==primary.id)
                val after=disk.readVerified()
                check(after["vpn_process_restart_pending"]==false)
                check(!c.noBackupFilesDir.resolve("vpn-restart-permit-v1").exists())
                if(ackKill) {
                    check(c.filesDir.resolve("ack-killed-pid").readText().toInt()==firstPid)
                    report.putString("service_acknowledged_abrupt_handoff","PASS")
                }
                check(after["profile.fixture-ordinary.host"]=="127.0.0.1")
                check(after==edited+mapOf("last_auto_profile_id" to profile.id,
                    "pool_recently_failed_profile_id" to primary.id,
                    "pool_recently_failed_at" to store.getRecentlyFailedAtMs(),
                    "pool_last_failover_at" to store.getLastFailoverAtMs(),
                    "vpn_process_restart_pending" to false))
                edited=after
                report.putString("service_live_sticky_handoff","PASS")
                report.putString("service_live_runtime_preserved","PASS")
                stage="live_backup_payload"
                }
            }
            clientRoundtrip()
            report.putString("service_distinct_uid","PASS")
            check(proxyDone.await(3,TimeUnit.SECONDS));check(proxyError.get()==null){proxyError.get().orEmpty()}
            report.putString("service_loopback_payload","PASS")
            stage=if(revoke) "takeover" else "stop"
            if(revoke) acceptConsent()
            else onMain { c.startService(Intent(c,service).setAction(ProxyVpnService.ACTION_DISCONNECT)) }
            waitUntil("No terminal state"){state.get()==ProxyVpnService.STATE_DISCONNECTED}
            if(revoke) check(detail.get()=="VPN отключён Android")
            waitUntil("Relay terminal state missing"){ui.getTunnelState("")==ProxyVpnService.STATE_DISCONNECTED}
            waitUntil("VPN process or notification still present"){
                manager.runningAppProcesses?.none {it.processName==c.packageName+":vpn"}==true &&
                    notifications.activeNotifications.none {it.id==1001}
            }
            started=false
            report.putString(if(revoke) "service_system_revoke" else "service_user_stop","PASS")
            stage="lease_release"
            gate.acquire().lease!!.use {check(it.isHeld())}
            check(disk.matches(edited)) { "Ordinary profile edit lost after VPN stop" }
            onMain {
                val fresh=SecureProfileStore(c)
                val next=fresh.prepareManagedRefresh(catalog,catalog.managedFetchInput(source)!!,items,profile.id){true}
                check(next!=null) { "Review unavailable after VPN exit" };next.cancel()
                if(phase=="pending") report.putString("service_same_process_review","PASS")
            }
            waitUntil("Missing process exit record"){manager.getHistoricalProcessExitReasons(c.packageName,0,20).any {it.timestamp>=begun && it.processName==c.packageName+":vpn"}}
            val exits=manager.getHistoricalProcessExitReasons(c.packageName,0,20).filter {it.timestamp>=begun && it.processName==c.packageName+":vpn"}
            check(exits.none {it.reason in setOf(ApplicationExitInfo.REASON_CRASH,ApplicationExitInfo.REASON_CRASH_NATIVE,ApplicationExitInfo.REASON_ANR)})
            report.putString("service_lease_release","PASS")
        } catch(t:Throwable) { failure=t }
        finally {
            if(started) runCatching { onMain { targetContext.startService(Intent(targetContext,service).setAction(ProxyVpnService.ACTION_DISCONNECT)) } }
            stateReceiver?.let { runCatching { targetContext.unregisterReceiver(it) } }
            receiver?.let { runCatching { targetContext.unregisterReceiver(it) } }
            runCatching { server?.close() };runCatching { primaryServer?.close() };activity?.let { runCatching { onMain { it.finish() } } }
        }
        val error=failure;report.putString("result",if(error==null) "PASS" else "FAIL:$stage:${error.javaClass.simpleName}:${error.message?.take(120)}")
        finish(if(error==null) 0 else 1,report)
    }
}
