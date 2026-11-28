package ru.arvectum.proxylauncher.storage

import android.app.ActivityManager
import android.app.Application
import android.content.ContentProvider
import android.content.ContentProviderClient
import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.database.MatrixCursor
import android.net.Uri
import android.os.Binder
import android.os.Build
import android.os.Bundle
import android.os.CancellationSignal
import android.os.IBinder
import android.os.Looper
import android.os.SystemClock
import android.os.Parcel
import android.os.Process
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.locks.ReentrantLock
import ru.arvectum.proxylauncher.model.PrimaryRestorePolicy
import ru.arvectum.proxylauncher.model.ProxyProfile
import ru.arvectum.proxylauncher.model.ProxyType

internal fun requireProfileWriterProcess(context: Context) {
    val name = if (Build.VERSION.SDK_INT >= 28) Application.getProcessName()
    else context.getSystemService(ActivityManager::class.java)?.runningAppProcesses
        ?.singleOrNull { it.pid == Process.myPid() }?.processName
    check(name == context.packageName) { "Profile store requires the default process" }
}

/** Same-UID, default-process authority. No raw preference maps or generic writes cross IPC. */
class VpnProfileStoreProvider : ContentProvider() {
    private val store by lazy { SecureProfileStore(requireNotNull(context)) }
    override fun onCreate() = true

    private fun requireCaller() {
        check(Binder.getCallingUid() == Process.myUid()) { "Profile IPC caller denied" }
        requireProfileWriterProcess(requireNotNull(context))
    }

    // These fields are accessed only while holding the authoritative writer monitor.
    private var newestSession = -1L
    private var newestToken: IBinder? = null

    private fun admit(extras: Bundle?, needsTime: Boolean) {
        val request = requireNotNull(extras)
        require(request.keySet() == if (needsTime) setOf("at","deadline","session","token")
            else setOf("deadline","session","token"))
        @Suppress("DEPRECATION")
        val deadline = request.get("deadline") as Long
        @Suppress("DEPRECATION")
        val session = request.get("session") as Long
        val token = requireNotNull(request.getBinder("token"))
        val now = SystemClock.elapsedRealtime()
        require(deadline > now && deadline-now <= IPC_TIMEOUT_MS)
        require(session > 0 && session <= SystemClock.elapsedRealtimeNanos() && token.isBinderAlive)
        require(session >= newestSession)
        if (session == newestSession) require(token == newestToken)
        else { newestSession=session;newestToken=token }
    }

    override fun call(method: String, arg: String?, extras: Bundle?): Bundle {
        requireCaller()
        return synchronized(ManagedOrdinaryWriteGuard.monitor) {
            val result = Bundle()
            try {
                val needsId = method in setOf("load","setLastAuto","markFailed")
                val needsTime = method in setOf("markFailed","setFailoverAt")
                require(if (needsId) arg != null && arg.length in 1..512 else arg == null)
                admit(extras,needsTime)
                fun id() = requireNotNull(arg)
                @Suppress("DEPRECATION")
                fun at(): Long = (requireNotNull(extras).get("at") as Long).also { require(it >= 0) }
                when (method) {
                    "auto" -> result.putBoolean("bool", store.isAutoProfileSelection())
                    "active" -> result.putBundle("profile", store.loadActive()?.wire())
                    "load" -> result.putBundle("profile", store.loadProfile(id())?.wire())
                    "primary" -> result.putString("id", store.getPrimaryProfileId())
                    "lastAuto" -> result.putString("id", store.getLastAutoProfileId())
                    "failed" -> result.putString("id", store.getRecentlyFailedProfileId())
                    "failedAt" -> result.putLong("at", store.getRecentlyFailedAtMs())
                    "failoverAt" -> result.putLong("at", store.getLastFailoverAtMs())
                    "restore" -> result.putString("policy", store.getRestorePolicy().name)
                    "sites" -> result.putStringArrayList("entries", ArrayList(store.getSiteExclusions()))
                    "apps" -> result.putStringArrayList("entries", ArrayList(store.getAppExclusions()))
                    "setLastAuto" -> store.setLastAutoProfileId(id())
                    "markFailed" -> store.markRecentlyFailedProfile(id(), at())
                    "clearFailed" -> store.clearRecentlyFailedProfile()
                    "setFailoverAt" -> store.setLastFailoverAtMs(at())
                    "markRestart" -> store.markVpnProcessRestartPending()
                    "consumeRestart" -> result.putBoolean("bool", store.consumeVpnProcessRestartPending())
                    "clearRestart" -> store.clearVpnProcessRestartPending()
                    else -> error("Unknown profile IPC method")
                }
                result.putBoolean("ok", true)
                val parcel = Parcel.obtain()
                try {
                    parcel.writeBundle(result)
                    check(parcel.dataSize() <= MAX_REPLY_BYTES) { "Profile IPC response too large" }
                } finally { parcel.recycle() }
                result
            } catch (_: Exception) {
                Bundle().apply { putBoolean("ok", false) }
            }
        }
    }

