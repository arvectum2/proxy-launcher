# Windows native routing session loss: implementation candidate

Addresses the measured stale-applied defect in APL_WINDOWS_0217_SERVICE_DEATH_20261130.md, baseline a2ba954e.

## Acceptance contract

- Read-only status request on the existing version-1 pipe; strict frame/session/digest/resources. The service returns success only for its matching session and caller SID, live retained proxy process, both handles present, no stop or latched send/receive failure. No state mutation or reapplication from status.
- Apply is followed by status readback before publishing the system proxy. A legacy service rejecting status fails activation with cleanup/recovery evidence; ordinary no-exclusion operation is unchanged.
- With active exclusions the worker polls nominally every two seconds; each caller waits at most two seconds for status. Only one outstanding daemon probe per process; up to four read-only transport attempts within that caller budget, no replay of mutation or rejected responses. Failed verification latches loss and transitions the exact activated journal to restoring; explicit recovery/reconnect required. Existing proxy and PAC behavior continue, no automatic all-direct switch.
- GUI/Doctor/CLI obtain independent live verification rather than trusting an applied journal. A degraded state overrides normal green PAC status, Doctor fails state.engine_proxy, and repeated start refuses to hide degradation. Ordinary no-exclusion engine remains supported.
- This is bounded status detection, NOT a kill switch or a hard real-time four-second end-to-end guarantee. PAC self-heal and OS scheduling can delay worker polls; GUI polls nominally every ten seconds and bounded read-only pipe call may wait up to two seconds. During service loss traffic can fall back to ordinary proxy. No automatic service restart or silent rule reapplication. If a probe cannot be confirmed it may conservatively require explicit restore even when actual routing remains active.
- New warning strings Russian and English; other locales English fallback pending language review. Journal transition checks activated snapshot; existing filesystem transaction model is not a cross-process CAS. Existing apply/restore pipe I/O is not newly time-bounded. A blocked read-only daemon can retain its one slot; no unbounded thread accumulation.

## Verification

Physical Windows Python 3.14.10: 219/219 selected regression and new cases. Includes malformed/foreign/duplicate/negative status, stale journal across fresh controller, timeout/one in-flight, read-only collision retry, activation refusal before PAC, worker latch, UI/Doctor precedence. Native protocol C++ MSVC x64 /W4 /WX compiled and executed, WINDIVERT_SERVICE_PROTOCOL_PASS; SHA256 33bdd846dd47e1d76e6bfb7834f0a334ea4ef61e773a18b76fc13759d2c7b883. VM acceptance PowerShell parser PASS; extended native fixture checks valid/wrong-session/wrong-digest/restored status for IPv4/IPv6. Full local service build blocked by Windows security software on pinned official dependency archive; did not bypass/disable protection. Hosted CI full service build, exact installer and physical native status/GUI/Doctor fault acceptance remain open.

No deployment or service mutation; previously accepted 61336f62 remains running, engine PID15796, service PID7960. No exclusion rules or real settings changed. Release HOLD until new native candidate physically accepted and language/trust/release gates reviewed.
