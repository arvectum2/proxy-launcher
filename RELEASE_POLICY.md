# Release and Version Policy

## 1. Canonical Repository and Sources

* **Canonical source of truth:** GitHub repository [`arvectum2/proxy-launcher`](https://github.com/arvectum2/proxy-launcher).
* **Canonical integration branch:** `main`.
* **Mirrors:** External mirrors (e.g., GitVerse) are downstream mirrors and do not serve as an independent source of truth.
* **Release binaries:** Pre-built binary archives (ZIP, EXE, DMG, tarball) committed directly into Git are historical artifacts only and are **not** canonical release distribution sources.

## 2. Versioning Scheme

Arvectum Proxy Launcher strictly follows **Semantic Versioning (SemVer 2.0.0)**:

```text
MAJOR.MINOR.PATCH
```

* **MAJOR:** Incompatible architectural shifts or breaking public contract changes (after 1.0.0).
* **MINOR:** New user features, capabilities, or verified platform support.
* **PATCH:** Bug fixes, security hotfixes, recovery stabilization, or packaging corrections without new functional scope.

While product versions are below `1.0.0` (e.g. `0.2.3`), minor releases may contain non-backward-compatible improvements, accompanied by mandatory release notes.

### Current Version Status
* **Canonical Product Version:** `0.2.17` (candidate; public desktop release remains 0.2.16)
* The presence of a version number in code or documentation indicates the software version baseline, **not** that a public release has already been published.

## 3. Engineering Milestones vs. Product Versions

Engineering milestones and backlog markers (such as `P0`, `P0.2`, `P0.4`, `RC2`, `final`, `latest`, `fixed`) represent internal project planning and QA milestones.

**Rules:**
* Engineering milestones are strictly internal metadata.
* Milestones are **never** part of the canonical product version string.
* Milestones must not be embedded in:
  * Public Git tags (`v0.2.3`, not `v0.2.3-P0.2` or `0.2.3 P0.2`).
  * GitHub Release titles or tags.
  * Windows executable metadata (`ProductVersion`, `FileVersion`).
  * Canonical release artifact filenames.
* Valid prerelease identifiers follow SemVer specifications only (e.g., `0.2.4-rc.1`, `0.3.0-beta.1`).

## 4. Git Tags

* **Stable releases:** `vX.Y.Z` (e.g., `v0.2.3`, `v0.2.4`, `v0.3.0`).
* **Prerelease builds:** `vX.Y.Z-prerelease.N` (e.g., `v0.2.4-rc.1`, `v0.3.0-beta.1`).

**Tag Rules:**
1. Release tags are **immutable**. Once published, a tag must never be moved or replaced.
2. Release tags must point directly to a commit on `main` that has green CI status.
3. If an issue is discovered after tagging/releasing, do not modify the tag; issue a new `PATCH` release.

## 5. Canonical Clean Build and Toolchain

Windows builds use a single canonical clean-build script:

* **Entrypoint:** `tools/clean_build_windows.ps1` (with `build_exe.bat` as a thin compatibility wrapper).
* **Base Python:** `3.12.10` x64 pinned in `BUILD_PYTHON_VERSION`.
* **Build toolchain:** Exact pinned dependencies in `requirements-build.lock.txt` (`pip==25.3`, `pyinstaller==6.22.0`).
* **Isolation:** Every build operates in a fresh, isolated virtual environment (`.build-venv`), preventing ambient/global package interference.
* **Process:** Clean -> venv -> install lock -> py_compile -> unit tests -> PyInstaller -> package -> internal/external SHA256 -> verify -> `build-result.json`.

## 6. Canonical Release Pipeline and Automation

Canonical distribution flow:
```text
source change
  -> Pull Request
  -> main
  -> green CI (exact-main Windows + Astra DEB + RED OS RPM + AppImage + macOS cloud packaging)
  -> trusted Mac mini Developer ID signing + Apple notarization for both macOS architectures
  -> version consistency and release-evidence validation
  -> Git tag (vX.Y.Z)
  -> GitHub Release workflow (.github/workflows/release.yml)
  -> canonical Windows tag builds + reuse of exact-main Astra/Linux DEB, RED OS RPM, AppImage and notarized macOS DMGs
  -> public SHA256SUMS.txt generation and verification
  -> GitHub Release publication
  -> verified independent GitVerse mirror
```

* **Workflow definition:** `.github/workflows/release.yml`.
* **Real publication triggers:** Only pushes of matching SemVer tags (`v*.*.*`) can trigger publication.
* **Tag consistency:** Pushed tag must strictly equal `v${VERSION}` (where `${VERSION}` is read from `VERSION`).
* **Main ancestry:** Tagged commit must be an ancestor of `origin/main`.
* **Prior green main CI:** Tagged commit must have preceding successful push runs on `main` for Windows P0 portable, Windows installer, the Linux Debian package workflow, the RED OS RPM workflow, the Linux AppImage workflow and macOS cloud packaging (Apple Silicon + Intel matrix), plus a successful exact-SHA manually dispatched macOS production signing/notarization run on the trusted Arvectum Mac mini and a successful exact-SHA Release Evidence Package.
* **Manual runs & PRs:** `workflow_dispatch` and `pull_request` triggers run validation/reusable build checks in safe dry-run mode and **never** publish releases.
* **Assets published:** Canonical Windows portable ZIP (`Arvectum-Proxy-Launcher-X.Y.Z-windows-x64-portable.zip`), Windows Installer (`Arvectum-Proxy-Launcher-X.Y.Z-windows-x64-setup.exe`), Developer-ID-signed and Apple-notarized macOS Apple Silicon DMG (`Arvectum-Proxy-Launcher-X.Y.Z-macos-arm64.dmg`), Developer-ID-signed and Apple-notarized macOS Intel DMG (`Arvectum-Proxy-Launcher-X.Y.Z-macos-x64.dmg`), Astra Linux amd64 Debian package (`Arvectum-Proxy-Launcher-X.Y.Z-astra-linux-amd64.deb`), RED OS x86_64 RPM (`Arvectum-Proxy-Launcher-X.Y.Z-redos-linux-x86_64.rpm`), portable Linux x86_64 AppImage (`Arvectum_Proxy_Launcher-X.Y.Z-x86_64.AppImage`), and one external checksum manifest (`SHA256SUMS.txt`) covering all public packages.
* **Prerelease handling:** SemVer prerelease identifiers (e.g. `0.2.4-rc.1`) are automatically flagged as GitHub prereleases.
* **Immutability:** Existing GitHub Releases cannot be overwritten or clobbered (`--clobber` is prohibited). Duplicate release attempts fail.
* **Developer workstation builds:** Ad-hoc binaries built manually on developer workstations remain local test/debug artifacts. Canonical public macOS DMGs must originate from the exact-main `macos-packaging` cloud build and then be promoted by an explicit exact-main `macos-production-signing` dispatch on the trusted Arvectum Mac mini. The local helper registers a one-job ephemeral GitHub runner with a one-time label, waits for the promotion run, then removes the registration. The production gate signs with `Developer ID Application: LLC ARVECTUM (VML75VY94V)`, notarizes with the canonical Arvectum Release Bot, staples the ticket and requires Gatekeeper acceptance before upload.
* **CI Artifacts vs. GitHub Releases:** GitHub Actions artifacts are temporary QA and pre-release test builds. GitHub Releases is the canonical public binary distribution channel.

### 6.1 Russian production signing policy

The canonical production trust strategy for the Russian market is defined by `release/APL_REL_009_RUSSIAN_PRODUCTION_SIGNING_ARCHITECTURE.md`.

* The release-signing priority is **Russia first**.
* The existing ООО «Арвектум» Rutoken-backed УКЭП is used for qualified detached signature of final release evidence once the real POC is completed.
* The intended embedded code-signing direction is ОТУЦ or an equivalent successor Russian code-signing mechanism after certificate profile, timestamping and target-OS verification are proven.
* A normal qualified certificate must **not** be assumed to be a Windows code-signing certificate; embedded signing requires a separately proven certificate/provider profile.
* Production private keys must remain non-exportable and owner-controlled; PFX/P12 export and token PIN storage in repository/cloud CI secrets are prohibited.
* Foreign code-signing providers are deferred to a future international compatibility track and are not a blocker for the Russian production baseline.
* Production Russian signing is **not yet activated**. APL-REL-010 must prove the real Rutoken/CryptoPro signing path before release publication is changed.

When Russian production signing is activated, the release flow must produce and publish at minimum `SHA256SUMS.txt`, `SHA256SUMS.txt.sig`, the signer certificate/public chain material required for verification, and non-secret `signing-evidence.json`.

## 7. Canonical Artifact Naming

Standard release filenames:

* **Windows Portable:** `Arvectum-Proxy-Launcher-X.Y.Z-windows-x64-portable.zip`
* **Windows Installer:** `Arvectum-Proxy-Launcher-X.Y.Z-windows-x64-setup.exe`

The installer is built from the same portable application binary and `VERSION` using `tools/build_windows_installer.ps1`. The repository contains an **Authenticode foundation** in `tools/windows_authenticode.ps1` and `.github/workflows/windows-authenticode.yml`, but **production signing is not yet activated**. APL-REL-009 makes the Russian signing architecture canonical. When embedded production code signing is activated, the portable application executable must be signed before portable packaging, and the installer executable must be signed after Inno Setup compilation; both signatures must be verified against the expected publisher before final checksums. The final checksum manifest is then qualified-signed through the approved Russian Rutoken/CryptoPro path before publication.
* **macOS Apple Silicon:** `Arvectum-Proxy-Launcher-X.Y.Z-macos-arm64.dmg`
* **macOS Intel:** `Arvectum-Proxy-Launcher-X.Y.Z-macos-x64.dmg` (when supported)
* **Astra Linux amd64:** `Arvectum-Proxy-Launcher-X.Y.Z-astra-linux-amd64.deb`
* **RED OS x86_64:** `Arvectum-Proxy-Launcher-X.Y.Z-redos-linux-x86_64.rpm`
* **Portable Linux x86_64 AppImage:** `Arvectum_Proxy_Launcher-X.Y.Z-x86_64.AppImage`
* **Generic Linux x86_64 tarball:** `Arvectum-Proxy-Launcher-X.Y.Z-linux-x86_64.tar.gz` (development/future distribution track; not part of the current public release set)
* **Checksum Manifest:** `SHA256SUMS.txt`

## 8. Checksum Manifest Policy

* Release checksums must be published in standard `SHA256SUMS.txt` format:
  ```text
  <sha256>  <filename>
  ```
* For GitHub Releases, `SHA256SUMS.txt` must cover every final downloadable product package (including ZIP, EXE, DEB, RPM, AppImage, DMG or tar.gz artifacts where published).
* Once the Russian production signing path is activated, checksum generation must occur after every byte-changing embedded signature operation, and the final manifest must be covered by the approved detached Russian electronic signature.

## 9. Platform Release Maturity

* **Windows (0.2.11):** Verified stable release track with LocalAppData isolation, DPAPI credential protection, rollback/recovery, process-ownership enforcement, installer lifecycle gates, and explicit WinINET system-proxy regression coverage.
* **macOS (production distribution):** Engineering, packaging and real-host functional acceptance are complete on Apple Silicon, including recovery/autostart, Safari/CFNetwork routing hardening and native Aqua UI. Exact-main Apple Silicon and Intel cloud builds are promoted only through the trusted Mac mini production-signing lane. Public DMGs are signed by `Developer ID Application: LLC ARVECTUM (VML75VY94V)`, use Hardened Runtime and secure Apple timestamps, are notarized by Apple with the canonical `Arvectum Release Bot`, have stapled tickets, and must pass Gatekeeper before they are eligible for release publication. Raw ad-hoc cloud DMGs remain QA inputs and are never published directly.
* **Astra Linux (0.2.11):** Verified stable amd64 release track on physical Astra Linux 1.8/Fly, with Debian packaging CI on Ubuntu 22.04/24.04, NetworkManager + GSettings PAC integration, exact rollback/recovery, autostart, and Firefox system-proxy acceptance.
* **RED OS (0.2.11):** Verified stable x86_64 RPM track on physical RED OS 8.0.3 Standard Desktop/KDE Plasma X11, with NetworkManager + KDE system-PAC integration, exact rollback/recovery, GUI Chromium system-proxy acceptance, clean remove/reinstall proof, and a dedicated `Linux / RED OS` product signature.
* **Generic Linux AppImage (0.2.11+):** public portable x86_64 distribution lane built from the same canonical Linux frozen application, with hash-pinned appimagetool/type-2 runtime, embedded runtime/third-party notices, exact-main CI reuse and checksum publication. Historical v0.2.9 remains immutable and does not gain this asset retroactively.