    // Cursor windows carry a captured metadata snapshot without one giant Binder Bundle.
    // No decrypted credential or ciphertext is included in a bulk list.
    override fun query(uri: Uri, projection: Array<out String>?, selection: String?, selectionArgs: Array<out String>?, sortOrder: String?): Cursor? =
        throw UnsupportedOperationException()

    override fun query(uri: Uri, projection: Array<out String>?, queryArgs: Bundle?, cancellationSignal: CancellationSignal?): Cursor {
        requireCaller()
        require(uri.authority == requireNotNull(context).packageName + ".vpnprofiles" &&
            uri.pathSegments == listOf("profiles") && uri.query == null && uri.fragment == null && projection == null)
        return synchronized(ManagedOrdinaryWriteGuard.monitor) {
            try {
                admit(queryArgs,false)
                val rows = store.listProfiles()
                MatrixCursor(PROFILE_COLUMNS,rows.size).apply {
                    for (p in rows) addRow(arrayOf(p.id,p.name,p.host,p.port,p.type.name,p.username,p.passwordRef))
                }
            } catch (_: Exception) {
                throw VpnProfileStoreUnavailable()
            }
        }
    }
    override fun getType(uri: Uri): String? = null
    override fun insert(uri: Uri, values: ContentValues?): Uri? = throw UnsupportedOperationException()
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int = throw UnsupportedOperationException()
    override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?): Int = throw UnsupportedOperationException()

    private companion object { const val MAX_REPLY_BYTES = 384 * 1024 }
}

private const val IPC_TIMEOUT_MS = 4_000L

private val PROFILE_COLUMNS = arrayOf("id","name","host","port","type","username","ref")

private fun ProxyProfile.wire() = Bundle().apply {
    putString("id", id);putString("name", name);putString("host", host);putInt("port", port)
    putString("type", type.name);putString("username", username);putString("ref", passwordRef)
}
private fun ResolvedProxyProfile.wire() = profile.wire().apply { putString("password", password) }
private fun Bundle.profile() = ProxyProfile(requireNotNull(getString("id")), requireNotNull(getString("name")),
    requireNotNull(getString("host")), getInt("port"), ProxyType.valueOf(requireNotNull(getString("type"))),
    getString("username"), getString("ref"))

internal class VpnProfileStoreUnavailable : IllegalStateException("VPN profile storage unavailable")

/** VPN process never opens or writes the shared profile preference cache. No retry on uncertain IPC. */
internal class VpnProfileStore(context: Context) {
    private val resolver = context.applicationContext.contentResolver
    private val uri = Uri.parse("content://"+context.packageName+".vpnprofiles")
    private val failed = AtomicBoolean(false)
    private val operationLock = ReentrantLock()
    private val session = SystemClock.elapsedRealtimeNanos()
    private val token = Binder()
    private val worker = Executors.newSingleThreadExecutor { task ->
        Thread(task,"APL-profile-ipc").apply { isDaemon=true }
    }

    fun invalidate() {
        failed.set(true)
        worker.shutdownNow()
    }

