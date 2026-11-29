package ru.arvectum.proxylauncher.tunnel

import java.nio.ByteBuffer
import java.nio.channels.FileChannel
import java.nio.file.Files
import java.nio.file.LinkOption
import java.nio.file.Path
import java.nio.file.StandardOpenOption

/**
 * Local, single-use authority for an automatic restart. Only the isolated VPN
 * process may access it while holding the lifetime profile lease. A database
 * handoff flag by itself is NOT authority: its acknowledgement may be lost.
 * No credentials or profile data are stored in this file.
 */
internal class TunnelRestartPermit(
    private val directory: Path,
    private val boot: () -> Int,
    private val elapsed: () -> Long,
    private val pid: Int,
    private val started: Long,
    private val syncDirectory: (Path) -> Unit = {
        FileChannel.open(it, StandardOpenOption.READ).use { channel -> channel.force(true) }
    },
) {
    private val file=directory.resolve("vpn-restart-permit-v1")

    /** Called only after the durable handoff acknowledgement, on the lifecycle owner. */
    @Synchronized
    fun issue(): Boolean = runCatching {
        val b=boot();val now=elapsed()
        require(b>=0 && pid>0 && started>=0 && now>=started)
        require(Files.isDirectory(directory,LinkOption.NOFOLLOW_LINKS))
        val bytes="APL-RESTART-1\n$b\n$pid\n$started\n$now\n".toByteArray(Charsets.US_ASCII)
        FileChannel.open(file,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,
            LinkOption.NOFOLLOW_LINKS).use { channel ->
            val buffer=ByteBuffer.wrap(bytes)
            while(buffer.hasRemaining()) require(channel.write(buffer)>0)
            channel.force(true)
        }
        syncDirectory(directory)
        true
    }.getOrDefault(false)

    /** Even malformed/stale permits are removed before returning. No retry. */
    @Synchronized
    fun consume(): Boolean {
        val bytes=runCatching {
            require(Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS))
            FileChannel.open(file,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS).use { channel ->
                val size=channel.size()
                require(size in 1..128)
                val buffer=ByteBuffer.allocate(size.toInt())
                while(buffer.hasRemaining()) require(channel.read(buffer)>0)
                require(channel.size()==size && channel.read(ByteBuffer.allocate(1)) == -1)
                buffer.array()
            }
        }.getOrNull()
        if(!discard() || bytes==null) return false
        return runCatching {
            val text=bytes.toString(Charsets.US_ASCII)
            val fields=text.split('\n')
            require(fields.size==6 && fields[0]=="APL-RESTART-1" && fields[5].isEmpty())
            val b=fields[1].toInt();val priorPid=fields[2].toInt()
            val priorStart=fields[3].toLong();val issued=fields[4].toLong()
            require(text=="APL-RESTART-1\n$b\n$priorPid\n$priorStart\n$issued\n")
            val now=elapsed()
            b>=0 && boot()==b && priorPid>0 && priorPid!=pid &&
                priorStart>=0 && priorStart<=issued && issued<=started && started<=now &&
                now-issued in 0..MAX_AGE_MS
        }.getOrDefault(false)
    }

    @Synchronized
    fun discard(): Boolean = runCatching {
        require(Files.isDirectory(directory,LinkOption.NOFOLLOW_LINKS))
        if(Files.deleteIfExists(file)) syncDirectory(directory)
        true
    }.getOrDefault(false)

    private companion object { const val MAX_AGE_MS=90_000L }
}
