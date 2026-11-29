package ru.arvectum.proxylauncher

import android.app.Instrumentation
import android.os.Bundle
import ru.arvectum.proxylauncher.storage.*
import java.security.KeyStore
import javax.crypto.SecretKey

/** Only packaged in the disposable, network-disabled acceptance activity APK. */
class EnabledUiProbe:Instrumentation() {
    private var phase=""
    override fun onCreate(arguments:Bundle?) { super.onCreate(arguments);phase=arguments?.getString("phase").orEmpty();start() }
    override fun onStart() {
        val result=Bundle()
        try {
            val c=targetContext
            check(c.packageName=="ru.arvectum.proxylauncher.acceptanceui")
            check(c.checkSelfPermission("android.permission.INTERNET")!=android.content.pm.PackageManager.PERMISSION_GRANTED)
            val disk=ManagedPreferenceDiskVerifier(c.dataDir.toPath().resolve("shared_prefs/apl_mobile_profiles_v1.xml"))
            val gate=managedProfileGate(c)
            val key=KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
                .getKey("ru.arvectum.proxylauncher.managed_evidence.v1",null) as SecretKey
            val evidenceFile=c.filesDir.resolve("fixture-evidence")
            val baseline=disk.readVerified()
            when(phase) {
                "seed" -> {
                    runOnMainSync {
                        val store=SecureProfileStore(c)
                        val rows=store.listProfiles()
                        val anchor=rows.single { it.host=="anchor.invalid" }
                        val edited=rows.single { it.host=="edit.invalid" }
                        check(rows.size==2 && store.getPrimaryProfileId()==anchor.id)
                        check(edited.name=="Z edited" && store.managedOwner(edited.id)==null)
                        check(store.loadProfile(edited.id)?.password=="changed-fixture")
                        check(SecureSubscriptionStore(c).list().size==1)
                    }
                    check(disk.matches(baseline))
                    val evidence=ManagedRecoveryEvidence.create(baseline,baseline+("site_exclusions" to setOf("fixture-recovery.invalid"))).seal(key)
                    gate.acquire().lease!!.use { check(it.beginMutation(evidence)) }
                    evidenceFile.writeBytes(evidence)
                }
                "verify" -> {
                    check(gate.ordinaryWritesAllowed())
                    check(ManagedRecoveryEvidence.open(evidenceFile.readBytes(),key).classify(baseline)==ManagedRecoveryEvidence.State.BEFORE)
                }
                "unknown" -> {
                    val evidence=ManagedRecoveryEvidence.create(baseline+("site_exclusions" to setOf("before.invalid")),
                        baseline+("site_exclusions" to setOf("after.invalid"))).seal(key)
                    check(ManagedRecoveryEvidence.open(evidence,key).classify(baseline)==ManagedRecoveryEvidence.State.UNKNOWN)
                    gate.acquire().lease!!.use { check(it.beginMutation(evidence)) }
                    evidenceFile.writeBytes(evidence)
                }
                "verify-unknown" -> {
                    check(!gate.ordinaryWritesAllowed())
                    check(ManagedRecoveryEvidence.open(evidenceFile.readBytes(),key).classify(baseline)==ManagedRecoveryEvidence.State.UNKNOWN)
                }
                else -> error("Unknown fixture phase")
            }
            result.putString("result","PASS:$phase");finish(0,result)
        } catch(t:Throwable) {
            result.putString("result","FAIL:$phase:"+t.javaClass.simpleName)
            finish(1,result)
        }
    }
}