    // One in-flight call per client; a timeout is UNKNOWN, not remote cancellation.
    // No automatic replay. Provider admission checks the original deadline under
    // the writer monitor, and admitted writes serialize with all newer operations.
    private fun <T> access(at: Long? = null, block: (ContentProviderClient,Bundle) -> T): T {
        if (failed.get() || Looper.myLooper() == Looper.getMainLooper()) throw VpnProfileStoreUnavailable()
        val deadline = SystemClock.elapsedRealtime()+IPC_TIMEOUT_MS
        var acquired=false
        val request = Bundle().apply {
            putLong("deadline",deadline);putLong("session",session);putBinder("token",token)
            at?.let { putLong("at",it) }
        }
        try {
            val queueBudget=deadline-SystemClock.elapsedRealtime()
            if (queueBudget <= 0 || !operationLock.tryLock(queueBudget,TimeUnit.MILLISECONDS))
                throw VpnProfileStoreUnavailable()
            acquired=true
            if (failed.get() || SystemClock.elapsedRealtime() >= deadline) throw VpnProfileStoreUnavailable()
            val future = worker.submit<T> {
                if (failed.get() || SystemClock.elapsedRealtime() >= deadline) throw VpnProfileStoreUnavailable()
                val client = resolver.acquireUnstableContentProviderClient(uri)
                    ?: throw VpnProfileStoreUnavailable()
                client.use {
                    if (failed.get() || SystemClock.elapsedRealtime() >= deadline) throw VpnProfileStoreUnavailable()
                    block(it,request)
                }
            }
            val remaining = deadline-SystemClock.elapsedRealtime()
            if (remaining <= 0) throw VpnProfileStoreUnavailable()
            val result = future.get(remaining,TimeUnit.MILLISECONDS)
            if (failed.get() || SystemClock.elapsedRealtime() >= deadline) throw VpnProfileStoreUnavailable()
            return result
        } catch (_: Exception) {
            invalidate()
            throw VpnProfileStoreUnavailable()
        } finally {
            if (acquired) operationLock.unlock()
        }
    }

    private fun call(method: String, arg: String? = null, at: Long? = null): Bundle = access(at) { client,request ->
        val reply = client.call(method, arg, request)
        if (reply?.getBoolean("ok") != true) throw VpnProfileStoreUnavailable()
        reply
    }
    fun isAutoProfileSelection() = call("auto").getBoolean("bool")
    fun loadActive() = call("active").getBundle("profile")?.let { ResolvedProxyProfile(it.profile(),it.getString("password")) }
    fun loadProfile(id: String) = call("load",id).getBundle("profile")?.let { ResolvedProxyProfile(it.profile(),it.getString("password")) }
    fun listProfiles(): List<ProxyProfile> = access { client,request ->
        requireNotNull(client.query(uri.buildUpon().appendPath("profiles").build(),null,request,null)).use { cursor ->
            check(cursor.columnNames.contentEquals(PROFILE_COLUMNS))
            buildList {
                while(cursor.moveToNext()) add(ProxyProfile(cursor.getString(0),cursor.getString(1),
                    cursor.getString(2),cursor.getInt(3),ProxyType.valueOf(cursor.getString(4)),
                    cursor.getString(5),cursor.getString(6)))
            }
        }
    }
    fun getPrimaryProfileId() = call("primary").getString("id")
    fun getLastAutoProfileId() = call("lastAuto").getString("id")
    fun getRecentlyFailedProfileId() = call("failed").getString("id")
    fun getRecentlyFailedAtMs() = call("failedAt").getLong("at")
    fun getLastFailoverAtMs() = call("failoverAt").getLong("at")
    fun getRestorePolicy() = PrimaryRestorePolicy.valueOf(requireNotNull(call("restore").getString("policy")))
    fun getSiteExclusions() = requireNotNull(call("sites").getStringArrayList("entries")).toList()
    fun getAppExclusions() = requireNotNull(call("apps").getStringArrayList("entries")).toList()
    fun setLastAutoProfileId(id: String) { call("setLastAuto",id) }
    fun markRecentlyFailedProfile(id: String, atMs: Long) { call("markFailed",id,atMs) }
    fun clearRecentlyFailedProfile() { call("clearFailed") }
    fun setLastFailoverAtMs(value: Long) { call("setFailoverAt",at=value) }
    fun markVpnProcessRestartPending() { call("markRestart") }
    fun consumeVpnProcessRestartPending() = call("consumeRestart").getBoolean("bool")
    fun clearVpnProcessRestartPending() { call("clearRestart") }
}
