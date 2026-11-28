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
import android.os.Parcel
import android.os.Process
import java.util.concurrent.atomic.AtomicBoolean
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

    override fun call(method: String, arg: String?, extras: Bundle?): Bundle {
        requireCaller()
        return synchronized(ManagedOrdinaryWriteGuard.monitor) {
            val result = Bundle()
            try {
                val needsId = method in setOf("load","setLastAuto","markFailed")
                val needsTime = method in setOf("markFailed","setFailoverAt")
                require(if (needsId) arg != null && arg.length in 1..512 else arg == null)
                require(if (needsTime) extras?.keySet() == setOf("at") else extras == null)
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
    override fun query(uri: Uri, projection: Array<out String>?, selection: String?, selectionArgs: Array<out String>?, sortOrder: String?): Cursor {
        requireCaller()
        require(uri.authority == requireNotNull(context).packageName + ".vpnprofiles" &&
            uri.pathSegments == listOf("profiles") && uri.query == null && uri.fragment == null &&
            projection == null && selection == null && selectionArgs == null && sortOrder == null)
        return synchronized(ManagedOrdinaryWriteGuard.monitor) {
            try {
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

    // An unstable client reports provider death instead of establishing a stable
    // dependency that lets Android kill this VPN process with the authority.
    // Never reacquire/retry a failed transaction: it may already have committed.
    private inline fun <T> access(block: (ContentProviderClient) -> T): T {
        if (failed.get()) throw VpnProfileStoreUnavailable()
        try {
            val client = resolver.acquireUnstableContentProviderClient(uri)
                ?: throw VpnProfileStoreUnavailable()
            return client.use {
                if (failed.get()) throw VpnProfileStoreUnavailable()
                block(it)
            }
        } catch (_: Exception) {
            failed.set(true)
            throw VpnProfileStoreUnavailable()
        }
    }

    private fun call(method: String, arg: String? = null, at: Long? = null): Bundle = access { client ->
        val reply = client.call(method, arg, at?.let { Bundle().apply { putLong("at", it) } })
        if (reply?.getBoolean("ok") != true) throw VpnProfileStoreUnavailable()
        reply
    }
    fun isAutoProfileSelection() = call("auto").getBoolean("bool")
    fun loadActive() = call("active").getBundle("profile")?.let { ResolvedProxyProfile(it.profile(),it.getString("password")) }
    fun loadProfile(id: String) = call("load",id).getBundle("profile")?.let { ResolvedProxyProfile(it.profile(),it.getString("password")) }
    fun listProfiles(): List<ProxyProfile> = access { client ->
        requireNotNull(client.query(uri.buildUpon().appendPath("profiles").build(),null,null,null,null)).use { cursor ->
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
