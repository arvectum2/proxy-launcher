# Windows WinDivert physical service-process failure, 2026-11-30

Installed exact 61336f627eb643358d573e95213e95eabb345dbd; source test baseline 0001d5a96ff59df9ed048e6ad9bc4239a6cd0086. Actual service executable SHA256 e951af5a8b8e19c82a5e7ad7d8ec78695669bc08ed1a37f8bdbc9823236abe99. Owner authorized bounded administrator maintenance and confirmed elevation. No SCM recovery policy changes.

## Observed results

A disposable IPv4 listener pair and two byte-identical distinct fixture executables used the actual installed WinDivert service, driver and real ownership controller. The ordinary installed engine was left running with zero application exclusions. A separate elevated, one-shot recovery supervisor verified exact service image, LocalSystem account, SCM PID and retained process handle before terminating the service, and restarted only that same service in finally. The observer did not request restore until after actual traffic observation during the outage.

- Baseline selected PROXY, apply, selected DIRECT, unselected PROXY.
- Actual service process PID 13012 terminated; selected and unselected both returned PROXY while the fixture journal still recorded applied.
- Supervisor restarted service, new PID 7960. Stale fixture journal restored by the native protocol, and removed.
- Reapply selected DIRECT, unselected PROXY; restore removed exact resources and journal; selected PROXY.
- Final SERVICE_DEATH_FIXTURE PASS, zero stderr; no supervisor/recovery errors, fixture journal absent.
- Existing engine PID 15796 unchanged, PAC active, no production exclusions/journal, installed EXE and three config files match prior hashes. Final Doctor 11/11, Tailscale and WinDivert service Running.

This is physical service-process death and recovery, not only owner-process death. The restart was performed by the test supervisor, not autonomous SCM recovery. It proves service handles released enough for fixture traffic to return to the ordinary listener and a subsequent verified restore/reapply. It also reveals an actual stale-active-state defect: selected applications use the ordinary proxy route after service death, but the persisted ownership journal says applied. The production worker does not continuously verify service session health. Ordinary proxy mode is not a kill switch. The release gate remains open until detection, UI/diagnostics and recovery behavior are explicitly specified and independently tested. No claim that an instantaneous fail-closed guarantee is possible with the current packet redirection architecture.

Private receipts: TEMP/apl-0217-service-death/probe.log, probe.err, service-dead, service-restored, supervisor-finished, final-doctor.json. Unprivileged observer SHA256 EB21A789DB68CD614DA61F181BD05011485EE69C75EBAB1641AD40E079538838; one-shot host-bound supervisor SHA256 59FBB542D6862FF7DF1FBB688429269A0AAAC7CE8D20015764AFD2123568FA82. The supervisor remains private and is not a reusable privileged tool. Do not rerun the observer without independently preparing a fresh, verified, owner-consented recovery supervisor, exact service identity and disposable directory. No signing, publishing or merge.
