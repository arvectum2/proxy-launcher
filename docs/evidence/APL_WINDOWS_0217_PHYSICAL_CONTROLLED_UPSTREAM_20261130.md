# Windows 0.2.17 - controlled upstream discrimination

Observed 2026-11-30 on physical ArutyunovNS. Source baseline 2fc5d75d1838638717bb400cbf276bff6bb0c04b; installed application and native service from 61336f627eb643358d573e95213e95eabb345dbd. The installed application SHA256 is ac06ba1ca233e70e857a674afc26be037c93bb5621223d2bfb9d0ddfb2154438.

## Scope and reproducibility

Use tools/run_windows_controlled_upstream_smoke.py in a dedicated temporary directory named apl-0217-controlled-upstream, with identical byte copies of the system curl.exe named selected.exe and unselected.exe. Run only with no existing application exclusions, no live routing journal, and a verified active ordinary engine. The harness starts an isolated source ProxyCore using ephemeral loopback listeners, controlled origin 127.0.0.2 and controlled upstream 127.0.0.1. It redirects diagnostic and no-proxy file paths to the fixture directory. No real upstream address or credentials are read; dummy authentication only. Actual native service, pipe, driver and ownership controller are used. The origin address is outside the fixture's bypass rules. The normal installed engine and network settings are not changed.

Results:
- selected HTTP and CONNECT before activation: UPSTREAM (2)
- selected HTTP and CONNECT with rule: ORIGIN (2)
- unselected HTTP and CONNECT with rule: UPSTREAM (2)
- selected HTTP and CONNECT after restore: UPSTREAM (2)

8/8, each with exact response body and exactly one expected server event, no unexpected upstream requests. Final CONTROLLED_UPSTREAM PASS; empty stderr, fixture ownership journal absent. Installed worker PID15796 and PAC unchanged; Tailscale and native service running. Raw evidence remains in the private fixture directory.

This proves actual WinDivert listener selection and transport distinction with controlled local endpoints. It does not prove external internet egress, packaged GUI operation, or service-process failure behavior.

## Remaining service failure gate

Read-only SCM inspection: installed ArvectumProxyWinDivertRouting is LocalSystem, Automatic, Running; no configured recovery actions were returned by sc qfailure. Current protocol has apply/restore only, no status query; runtime does not continuously verify active routing ownership. A service loss may invalidate application exclusions while the ordinary proxy remains available. This is a risk inferred from code, not a measured crash result. Do not advertise full-tunnel kill-switch guarantees.

Before physical service fault injection obtain owner consent for bounded administrator maintenance. Verify exact service image/PID, no user exclusions or active production routing session, independent ARC/Tailscale connection and an independent elevated recovery supervisor that restarts only the verified service in finally and checks its new PID. Activate disposable fixture, establish baseline selected/unselected traffic, terminate only the verified service, observe route/connection outcomes with synthetic origin/upstream, restart and verify new service PID, restore exact fixture journal, reapply and test, clean all fixtures, verify live APL Doctor and config hashes. Do not alter SCM failure policy, driver trust, unrelated processes, or real user routing. If service cannot be restored, stop and report; never declare exclusions active after loss without evidence. Packaged GUI and external endpoint distinction remain separate gates. Public trust REL-016 and release decision remain owner-gated.
