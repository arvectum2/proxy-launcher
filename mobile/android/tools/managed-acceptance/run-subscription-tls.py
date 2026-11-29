"""Real loopback TLS exchange with production fetch policies intact.
Only a disposable source copy receives test DNS, socket routing and trust configuration.
No real DNS lookup, external traffic, trust-store change or production source change.
"""
from pathlib import Path
import hashlib,os,subprocess,sys
here=Path(__file__).resolve().parent
if len(sys.argv)!=2: raise SystemExit("usage: run-subscription-tls.py OUT")
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
if any(out.iterdir()):raise SystemExit("Use empty output directory")
jdk=Path(os.environ.get("JAVA_HOME","/opt/homebrew/opt/openjdk@17"))
cache=Path.home()/".gradle/caches/modules-2/files-2.1"
def jar(g,n,v): return str(next((cache/g/n/v).glob("*/*.jar")))
k="org.jetbrains.kotlin";std=jar(k,"kotlin-stdlib","2.0.21")
compiler=[jar(k,"kotlin-compiler-embeddable","2.0.21"),std,jar(k,"kotlin-script-runtime","2.0.21"),jar(k,"kotlin-daemon-embeddable","2.0.21"),jar("org.jetbrains.intellij.deps","trove4j","1.0.20200330"),jar("org.jetbrains.kotlinx","kotlinx-coroutines-core-jvm","1.6.4"),str(next((cache/"org.jetbrains"/"annotations").glob("*/*/*.jar")))]
deps=[std,jar("com.squareup.okhttp3","okhttp","4.12.0"),jar("com.squareup.okio","okio-jvm","3.6.0")]
for file,digest in zip(deps[1:],('b1050081b14bb7a3a7e55a4d3ef01b5dcfabc453b4573a4fc019767191d5f4e0','67543f0736fc422ae927ed0e504b98bc5e269fda0d3500579337cb713da28412')):
    if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=digest: raise SystemExit('Fixture dependency digest mismatch')
base=here.parents[1]/"app/src/main/java/ru/arvectum/proxylauncher"
original=base/"importing/ProxySubscriptionFetch.kt"
source=original.read_text()
old='publicDns(hostname, source.host)'
assert source.count(old)==1
source=source.replace(old,'publicDns(hostname, source.host, FixtureTls::resolve)')
old='        .proxy(Proxy.NO_PROXY)'
assert source.count(old)==1
source=source.replace(old,old+'\n        .socketFactory(FixtureTls.sockets)\n        .sslSocketFactory(FixtureTls.tls, FixtureTls.trust)')
copy=out/"ProxySubscriptionFetch.kt";copy.write_text(source)
keystore=out/"tls.p12";classes=out/"probe.jar"
def run(*args):subprocess.run(list(map(str,args)),check=True,timeout=180,env=dict(os.environ,JAVA_HOME=str(jdk)))
run(jdk/"bin/keytool","-genkeypair","-keystore",keystore,"-storepass","fixture-only","-keypass","fixture-only","-alias","tls","-keyalg","RSA","-keysize","2048","-validity","1","-dname","CN=fixture.example.com","-ext","SAN=dns:fixture.example.com")
run(jdk/"bin/java","-Xmx1024m","-cp",os.pathsep.join(compiler),"org.jetbrains.kotlin.cli.jvm.K2JVMCompiler","-no-stdlib","-no-reflect","-jvm-target","1.8","-classpath",os.pathsep.join(deps),"-d",classes,copy,here/"SubscriptionTlsProbe.kt",*[base/"model"/(name+".kt") for name in ("ProxyProfile","ProxyImport","ProxyBatchImport","ProxyStructuredImport","StructuredJsonReader","ProxySubscriptionImport")])
run(jdk/"bin/java","-Xmx256m","-cp",os.pathsep.join([str(classes)]+deps),"ru.arvectum.proxylauncher.importing.SubscriptionTlsProbe",keystore)
print("Source SHA256:",hashlib.sha256(original.read_bytes()).hexdigest())
