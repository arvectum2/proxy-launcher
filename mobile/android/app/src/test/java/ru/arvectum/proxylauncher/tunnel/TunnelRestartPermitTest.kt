package ru.arvectum.proxylauncher.tunnel

import org.junit.Assert.*
import org.junit.Test
import java.nio.file.Files
import java.nio.file.Path

class TunnelRestartPermitTest {
    private fun fixture(test:(Path)->Unit) {
        val dir=Files.createTempDirectory("apl-restart-test")
        try { test(dir) } finally { dir.toFile().deleteRecursively() }
    }
    private fun permit(dir:Path,boot:Int=8,pid:Int=101,started:Long=1000,now:Long=2000) =
        TunnelRestartPermit(dir,{boot},{now},pid,started)
    @Test fun absentAndSingleUse()=fixture { dir ->
        assertFalse(permit(dir).consume())
        assertTrue(permit(dir).issue())
        assertFalse(permit(dir).issue())
        val next=permit(dir,pid=102,started=2100,now=2200)
        assertTrue(next.consume())
        assertFalse(next.consume())
    }
    @Test fun sameProcessCannotConsume()=fixture {dir ->
        assertTrue(permit(dir).issue())
        assertFalse(permit(dir,now=2300).consume())
        assertFalse(permit(dir,pid=102,started=2300,now=2400).consume())
    }
    @Test fun rebootExpiryAndEarlierProcessRejected()=fixture {dir ->
        val scenarios=listOf(
            permit(dir,boot=9,pid=102,started=2100,now=2200),
            permit(dir,pid=102,started=2100,now=92001),
            permit(dir,pid=102,started=1999,now=2200),
            permit(dir,pid=102,started=2300,now=2200),
            permit(dir,boot=-1,pid=102,started=2100,now=2200))
        for(next in scenarios) {
            assertTrue(permit(dir).issue())
            assertFalse(next.consume())
            assertFalse(Files.exists(dir.resolve("vpn-restart-permit-v1")))
        }
        assertFalse(permit(dir,boot=-1).issue())
    }
    @Test fun malformedOversizeAndSymlinkNeverAuthorize()=fixture {dir ->
        val file=dir.resolve("vpn-restart-permit-v1")
        val next=permit(dir,pid=102,started=2100,now=2200)
        for(bytes in listOf("APL-RESTART-1\n8\n101\n1000\n2000".toByteArray(),
            "APL-RESTART-1\n08\n101\n1000\n2000\n".toByteArray(),ByteArray(129))) {
            Files.write(file,bytes)
            assertFalse(next.consume())
            assertFalse(Files.exists(file))
        }
        val external=dir.resolve("other")
        Files.write(external,"APL-RESTART-1\n8\n101\n1000\n2000\n".toByteArray())
        Files.createSymbolicLink(file,external)
        assertFalse(next.consume())
        assertTrue(Files.exists(external))
    }
    @Test fun discardAndSyncFailureFailClosed()=fixture {dir ->
        assertTrue(permit(dir).issue())
        assertTrue(permit(dir).discard())
        assertFalse(permit(dir,pid=102,started=2100,now=2200).consume())
        assertTrue(permit(dir).issue())
        val next=TunnelRestartPermit(dir,{8},{2200},102,2100){error("sync failed")}
        assertFalse(next.consume())
        assertFalse(permit(dir,pid=103,started=2300,now=2400).consume())
    }
}
