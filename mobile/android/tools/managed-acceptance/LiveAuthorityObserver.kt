package ru.arvectum.apl.acceptance

import android.app.*
import android.content.*
import android.os.*
import android.net.VpnService
import ru.arvectum.proxylauncher.storage.*
import ru.arvectum.proxylauncher.tunnel.ProxyVpnService
import java.net.*
import java.util.concurrent.*
import java.util.concurrent.atomic.AtomicReference
import kotlin.concurrent.thread

/** Independent observer, no instrumentation during provider death. */
class LiveAuthorityObserver:Activity() {
    override fun onCreate(state:Bundle?) {
        super.onCreate(state)
        check(packageName=="ru.arvectum.apl.acceptance")
        if(!filesDir.resolve("live-authority-once").createNewFile()) {finish();return}
        thread(name="live-authority-observer"){observe()}
    }
    private fun observe() {
        val c=this;var stage="init"
        var primary:ServerSocket?=null;var backup:ServerSocket?=null
        var sr:BroadcastReceiver?=null;var cr:BroadcastReceiver?=null
        val state=AtomicReference("");val reply=LinkedBlockingQueue<String>()
        val main=Handler(Looper.getMainLooper())
        fun onMain(block:()->Unit) {
            val task=FutureTask<Unit>{block()}
            main.post(task);task.get(5,TimeUnit.SECONDS)
        }
        fun await(label:String,ms:Long=12000,condition:()->Boolean) {
            val until=SystemClock.elapsedRealtime()+ms
            while(!condition() && SystemClock.elapsedRealtime()<until) Thread.sleep(100)
            check(condition()){label}
        }
        val manager=getSystemService(ActivityManager::class.java)
        fun vpnPids()=manager.runningAppProcesses.orEmpty().filter{it.processName==packageName+":vpn"}.map{it.pid}
        val backupAccepts=java.util.concurrent.atomic.AtomicInteger()
        val primaryDone=CountDownLatch(1)
        try {
            check(VpnService.prepare(c)==null)
            val disk=ManagedPreferenceDiskVerifier(dataDir.toPath().resolve("shared_prefs/apl_mobile_profiles_v1.xml"))
            check(disk.readVerified()["vpn_process_restart_pending"]!=true)
            val p=ServerSocket(18081,2,InetAddress.getByName("127.0.0.1"));primary=p
            val b=ServerSocket(18082,2,InetAddress.getByName("127.0.0.1"));backup=b
            thread(isDaemon=true) {runCatching {b.accept().use {backupAccepts.incrementAndGet()}}}
            thread(isDaemon=true) {
                runCatching {
                    for(expected in listOf("CONNECT example.com:443 ","CONNECT 192.0.2.17:18080 ")) {
                        p.accept().use {socket ->
                            socket.soTimeout=8000
                            val input=socket.getInputStream().buffered()
                            val headers=java.io.ByteArrayOutputStream()
                            while(headers.size()<4096) {
                                val v=input.read();check(v>=0);headers.write(v)
                                if(headers.toString("US-ASCII").endsWith("\r\n\r\n"))break
                            }
                            check(headers.toString("US-ASCII").startsWith(expected))
                            socket.getOutputStream().write("HTTP/1.1 200 Connection Established\r\n\r\n".toByteArray())
                            socket.getOutputStream().flush()
                            if(expected.startsWith("CONNECT 192.")) {
                                check(input.readNBytes(9).contentEquals("APL-PROBE".toByteArray()))
                                socket.getOutputStream().write("APL-REPLY".toByteArray())
                                socket.getOutputStream().flush();primaryDone.countDown()
                            }
                        }
                    }
                }
            }
            val clientPackage=packageName+".client"
            val clientUid=packageManager.getApplicationInfo(clientPackage,0).uid
            sr=object:BroadcastReceiver(){
                override fun onReceive(context:Context,intent:Intent){state.set(intent.getStringExtra(ProxyVpnService.EXTRA_STATE).orEmpty())}
            }
            cr=object:BroadcastReceiver(){
                override fun onReceive(context:Context,intent:Intent){
                    if(intent.getIntExtra("uid",-1)==clientUid) reply.offer(intent.getStringExtra("result").orEmpty())
                }
            }
            registerReceiver(sr,IntentFilter(ProxyVpnService.ACTION_STATE),Context.RECEIVER_NOT_EXPORTED)
            registerReceiver(cr,IntentFilter(packageName+".CLIENT_RESULT"),packageName+".FIXTURE",null,Context.RECEIVER_EXPORTED)
            stage="connect"
            onMain {startForegroundService(Intent(c,ProxyVpnService::class.java).setAction(ProxyVpnService.ACTION_CONNECT))}
            await("VPN not connected",20000){state.get()==ProxyVpnService.STATE_CONNECTED}
            val original=vpnPids().single()
            stage="payload"
            onMain {startActivity(Intent().setClassName(clientPackage,clientPackage+".NativeClient"))}
            check(reply.poll(20,TimeUnit.SECONDS)=="PASS" && primaryDone.await(3,TimeUnit.SECONDS))
            val before=disk.readVerified()
            check(before["last_auto_profile_id"]=="fixture-primary")
            stage="authority_death"
            filesDir.resolve("fault-death-after-mark").writeText("enabled")
            p.close()
            await("Authority death missing",45000){filesDir.resolve("death-attempts").isFile && filesDir.resolve("death-attempts").length()>0}
            val dead=filesDir.resolve("death-attempts").readLines().single().toInt()
            check(dead!=android.os.Process.myPid() && dead!=original)
            await("Live VPN did not terminate",20000){state.get()==ProxyVpnService.STATE_ERROR && vpnPids().isEmpty()}
            val raw=disk.readVerified()
            check(raw==before+mapOf("pool_recently_failed_profile_id" to "fixture-primary",
                "pool_recently_failed_at" to raw["pool_recently_failed_at"],
                "pool_last_failover_at" to raw["pool_last_failover_at"],
                "vpn_process_restart_pending" to true))
            check((raw["pool_recently_failed_at"] as Long)>0 && (raw["pool_last_failover_at"] as Long)>0)
            check(!noBackupFilesDir.resolve("vpn-restart-permit-v1").exists())
            check(backupAccepts.get()==0)
            stage="exit_evidence"
            await("No authority or VPN exit record") {
                manager.getHistoricalProcessExitReasons(packageName,dead,10).any{it.pid==dead && it.processName==packageName} &&
                    manager.getHistoricalProcessExitReasons(packageName,original,10).any{it.pid==original && it.processName==packageName+":vpn"}
            }
            managedProfileGate(c).acquire().lease!!.use{check(it.isHeld())}
            Thread.sleep(12000)
            check(vpnPids().isEmpty() && backupAccepts.get()==0 && disk.matches(raw))
            check(filesDir.resolve("death-attempts").readLines().size==1)
            stage="fresh_reconcile"
            onMain {startForegroundService(Intent(c,ProxyVpnService::class.java).setAction(ProxyVpnService.ACTION_RECONCILE))}
            await("Unacknowledged recovery not denied",20000){state.get()==ProxyVpnService.STATE_DISCONNECTED && vpnPids().isEmpty()}
            check(disk.matches(raw) && backupAccepts.get()==0)
            check(!noBackupFilesDir.resolve("vpn-restart-permit-v1").exists())
            filesDir.resolve("live-authority-result").writeText("PASS:payload,authority_pid,terminal_cleanup,durable_state,no_replay,reconcile")
        } catch(t:Throwable) {
            filesDir.resolve("live-authority-result").writeText("FAIL:"+stage+":"+t.javaClass.simpleName+":"+t.message?.take(120))
        } finally {
            primary?.close();backup?.close()
            sr?.let{runCatching{unregisterReceiver(it)}}
            cr?.let{runCatching{unregisterReceiver(it)}}
            main.post{finish()}
        }
    }
}
