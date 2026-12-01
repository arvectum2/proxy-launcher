# WinDivert protected maintenance admission, 2026-12-01

Baseline 9de1f7fe: CI 42 PASS, four publication skips, installer FAIL run46588796697/job142441177280. Cached repair returned 20, confirming error propagation. Diagnostic upload failed on mixed C:/D: roots. Repair root cause unknown. Stage logs within workspace. Real stale PID/.old/.new/Run cleanup fixture passes with isolated registry/CIM/process seams.

## Implemented
- Exact running service with matching commit, image, dependency manifest and verified marker: no service stop/copy or marker replacement.
- Uninstall requires complete ownership; removes only five known files and marker, verifies empty. Not a rollback transaction.
- Snapshot incoming files into protected storage and reverify before live mutation. Prevents byte drift, not unsigned package provenance risk.
- Fixed Program Files maintenance root, administrator/SYSTEM ACL and readback, exclusive FileShare.None handle across elevated Install/Uninstall. Serializes cooperating helpers only.
- CreateNew transaction.json with exact prior/incoming identities before mutation, Flush(true), byte readback. Retained rollback-* blocks new maintenance. No power-loss durability guarantee or automatic privileged recovery.
- 153/153 selected tests, native parser PASS, real exclusive lock handle exclusion/reacquisition. Mutation tests mock ACL/elevation/SCM; actual privileged acceptance pending. No maintenance root created on physical machine. Existing e7a36116 app/service/config hashes, PID13776, PAC and Tailscale unchanged.

## Proposed coordinated transaction (not implemented)
One bounded owner-consented native coordinator, no arbitrary-path privileged recovery endpoint. Bind executable inputs to trusted signed package and verified protected snapshot. Existing ProgramData Arvectum ancestor is user-owned and inherited directory rights need effective ACL/reparse/rename review; no silent shared ACL changes. Consider dedicated administrator-owned image location with separately reviewed migration, compatibility marker observational only.

Native coordinator holds lock and predecessor copy across unprivileged handover. States prepared -> native_applied -> application_verified -> committed or rollback_pending -> previous_verified. On timeout/cancellation/caller death/failed verification preserve evidence and refuse new work; rollback exact verified predecessor only. Never restart mixed prior app/new service absent proven rollback or exact unchanged identity. Lost commit ACK is ambiguous, not replay authorization. Bind phase messages to exact owner process/session, nonce, deadline, command allowlist and current hashes; no arbitrary paths or user-controlled elevated instructions. Retained intent requires explicit administrator-reviewed recovery.

Open: hosted repair diagnosis and exact CI, actual privileged ACL/rollback, coordinated commit/rollback and Inno metadata, secure image/ACL migration, physical final installer/GUI/locale QA, REL-016 trust/MOTW. Release HOLD. No signing/publication/merge.
