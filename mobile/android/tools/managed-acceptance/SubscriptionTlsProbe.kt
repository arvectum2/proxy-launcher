package ru.arvectum.proxylauncher.importing

import java.net.*
import java.io.*
import java.security.KeyStore
import java.util.Base64
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import javax.net.SocketFactory
import javax.net.ssl.*
import kotlin.concurrent.thread

/** Test-only transport: no socket may connect outside the local fixture. */
internal object FixtureTls {
    private val publicIp=InetAddress.getByAddress(byteArrayOf(8,8,8,8))
    private val loopback=InetAddress.getByAddress(byteArrayOf(127,0,0,1))
    lateinit var trust:X509TrustManager
    lateinit var tls:SSLSocketFactory
    var port=0
    var privateDns=false
    val attempts=AtomicInteger()
    fun resolve(host:String):List<InetAddress> {
        check(host in setOf("fixture.example.com","wrong.example.com"))
        return if(privateDns) listOf(publicIp,loopback) else listOf(publicIp)
    }
    val sockets:SocketFactory=object:SocketFactory() {
        override fun createSocket():Socket=object:Socket(Proxy.NO_PROXY) {
            override fun connect(endpoint:SocketAddress,timeout:Int) {
                val requested=endpoint as InetSocketAddress
                check(requested.address==publicIp && requested.port==443)
                attempts.incrementAndGet()
                super.connect(InetSocketAddress(loopback,FixtureTls.port),timeout)
            }
            override fun connect(endpoint:SocketAddress)=connect(endpoint,0)
        }
        override fun createSocket(host:String,port:Int):Socket=error("Unbounded socket factory overload")
        override fun createSocket(host:String,port:Int,localHost:InetAddress,localPort:Int):Socket=error("Unbounded socket factory overload")
        override fun createSocket(host:InetAddress,port:Int):Socket=error("Unbounded socket factory overload")
        override fun createSocket(host:InetAddress,port:Int,localHost:InetAddress,localPort:Int):Socket=error("Unbounded socket factory overload")
    }
}

object SubscriptionTlsProbe {
    @JvmStatic fun main(args:Array<String>) {
        require(args.size==1)
        val pass="fixture-only".toCharArray()
        val keys=KeyStore.getInstance("PKCS12").apply { FileInputStream(args[0]).use {load(it,pass)} }
        val km=KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm()).apply {init(keys,pass)}
        val tm=TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm()).apply {init(keys)}
        pass.fill('\u0000')
        FixtureTls.trust=tm.trustManagers.filterIsInstance<X509TrustManager>().single()
        FixtureTls.tls=SSLContext.getInstance("TLS").apply {init(null,arrayOf(FixtureTls.trust),null)}.socketFactory
        val serverFactory=SSLContext.getInstance("TLS").apply {init(km.keyManagers,null,null)}.serverSocketFactory
        fun response(code:Int,headers:String,body:ByteArray):ByteArray =
            ("HTTP/1.1 $code Fixture\r\nConnection: close\r\n$headers\r\n\r\n".toByteArray(Charsets.US_ASCII))+body
        val plain="http://fixture:fake@proxy.invalid:8080".toByteArray()
        fun test(name:String,wire:ByteArray?,host:String="fixture.example.com",privateDns:Boolean=false,cancel:Boolean=false,preCancel:Boolean=false,expected:Boolean=false) {
            val server=serverFactory.createServerSocket(0,1,InetAddress.getByAddress(byteArrayOf(127,0,0,1))) as SSLServerSocket
            server.soTimeout=10000
            FixtureTls.port=server.localPort
            FixtureTls.privateDns=privateDns
            FixtureTls.attempts.set(0)
            val requests=AtomicInteger()
            val serverFailure=java.util.concurrent.atomic.AtomicReference<String?>()
            val ready=CountDownLatch(1)
            val release=CountDownLatch(1)
            val serving=thread(isDaemon=true) {
                try {
                    server.accept().use { raw ->
                        val socket=raw as SSLSocket;socket.soTimeout=6000;socket.startHandshake()
                        val reader=socket.inputStream.bufferedReader(Charsets.US_ASCII)
                        check(reader.readLine()=="GET /list HTTP/1.1")
                        val headers=mutableMapOf<String,String>()
                        while(true) {
                            val line=reader.readLine() ?: error("Incomplete headers")
                            if(line.isEmpty())break
                            val split=line.indexOf(':');check(split>0)
                            headers[line.substring(0,split).lowercase()]=line.substring(split+1).trim()
                        }
                        check(headers["host"]==host && headers["accept-encoding"]=="identity")
                        check(headers["authorization"]==null && headers["cookie"]==null)
                        requests.incrementAndGet();ready.countDown()
                        if(cancel) release.await(6,TimeUnit.SECONDS)
                        wire?.let {socket.outputStream.write(it);socket.outputStream.flush()}
                    }
                } catch(e:Exception) {serverFailure.set(e.javaClass.simpleName)}
            }
            try {
                val fetch=ProxySubscriptionFetch("https://$host/list")
                if(preCancel) fetch.cancel()
                val result=if(cancel) {
                    val future=java.util.concurrent.FutureTask {fetch.load()}
                    thread(isDaemon=true){future.run()}
                    check(ready.await(5,TimeUnit.SECONDS))
                    fetch.cancel()
                    val value=future.get(5,TimeUnit.SECONDS)
                    release.countDown()
                    value
                } else fetch.load()
                if(expected) {
                    val item=checkNotNull(result) { name+" returned null; attempts="+FixtureTls.attempts.get()+", requests="+requests.get()+", server="+serverFailure.get() }.single()
                    check(item.host=="proxy.invalid" && item.port==8080 && item.password=="fake")
                } else check(result==null)
                if(privateDns || preCancel) check(FixtureTls.attempts.get()==0 && requests.get()==0)
                else if(host=="wrong.example.com") check(FixtureTls.attempts.get()==1 && requests.get()==0)
                else check(FixtureTls.attempts.get()==1 && requests.get()==1)
                println("PASS:$name")
            } finally {release.countDown();server.close();serving.join(2000)}
        }
        val valid=response(200,"Content-Length: "+plain.size,plain)
        test("tls_plain",valid,expected=true)
        val wrapped=Base64.getEncoder().encode(plain)
        test("tls_base64",response(200,"Content-Length: "+wrapped.size,wrapped),expected=true)
        test("tls_redirect_no_follow",response(302,"Location: https://fixture.example.com/other\r\nContent-Length: 0",byteArrayOf()))
        test("tls_auth_no_retry",response(401,"WWW-Authenticate: Basic realm=fixture\r\nContent-Length: 0",byteArrayOf()))
        test("tls_encoding_rejected",response(200,"Content-Encoding: gzip\r\nContent-Length: "+plain.size,plain))
        test("tls_declared_oversize",response(200,"Content-Length: 256001",byteArrayOf()))
        test("tls_stream_oversize",response(200,"Content-Type: text/plain",ByteArray(256001){65}))
        test("tls_hostname_rejected",valid,host="wrong.example.com")
        test("tls_private_dns_rejected",null,privateDns=true)
        test("tls_inflight_cancel",valid,cancel=true)
        test("tls_precancel",valid,preCancel=true)
        println("result=PASS")
    }
}
