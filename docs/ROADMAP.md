# Arvectum Proxy Launcher — дорожная карта всех платформ

## Постоянное решение владельца (подтверждено 01.11, 15.11 и 16.11.2026)

Сохранять действующую работающую рекламную интеграцию и монетизацию iOS без изменений. Это окончательное продуктовое решение, а не вопрос для повторного согласования. Не инициировать повторные исследования SDK, смену модели монетизации, отключение рекламы или пересмотр уже согласованной конфигурации в ходе обычной разработки. Не включать закрытый вопрос в активные блокеры, отчёты или напоминания владельцу. Возвращаться к нему только по новой прямой команде владельца либо при конкретной новой объективной ошибке, непосредственно препятствующей запрошенному действию. Сохранять прежние технические проверки работоспособности рекламы, не подменять реальные результаты и не заявлять непроверенное соответствие требованиям.

Продолжать активную инженерную задачу по .agent/current-task.yaml; исторические исследовательские документы не отменяют этого решения.


## 26.11.2026 — актуальный срез всех платформ

Этот срез имеет приоритет над датированными историческими записями ниже. Статусы исходников, приёмки и публикации разделены. По команде владельца Android возобновлён; остальные non-iOS платформы сохраняют прежнюю очередь.

| Платформа / канал | Публичная версия | Состояние и следующий gate |
|---|---|---|
| iOS App Store | 0.2.0 (48) | 0.3.0 (49) VALID, WAITING_FOR_REVIEW; AFTER_APPROVAL |
| macOS App Store | 0.2.22 (18) | READY_FOR_SALE; поддержка |
| macOS Developer ID DMG arm64/x64 | v0.2.16 | PAUSED; recovery PR #203/#207 и физическая приёмка |
| Windows x64 Setup/portable | v0.2.16 | PAUSED; WinDivert per-app реализован в main, не в публичном бинарнике |
| Astra Linux DEB | v0.2.16 | PAUSED; Astra SE 1.8/Fly physical PASS сохранён |
| RED OS RPM | v0.2.16 | PAUSED; RED OS 8.0.3/KDE physical PASS сохранён |
| Linux AppImage x86_64 | v0.2.16 | PAUSED; пакет опубликован |
| Android GitHub | android-v0.1.38 (39) | ACTIVE: одиночный, пакетный/TXT, QR-импорт и QR-экспорт в main; сканирование камерой в main; отправка QR в разработке |
| Android RuStore | Не подтверждена | Последний известный отказ 0.1.38 (39) от 06.10, пп. 2.12/12.1; повторной подачи нет |

Источники: App Store Connect API 26.11, GitHub Releases, [финальный iOS протокол](APL_IOS_030_UNIFIED_FINAL_CANDIDATE_2026-11-26.md). GitHub/GitVerse main при проверке 954a88f08aaccc35a9493eaea149826b7a120b75. Версии каналов независимы.

### P0 — iOS: завершение выпуска

- [x] Подписанный единый 0.3.0(49): миграция профилей/Keychain, legacy VPN smoke, 443 Swift, 464 Python, 87 subtests, 21/21 CI, PR #383 merged. WG, AWG1, VLESS Reality, QR/импорт, ручные HTTPS-подписки, encrypted backup и private manual CloudKit входят в согласованный scope.
- [x] CloudKit Production schema deployed; 47 release-note локалей, 94 скриншота, материалы зависимостей сверены; Франция исключена, остальные 174 территории сохранены.
- [x] Apple обработала build49 и приняла submission 26.11 08:55 МСК. Не отправлять повторно.
- [ ] Проверить READY_FOR_SALE и публичный выпуск; при отказе разбирать только конкретную причину.
- [ ] После выпуска: QR двух iPhone/камера/Share/VoiceOver, CloudKit два физических клиента и реальный save/reconnect. Production cloud exchange не проверен; native WAN/handoff отложен владельцем, не PASS.
- [ ] P1: Smart4 original-flow/независимый DIRECT/PROXY receipt, shared IP/IPv6/UDP/QUIC/path-change; production DIRECT только после приёмки. Native FIN #314 отдельно, после физической регрессии. Сверить открытые iOS PR с merged runtime, исключить дубли.
- [ ] P2: bounded автоматическое обновление подписок, дополнительные протоколы по спросу, редактура локализаций. Францию возвращать только после нужной документации и решения владельца.

### 26.11 — Android parity, возобновление по команде владельца

- [x] APL-ANDROID-IMPORT-PREVIEW-20261126: PR #387, exact-head 9ab7634f, 13/13 CI (две Android сборки), merged 36077609. Исходниковая интеграция завершена, устройство не проверено; публичный APK 0.1.38 неизменён.
- [x] APL-ANDROID-BATCH-IMPORT-20261126: PR #388 exact-head fe126098, 15/15 CI, merged 12654068. Пакетный/TXT импорт интегрирован, device/storage QA отдельно.
- [x] APL-ANDROID-QR-IMAGE-20261126: [Spec Kit 004](../specs/004-android-qr-image/spec.md), PR #389 exact-head a7843ddc, 15/15 CI, merged 2614136e. PNG/JPEG/WebP, iOS Share envelope; device QA отдельно.
- [x] APL-ANDROID-QR-EXPORT-20261126: PR #390 exact-head 7bca391c, 15/15 CI, merged bf443090; Kotlin→Swift parser PASS, физический обмен отдельно.
- [x] APL-ANDROID-QR-CAMERA-20261126: PR #391 exact-head 0924b179, 15/15 CI, merged b0d6d056. Camera2, explicit permission, bounded YUV, preview/Save; физическая камера отдельно.
- [x] APL-ANDROID-QR-SHARE-20261126: PR #392 exact-head 4a45368f, 15/15 CI, merged 005307c9. System chooser, repeat consent, memory-only PNG and expiring read-only URI; physical chooser QA separately.
- [x] APL-ANDROID-STRUCTURED-IMPORT-20261126: PR #393 exact-head e762c17c, 15/15 CI, merged d8a2c0f0, GitVerse main verified. JSON/XML/CSV, device QA separately.
- [x] APL-ANDROID-SUBSCRIPTION-IMPORT-20261126: PR #394 exact-head b077dc2a, 15/15 CI, merged 72489d98; GitVerse main verified. Manual HTTPS import, OSV exact-coordinate screen no entries; actual network/device and complete resolved graph review separately.
- [x] APL-ANDROID-SAVED-SUBSCRIPTIONS-20261126: PR #395 exact-head a32c2cd4, 15/15 CI, merged f9ac3f6b; GitVerse main verified. Encrypted URL catalog, manual additive review. Actual Keystore/device acceptance separately.
- [ ] APL-ANDROID-MANAGED-REFRESH-ROLLBACK: [Spec Kit 011](../specs/011-android-managed-refresh/spec.md). Planner/journal PR396, storage PR397, crash lock/marker PR398 merged (15/15 CI each; main d1bd0af8, mirror verified). Strict persistent XML verifier, authenticated recovery evidence and explicit one-shot acknowledgement for exact before/after state integrated into dormant adapter; PR399 merged e4818e1c (15/15 CI). VPN participant candidate holds process-wide gate before preference construction and retains lease across service teardown; prior PR400 head 67cd09e3 CI 15/15 PASS. Offline ownership detach/manual edit and authenticated first-import rollback candidate: 90 JVM and 41 Python Android contracts PASS. Reviewed ownership coordinator and ordinary write guard candidate implemented; previous PR400 head 999f5103 CI 15/15. Exact refresh/rollback one-shot review, catalog revision and replacement consent implemented; previous PR400 head 3cea7c54 CI 15/15. Exclusive patch preparation, primary/orphan preview and dormant lifecycle session candidate; 108 JVM/48 Python contracts PASS. Prior PR400 head bad6f33d CI 15/15; isolated API36 component acceptance 8/8 PASS (XML/fsync, Keystore, process lease, crash and cache/recovery), actual store/catalog 7/7 and offline actual VPN foreground lifecycle 3/3 PASS on API36; cumulative 18 named emulator cases. Prior PR400 head b997f167 CI 15/15; dormant reviewed dialogs 7/7 PASS, RU/EN recovery messages, 50 Python contracts; cumulative 25 named emulator cases. Localization repair e80e94bb CI 15/15 (40 sets x27 strings, AAPT2 PASS, no lint suppression); extended dialogs 10/10 PASS, cumulative 28 named emulator cases, 51 Python contracts. Guarded MainActivity wiring and authenticated fetch controller 4/4 PASS, 32 cumulative named emulator cases; 108 JVM/52 Python contracts. Activation false. Prior ab4382b8 CI 15/15 and actual private APK disabled-mode UI save/restart/remove smoke PASS. Reviewed owned credential edit and unprotected deletion implemented; 111 JVM/53 Python, 34 cumulative component probes; final downgrade guard runtime pending. Prior 8a6424bb CI 15/15; downgrade guard runtime PASS, 35 cumulative component probes, 55 Python contracts. Native ELF 4/4 packaging and JNI/consent/TUN 3/3 subchecks PASS; overall traffic FAIL (same UID fixture), separate client UID required. Superseding two-UID fixture abaab7d0: 746314e1 CI 15/15; native local payload/stop/system takeover PASS (6/6 normal, 7/7 revoke), cumulative 42 component/native checks. Prior 1246c280 CI 15/15; actual enabled MainActivity offline synthetic UI fixture 8/8 PASS manual and scripted, cumulative 50 checks, 57 Python contracts. Prior 555f0791 CI 15/15; extended actual enabled activity ownership/restart/recovery fixture 5/5 PASS, cumulative 55 named checks, 58 Python contracts. Prior 69e330ba CI 15/15; bounded actual VPN service 095d9d98 normal/revoke/pending/fresh PASS (8/8, 8/8, 9/9, 1/1), 111 JVM/59 Python, 66 cumulative named checks. Redundant restart flag write fixed; genuine mutation still yields stale cache, refused until restart. P0 single-writer candidate 8b7fab46: d5cc6506 CI 15/15; 111 JVM/63 Python; bounded actual service normal/revoke/initial Auto/pending/fresh 9/9, 9/9, 10/10, 10/10, 1/1 PASS, runtime IPC 6/6, other-UID denial and previous fixture APK upgrade with XML hashes unchanged. Immediate managed review/commit after real runtime writes accepted, ordinary edits preserved. P0 fixture ad4cf400: actual live Auto sticky handoff/new PID/backup payload PASS, simulated post-commit acknowledgement failure cleanup PASS, 2048-row cursor PASS; final seven-mode suite 60/60 and 65 Python contracts, prior bb2af85c CI 15/15. 418c9c60: actual authority-death IPC component 4/4, explicit reconnect 14/14, eight-mode network regression 74/74, runtime IPC 6/6 and capacity 2048 PASS; 111 JVM/66 Python, previous c1e14e43 CI 15/15. Unstable no-replay client. 32264fd9 bounded off-main IPC/admission fencing: final API36 network 96/96 across ten modes, runtime IPC 7/7 and 2048-row capacity PASS; 0450c111 real authority-death component 4/4, f8cf1ae5 controlled TLS 11/11 PASS. 111 JVM/69 Python, previous 0e637f0d CI 15/15. 5552702e/b3bb3c07 restart permit: final API36 120/120 across 13 modes, 116 JVM/70 Python, previous cb4100c4 CI 15/15. Actual before-ack kill denies fresh reconcile; after-permit kill restores backup payload and consumes permit; ordinary sticky handoff PASS. P0 live VPN authority loss, autonomous sticky scheduling after arbitrary external kill (not reproduced), authority UI during stall remain; Android public-network TLS/CA/DNS, physical network/minimum API and other release gates remain. Activation false. Unmodified default routing/DNS/other protocols, HTTP/TLS, physical/power-loss and linguistic/visual QA pending; flag false. Mixed/unknown recovery remains fail-closed. Still required: updated exact-head CI, physical lifecycle/FS and stale cache acceptance, catalog commit acceptance, manual edit/delete and recovery error UI, explicit review/rollback UI. No live managed mutation.
- [ ] Далее QR, структурированные форматы, подписки, backup, протоколы. Последний известный отказ RuStore 06.10 по 2.12/12.1; без повторной подачи неизменённого APK.
- Разработка Android возобновлена по шагам; публикация и подпись новых версий не разрешены автоматически. Остальные платформы остаются в согласованной очереди.

### Предлагаемая межплатформенная очередь после снятия паузы

| Приоритет | Направление | Следующий проверяемый этап |
|---|---|---|
| P1 | Android | Проверить RuStore 0.1.38(39), устранить конкретные замечания; затем матрица parity с iOS: QR, импорт, backup, native transports, subscriptions; Keystore/VpnService и независимый per-app egress |
| P1 | Windows APL-ROUTE | Сверить #241/#243 и открытые #237/#234/#233; install/portable, физический DIRECT/PROXY, crash/reboot rollback; подготовить отдельный v0.2.17+ |
| P1 | Windows APL-REL-016 | Обновить PR #161; Authenticode/SmartScreen, поставщик, расходы и ключи по отдельному решению |
| P1 | macOS | Store: сон/длительные соединения; Direct: #203/#207, arm64/x64, Developer ID/notarization, rollback и сохранность сторонних туннелей |
| P2 | APL-MAC-PERAPP | Direct feasibility source-app attribution, helpers, DIRECT/PROXY и recovery; Store capability-gated, MDM отдельно |
| P2 | Linux APL-LNX | DEB/RPM/AppImage, NetworkManager/Fly/KDE, install/update/uninstall и crash/reboot recovery; parity по техническим возможностям |
| P2 | APL-CONNECT-001 | Межплатформенная feature matrix относительно опубликованных бинарников и iOS 0.3.0; общие форматы, платформенные transport/secure storage; MTProto только Telegram handoff |
| P2 | APL-PROX-001..005 / APL-QRG-001..006 | Законное black-box исследование Proxifier/QRVPN; собственные split routing/gateway, локальный PoC и правовые/секретные gates |
| P2 | APL-TRAFFIC-001, ГОСТ, Marketplace | Исследования, архитектурная проверка и отдельное решение; APL-NODE-001/Arvectum Network остаются отложенными |
| P2 | Реестр ПО / Роспатент | Сохранить dossier v0.2.9, Astra/RED OS evidence, актуальные требования проверять перед подачей; подписание/подача владельцем |

Подробные исходные ID и критерии сохранены ниже; [iOS roadmap](APL_ACTIVE_IOS_ROADMAP_2026-11-11.md), [Proxifier/QRVPN и рынки](APL_IOS_020_GLOBAL_FEATURES_AND_MARKETS_ROADMAP_2026-11-02.md), [Network roadmap](../ARVECTUM_NETWORK_ROADMAP.md).

Текущая операционная задача — Android parity по команде владельца и read-only наблюдение Apple. Остальные платформы не активировать вне согласованной очереди. Для следующего этапа: Spec Kit/DoD, exact-SHA evidence, риск-ориентированные тесты, PR/CI, checkpoint. Существующий Watchdog сохраняется. Новые релизы, инфраструктура и расходы не разрешены обновлением карты.

## Исторический срез 11–16.11.2026 (заменён срезом 26.11)

**Текущая продуктовая разработка: только iOS.** [Каноническая активная iOS-дорожная карта](APL_ACTIVE_IOS_ROADMAP_2026-11-11.md). Исторические статусы ниже сохранены как доказательства прежних этапов; они не отменяют это решение.

- [x] **macOS App Store 0.2.22 (18) ВЫПУЩЕНА**, подтверждено владельцем 11.11.2026. Не путать с отдельным GitHub/GitVerse desktop v0.2.16.
- [x] **Android GitHub android-v0.1.38** опубликован; его RuStore-публикация отдельно не проверялась.
- [x] **Smart4** лабораторные доказательства и TTL merged (#350, CI 25/25).
- [ ] **iOS** — следующая подписанная сборка с QR/импортом/диагностикой, физический upgrade/Keychain и независимый PacketTunnel egress.
- [ ] **Non-iOS** — продуктовые работы приостановлены до нового решения; прежние roadmap-пункты остаются в истории.

---

## 16.11.2026 — оставшийся путь до релиза iOS 0.3.0

Актуальный четырёхэтапный план завершения релиза закреплён в [активной iOS-дорожной карте](APL_ACTIVE_IOS_ROADMAP_2026-11-11.md). Приоритет: сохранение ревизии, Release-конфигурация, архив/IPA, финальная приёмка. Статус blocked; не возвращаться к завершённым исходным проверкам.

## 06.11.2026 — Smart4 DEBUG original-flow: абсолютный TTL (без iPhone)

- [x] При source-only анализе найдено, что 60-секундное окно native trace считалось от **последнего**, а не первого события; тесты до исправления подтверждали ложноположительный поток в T+61 и занятую ёмкость 32/32 после истечения окна.
- [x] **PR #350 MERGED** (`f0ab33a2`, GitHub exact-head 25/25 SUCCESS): исправлены `summary` и `expire`, фиксированный TTL 60 с от первого native callback; 2 новых XCTest, focused 14/14 и full Swift197/197 PASS, iOS Python212 (1 skipped), unsigned ARM64 iPhoneOS Debug/Release и Simulator App+PacketTunnel BUILD PASS. Backward-clock/capacity fail-closed сохранены. [Подробности](APL_IOS_SMART4_ABSOLUTE_TRACE_TTL_2026-11-06.md).
- [ ] Аппаратный Smart4 2b.2 original PacketTunnel flow + независимый DIRECT/PROXY receipt и IPv6/QUIC/path-change приёмка остаются **незавершёнными**; production DIRECT не включён.

---

## 05.11.2026 — iOS offline sprint без iPhone

- [x] Однокомандный bounded Smart4 synthetic-loopback DIRECT/PROXY/CONNECT witness стенд; 7 негативных и реальных TCP regression tests, приватные 0600 файлы и автоматическое удаление. Тест **не** подтверждает физический PacketTunnel egress и не разрешает production DIRECT.
- [x] Исправлена BOM+whitespace обработка файлов импорта для JSON/XML/CSV/URL; Swift Core195/195, iOS Python212 (один skipped), unsigned ARM64 iPhoneOS Debug/Release и Simulator BUILD PASS.
- [x] Проведён технический аудит 64 языков и 320 `.strings`: 0 ошибок, 10 локалей в Simulator UI-navigation PASS. Это не самостоятельная проверка носителями языков.
- [x] Accessibility XXL Activity refresh: найдено ~39×20 pt, исправлено на 48×48 pt; реальный Simulator XCTest de/ar после прокрутки **1/1 PASS (34,095 с)**. Обычная навигация/импорт/10 локалей 4/4 PASS.
- [x] Simulator dark + Increase Contrast: компактные настройки и свайп-клавиатура 2/2 PASS. Synthetic QR UI на **подписанном** Simulator 1/1 PASS (без передачи секретов); unsigned QA не поддерживает фиктивный Keychain. Исходный светлый режим и настройки контраста восстановлены.
- [ ] Аппаратная Smart4 2b.2 original-flow→external egress, реальные Keychain upgrade и QR iPhone→iPhone остаются отдельно открытыми. [Отчёт](APL_IOS_OFFLINE_SPRINT_2026-11-05.md).

---

## 05.11.2026 — iOS 0.2.1 source: безопасная обработка ошибок импорта и исключений

- [x] PR #341: без вывода сырого NSError при сохранении, откате и переподключении Smart Exclusions, 25/25 GitHub CI, merge `64a7d3ce`.
- [x] PR #340: отмена системного Files Picker не создаёт ошибку импорта; реальные ошибки сохраняют безопасное отображение. Source merge `478738d4`, 25/25 CI, Swift181/181, iOS Python175 (один skipped), ARM64 iOS Simulator и iPhoneOS BUILD, 1/1 реальный системный Files Picker Cancel UI-тест симулятора.
- [ ] Не путать source с опубликованным бинарником: App Store iOS 0.1.41 публична, версия 0.2.0(48) **WAITING_FOR_REVIEW** по Apple API на 05.11; в ней ещё нет новых QR-функций и этих iOS 0.2.1 исправлений. Номер build/версию до отдельного релизного решения не менять.
- [ ] Дальше по отдельным gates: Smart4 физическая проверка true egress; 0.1.41→0.2.0 Keychain upgrade на отдельном тестовом iPhone; QR E2E после первого QR-содержащего релиза. Не переносить неподтверждённый native FIN draft PR #314 в main.

---

## 04.11.2026 — macOS root fix: TestFlight build16 REJECTED

- [x] Physical 65-minute QA FAIL: maximum 308 TCP / 172 CLOSE_WAIT; final 282/141. Availability-only PASS was a false positive. Do NOT ship build16.
- [x] Independent socket/trend acceptance evaluator with 8 passing regression tests; actual build16 log correctly rejected.
- [x] Kernel closewait watcher for blocked virtual writes, native live TCP FIN and session handoff regression 6/6 PASS.
- [x] Signed TestFlight 0.2.22 build17 installed; full 65-minute socket soak: max 48 TCP/31 CLOSE_WAIT, final 14/1, VPN and ARC stable.
- [ ] Overall build17 QA FAIL: two real HTTPS curl 28 timeouts out of 14 probes. Repeat diagnostic 65-minute test with backup website probes; no public release until full pass.
- [x] Signed exact-source build18 Apple VALID and installed on MacBook; 32/32 HTTPS smoke PASS; App Store draft created with manual release.
- [ ] Full 65-minute build18 QA before PR #310 merge and public App Review submission.

## 04.11.2026 — macOS CLOSE_WAIT root fix (candidate for next release)

- [x] Root cause found in pinned Rust tun2proxy half-close join; native bounded cleanup implemented, 4 Rust tests including real TCP FIN passed.
- [x] macOS 96-session engine limit, Smart3 FFI retained, full Catalyst Debug build and 31 focused Python contracts passed.
- [x] Signed TestFlight 0.2.22 build16 installed on physical MacBook; three proxy profiles retained, 30/30 HTTPS 200, ARC/Tailscale online; prior public 0.2.21 backup preserved.
- [x] Build16 65-minute QA FAILED, build17 sockets stable but HTTPS gate FAILED twice; further diagnosis required. Details: docs/APL_MACOS_CLOSEWAIT_ROOTFIX_20261104.md.

## 04.11.2026 — порядок iOS-релизов и послерелизная приёмка QR (решение владельца)

- [x] Подтверждено по исходникам: отправленная Apple **iOS 0.2.0 (48)** собрана из f0a93f8a **до** появления нового QR-обмена (b59801f6, PR #320). Следовательно, установить 0.2.0 на второй iPhone недостаточно для проверки QR.
- [x] APL-IOS-RELEASE-SOURCE-GATE: локальная проверка Git-источника будущей сборки на включение QR-передачи и безопасной диагностики, без ложных утверждений о содержимом подписанной IPA и о статусе Apple. [План и команды](APL_IOS_021_RELEASE_SOURCE_AND_POSTRELEASE_QR_2026-11-04.md).
- [ ] По решению владельца **реальный QR-обмен между двумя iPhone и VoiceOver проверяем после появления в App Store первой версии, действительно содержащей QR**, а при обнаружении ошибок выпускаем отдельное исправление. Это осознанный перенос только двухустройственной приёмки, не отмена регрессионного CI, проверки подписи, приватности и безопасности VPN.
- [ ] Для будущей QR-содержащей версии: фиксировать точный исходный commit, проверить включение функции в собранный архив, пройти стандартные релизные проверки; номер версии и build не менять до отдельного релизного решения. Неразрешённый native FIN/CLOSE_WAIT draft PR #314 в релиз автоматически не включать.

---

## 04.11.2026 — iOS: передача одного профиля через QR

- [x] APL-IOS-PROFILE-QR-SHARE-001: source-only реализация кнопки у каждого прокси, явное предупреждение о передаче логина/пароля, QR и системного Apple Share Sheet. Получатель может открыть APL по ссылке или сканировать встроенной камерой APL, посмотреть предварительные данные и одним действием импортировать; дубликаты пропускаются, активный VPN не изменяется.
- [x] APL-IOS-PROFILE-QR-HARDWARE-PIXEL: на реальном iPhone 13 / iOS 27.2 прошла цепочка QR-кодека из production-исходников: генерация изображения → CIDetector → парсинг ссылки с проверкой имени, типа, хоста, логина и пароля. Отдельный QA-клиент без App Group/VPN установлен, запущен и удалён; рабочий APL 0.1.41 (46) не изменялся. [Отчёт](APL_IOS_QR_PHYSICAL_QA_2026-11-04.md).
- [x] APL-IOS-PROFILE-QR-SYSTEM-SHARE-HARDWARE: реальный iPhone 13 / iOS 27.2 подтвердил открытие UIKit UIActivityViewController с синтетическим QR-кодом и ссылкой; данные не отправлялись, камера присутствует, разрешение на неё не запрашивалось. Отдельное QA-приложение удалено, рабочий APL не затронут. [Отчёт](APL_IOS_QR_SYSTEM_SHARE_HARDWARE_2026-11-04.md).
- [ ] APL-IOS-PROFILE-QR-UI-HARDWARE:  XCTest физического iPhone не смог включить UI Automation (XCTFuture timeout); QA-сборка подтвердила системный Share Sheet. Реальные клики в основном APL, камера, AirDrop/VoiceOver и импорт на втором iPhone перенесены владельцем на период после первого QR-содержащего App Store релиза.
- [ ] APL-IOS-PROFILE-QR-SHARE-DEVICE: приёмка iPhone→iPhone, штатной камерой, AirDrop/сообщением, VoiceOver, IPv6/спецсимволами, без раскрытия секретов в журнал/аналитику. **Владелец перенёс эту двухустройственную проверку на период после выпуска QR-содержащей версии; возможные дефекты исправляются следующим релизом.** Остальные проверки безопасности и релизные гейты не отменяются.
- Семь новых строк: 13 явно переведённых языков + английский fallback для остальных. Исходные 64 каталога остаются неизменными. [Протокол](APL_IOS_PROFILE_QR_SHARING_2026-11-04.md).

---

## 04.11.2026 — iOS: отмена Files Picker без ложной ошибки

- [x] APL-IOS-FILE-PICKER-CANCEL: корректная отмена системного выбора файла больше не вызывает ошибку импорта. Только NSError(NSCocoaErrorDomain, NSUserCancelledError) считается отменой; реальные сбои чтения по-прежнему показываются. Swift Core176/176, Python171 (1 skipped), unsigned ARM64 Simulator App+PacketTunnel PASS. [Отчёт](APL_IOS_FILE_PICKER_CANCEL_2026-11-04.md).
- [x] **PR #340 MERGED**, `478738d4`, 25/25 GitHub CI SUCCESS после повторения отменённых macOS jobs; объединён с уже слитым безопасным откатом Smart Exclusions PR #341. На актуальном дереве Swift181/181, iOS Python175 (1 skipped), ARM64 Simulator и unsigned iPhoneOS App+PacketTunnel BUILD PASS, реальный Files Picker Cancel в симуляторе UI 1/1 PASS. Ни рабочий VPN/Keychain iPhone, ни отправленная Apple 0.2.0(48) не менялись.

---

## 04.11.2026 — iOS: консолидация после macOS 0.2.22

- [x] В отдельной интеграционной ветке поверх main с macOS PR #310 сведены iOS PR #330, #331, #332, #333, #335, #336: QR бинарная проверка, безопасные локализованные ошибки камеры/копии/профилей, JSON-импорт и порционное чтение файлов. Устранено пересечение в ProxyImportView, Xcode-проект пересобран, релизный macOS PacketTunnel не изменён. Swift171/171, Python168 (один skipped), unsigned ARM64 Simulator App+PacketTunnel BUILD, бинарные QR/JSON symbols и 64/64 локализаций PASS. [Протокол](APL_IOS_INTEGRATION_AFTER_MAC_RELEASE_2026-11-04.md).
- [x] Единый PR #337 **объединён с main** при 19/19 успешных GitHub CI, merge 268dfc6b; шесть исходных PR #330/#331/#332/#333/#335/#336 закрыты как superseded, отдельные истории сохранены.
- [ ] Будущий подписанный iOS-релиз и проверка импорта/Keychain на устройстве; двухайфонный QR E2E — после первого QR-релиза. Нативный PR #314 остаётся черновиком.

---

## 04.11.2026 — iOS Smart Exclusions: безопасный откат при ошибке

- [x] APL-IOS-SMART-EXCLUSIONS-ROLLBACK-SAFE: устранён вывод небезопасного текста NSError при неудачном сохранении исключений/откате/восстановлении VPN. Типизированные ошибки валидации не включают адреса или секреты; для связанных доменов и сообщений о восстановлении используются существующие переводы 64/64 языков, для остальных — ограниченный RU/EN fallback и фиксированные коды сетевых причин. Порядок записи, отмены, восстановления прежних правил и подключения VPN не изменён. 5 Swift unit, 4 Python source/locale, full Swift176/176, Python172 (один skipped), unsigned ARM64 Simulator App+PacketTunnel BUILD PASS. [Протокол](APL_IOS_SMART_EXCLUSIONS_ROLLBACK_SAFE_2026-11-04.md).

---

## 05.11.2026 — Smart4: native original-flow attribution, DEBUG-only

- [x] **PR #346 MERGED** (`533e80d5`, 19/19 GitHub CI): добавлен bounded volatile `Smart4OriginalFlowTrace`: единый native connection ID для событий оригинального TCP после fallback, адресное семейство физического direct-сокета и два направления payload. Проверка fixed QA-host alias, TTL 60 с, max 32 потока; конфликты и неполные события fail-closed. Это **свидетельство native engine, не доказательство независимого egress**. [Протокол](APL_IOS_SMART4_ORIGINAL_NATIVE_FLOW_TRACE_2026-11-05.md).
- [x] Подключён только к явно включённому физическому DEBUG `labScopedDirect` в `SmartFlowEventCollector`; Release-права DIRECT и production PacketTunnel policy не меняются.
- [ ] Для реального подтверждения original captured flow нужно сопряжение native ID с одноразовым token на независимом DIRECT/PROXY-сервере. Физический gate 2b.2 и IPv6/QUIC/path reset остаются открытыми.

---

## 05.11.2026 — Smart4: независимый тест LAN-транспорта на физическом iPhone

- [x] QA app с отдельным bundle ID на реальном iPhone 13: SharedCore Smart4 policy exact-host/shared-IP PASS, серверные DIRECT и synthetic CONNECT→PROXY свидетели по 1/1, 2/2 token-корреляция в TTL (1711/1739 мс), 24 focused Python, iOS Python199 (один skipped), Swift181 PASS.
- [x] QA app удалена с устройства, все 3 TCP listeners остановлены, одноразовые данные удалены. APL 0.1.41 не заменялся. [Физические результаты и границы](APL_IOS_SMART4_PHYSICAL_EGRESS_2026-11-05.md).
- [ ] **Smart4 PacketTunnel hardware gate 2b.2 открыт:** отдельные тестовые LAN-потоки не доказывают исходный NetworkExtension captured flow и real DIRECT/PROXY egress. Требуются debug-only original-flow correlation, независимые внешние наблюдатели, IPv4/shared CDN, IPv6, QUIC и network-revocation fail-closed. Production DIRECT не включать.

---

## 05.11.2026 — Smart Routing 4.0: лабораторный TCP witness (подготовка 2b.2)

- [x] **PR #343 MERGED** (`bdae1c26`, 13/13 GitHub CI): изолированный no-forwarding TCP witness-сборщик для отдельных DIRECT/PROXY наблюдателей: одноразовый 128-битный токен, bounded JSONL, 120-секундный стенд, 256 проб; только агрегаты без host/IP/секретов. Лабораторный TCP/ACK loopback, 17/17 adversarial, iOS Python192 (1 skipped), Swift181 PASS; Windows защищённый writer fail-closed (POSIX-only), без интеграции в PacketTunnel. [Протокол](APL_IOS_SMART4_EGRESS_WITNESS_2026-11-05.md).
- [ ] Физический gate 2b.2 **не закрыт**: loopback и файлы свидетельств не подтверждают egress настоящего iPhone. Требуются раздельные внешние DIRECT/PROXY наблюдатели, подтверждение подлинного PacketTunnel потока и независимого физического маршрута; production DIRECT не расширять.

---

## 04.11.2026 — Smart Routing 4.0, этап 1: причины решений без изменения сети

- [x] APL-IOS-SMART4-PROVENANCE: чистая модель причин DIRECT/PROXY (MANUAL, APPROVED, NO_RULE, UNVERIFIED_HOST), приоритет ручного исключения, изоляция IP/чужого hostname, fail-closed для неверных имён и истёкших разрешений. Старый decide() сохраняет точный результат. Реальный PacketTunnel не изменялся; это подготовка диагностического слоя, не включённая пользователю функция.
- [x] Этап 2a: read-only объяснение причин из Smart4 в списке ручных и связанных исключений; локализация 64/64 готовыми ключами; без записи маршрутов. [Протокол](APL_IOS_SMART4_RULE_EXPLAINER_UI_2026-11-04.md).
- [x] Этап 2b.1: source-only агрегатор безопасного сравнения предлагаемого маршрута Smart4 с независимо подтверждённым Smart3; хранит только ограниченные числовые счётчики, запрещает трактовать известный IP как доказанный маршрут. Не подключён к рабочему PacketTunnel, по умолчанию выключен. [Спецификация](APL_IOS_SMART4_AGGREGATE_DRYRUN_2026-11-04.md).
- [ ] Этап 2b.2: независимая физическая аттестация исходящего маршрута в контролируемом лабораторном потоке, без записи личной истории сайтов. До этого нельзя утверждать, что фактические пути Smart3/Smart4 совпадают.
- [ ] Этап 3: управляемая физическая приёмка точного IPv4/IPv6 host egress, общего CDN-IP, UDP/QUIC, смены сети и отката; без доказательств не расширять автоматически DIRECT.
- Техническая спецификация: [Smart4 provenance](APL_IOS_SMART4_PROVENANCE_2026-11-04.md). Изменений в текущей iOS 0.2.0 App Review и рабочих VPN нет.

---

## 04.11.2026 — iOS 0.2.1: следующий инженерный этап (после подачи 0.2.0)

- APL-IOS-021-CONNECTION-DIAGNOSTICS: PR #312 **уже объединён с main** (b9168e36); исправлен вывод необработанных NSError.localizedDescription в UI соединений/подготовки VPN. Пользователь видит только стабильный код (DNS, TCP, HTTP 407, VPN и др.) и проверенную локализованную подсказку; 64/64 языка имеют используемые ключи. Swift Core 139/139 PASS, iOS Python source suite 104 tests / 1 skipped, ARM64 iOS Simulator app+PacketTunnel BUILD PASS. Диагностика не входит в уже загруженную Apple 0.2.0(48), текущая заявка не изменялась. [Протокол](APL_IOS_021_CONNECTION_DIAGNOSTICS_2026-11-04.md).
- Следующий P0: независимое доказательство настоящего опубликованного 0.1.41→0.2.0 Keychain upgrade на отдельном тестовом iPhone; модельная/симуляторная проверка 8/8 и source schema уже есть. Не трогать рабочий iPhone.
- [ ] APL-IOS-021-CLOSEWAIT-HALFCLOSE: **draft PR #314** (Rust tun2proxy, upstream FIN 2 с и client FIN 30 с) остаётся **BLOCKED для релиза**. Тестовый PR #328 объединён только с веткой черновика: 23/23 Rust, 25 циклов × 6 тестов = 150/150 PASS (500 настоящих loopback TCP FIN), 135/135 Swift, 111 Python (1 skipped), native iPhoneOS/ARM64 Simulator lib BUILD PASS; GitHub PR #328 7/7 CI SUCCESS. Патч production не изменён, только cfg(test). До включения в main требуются отдельные физические FIN/CLOSE_WAIT, Safari upload/download, Wi-Fi/LTE, failover и проверка риска обрыва долгой загрузки. [Отчёт](APL_IOS_021_NATIVE_HALFCLOSE_STRESS_2026-11-04.md).
- Следующий P1: профилактика накопления TCP/CLOSE_WAIT только после отдельного диагностического root-fix macOS; не переиспользовать непроверенные фиксы движка и не дублировать готовую ConnectionPressurePolicy.
- Дальше: Smart Routing 4.0 и общая модель правил; iCloud/CloudKit и APL Gateway остаются независимыми будущими релизами и требуют своих технических/продуктовых гейтов.
- Сборка 0.2.1 не опубликована и номер build не повышался: работа в source-only ветке, 0.2.0(48) продолжает Apple App Review. Proxy Launcher Watchdog остаётся выключенным.

---

## 04.11.2026 — iOS 0.2.0 (48): релизный срез, заменяет устаревшую очередь от 02.11

**ИТОГ 04.11:** GitHub PR #306 объединён в main (99f73ce42b2); PR #296 и #302–#305 закрыты как superseded. Все 16/16 GitHub CI завершились успешно. Версия iOS 0.2.0(48) находится на Apple App Review, WAITING_FOR_REVIEW; до решения Apple ещё не опубликована.

**Факт Apple API:** iOS 0.1.41(46) уже `READY_FOR_SALE`; iOS 0.2.0 создана, подписанный IPA из прошедшего физическую приёмку Smart3 `f0a93f8a` доставлен и принят Apple (`VALID`, build 48), привязан к версии. 47 локализованных релизных заметок обновлены, 94 наследуемых скриншота в статусе `COMPLETE`. Apple приватность/реклама не менялись. [Релизный протокол](APL_IOS_020_PUBLIC_RELEASE_2026-11-04.md).

- [x] `APL-SMART3-DEVICE-001`, `APL-SMART3-EGRESS-001` — техническая модель на настоящем iPhone: TCP/Safari exact-host DIRECT для IPv4 и IPv6, раздельные shared-CDN hostname PROXY/DIRECT, ограничение raw IP и QUIC/DoH, смена Wi-Fi/LTE, TTL/rollback; Rust 17/17, Swift 132/132 (плюс новые миграционные тесты), Python 176/176+73. Apple App Review остаётся **внешним**, а не инженерным gate; предсогласование DTS не требуется по решению владельца.
- [x] `APL-IOS-020-RSYA-REAL` — аппаратные показы основного баннера и native, оба production unit сохранены; SDK в подписанной IPA.
- [x] `APL-IOS-020-APPLE-BINARY` — Apple Distribution app/PacketTunnel и IPA подписи, 64 локализации, `VALID` upload, 47 WhatsNew/94 screenshots, encryption declaration и attach.
- [ ] `APL-IOS-UPGRADE-020` — frozen-схема и 0.1.41(46)→0.2.0(48) in-place симуляторное обновление с восемью синтетическими App Group ключами **8/8 PASS**; настоящий опубликованный binary+Keychain upgrade на отдельном устройстве ещё **не доказан**. Не откатывать рабочие пользовательские профили ради QA.
- [ ] `APL-I18N-NATIVE-QA-020` — независимое подтверждение качества носителями, особенно малоресурсных языков, отсутствует; редакторский/технический QA проведён. Вести отдельно, не подменять самопроверку человеческой сертификацией.
- [x] `APL-IOS-020-PUBLICATION` — 16/16 GitHub CI PASS, PR #306 merged, Apple App Review 0.2.0(48) WAITING_FOR_REVIEW (фактическая публикация — внешнее решение Apple). Доработка CloudKit, Proxifier и Gateway — отдельные релизы.

**Исторические блоки ниже отражают состояние 02.11 и ранее**; в частности, утверждения о `Smart3 capability=false`, старом IPA, ожидающей Apple 0.1.41 и незагруженном 0.2.0 теперь устарели. Для принятия решений использовать этот раздел и релизный протокол, а не старые чекбоксы.

---

## 02.11.2026 — ТЕКУЩАЯ ОЧЕРЕДЬ APL (после финальной UI/UX-приёмки 64 языков)

### 02.11 — Smart Exclusions 3.0: обучение по ошибкам сайтов (новая задача)

- [x] **`APL-SMART3-DEVICE-TCP-001`:** 02.11 на физическом iPhone подтверждён **реальный** local-network TCP/CONNECT → `tun2proxy` → Swift event callback → App Group evidence (2 раздельных timeout sessions для синтетического `auth.qa-example.test`), нет silent DIRECT; UI probe/consent hardware XCTest PASS, исходный user app и профиль сохранены. [Аппаратный QA-протокол](APL_SMART3_PHYSICAL_IPHONE_QA_2026-11-02.md). Это **не снимает** отдельный egress gate.
- [ ] **`APL-SMART3-IPHONE-DIRECT-GATE`:** Apple-supported независимый DIRECT для конкретного домена и доказательство двух разных egress/IP на общем CDN-IP **не выполнены**. `NWParameters.requiredInterfaceType`/TLS не являются доказательством исключения из VPN. Apple App Proxy режим на iOS требует управляемого MDM per-app VPN и не заменяет наш consumer client. 0.2.0 HOLD.

- [x] **`APL-SMART3-LEARNING-CORE`**: модель 2 ошибки разных TCP соединений при исправном proxy → independent noproxy A/B → 2 успешных сравнения → правило 24h, throttle 60 с, user deny, rollback и локальная bounded App Group память. iOS exact-domain DIRECT capability **false**, IP-wide маршруты автоматически не добавляем. [Проверка и ограничения](APL_SMART_ADAPTIVE_ROUTING_2026-11-02.md).
- [x] **`APL-SMART3-SENSOR-001`**: реальные сигналы proxy timeout/refused + успешного CONNECT для каждого host из pinned Rust `tun2proxy`, без расшифровки TLS и сбора данных.
- [ ] **`APL-IOS-020-RELEASE-GATE`**: iOS 0.2.0 **НЕ отправлять** до закрытия Smart 3.0: подключённые TCP-сигналы ≠ безопасный independent exact-host DIRECT, без него нет полной автоматизации A→auth.A. Тестовый UI предлагает ручное подтверждение с предупреждением общего IP. Источники: Apple TN3120 + NE excludedRoutes IP-only; подробности [Smart 3.0](APL_SMART_ADAPTIVE_ROUTING_2026-11-02.md).
- [x] **`APL-SMART3-UI-001` (03.11):** счётчик проблемных сайтов на вкладке «Настройки» и обновление при возврате из Safari, без фонового мониторинга или автоматического изменения сетевых маршрутов. Simulator 2/2 UI PASS, реальный iPhone 1/1 PASS без подключения VPN, исходный .app восстановлен и ключи профилей побайтно совпадают; 0.2.0 остаётся заблокирован платформенным gate.
- [ ] **`APL-SMART3-EGRESS-001`**: Apple-supported independent noproxy probe и per-flow exact-host DIRECT без общих CDN-IP. Apple TN3120 не рекомендует подменять это локальным VPN-proxy listener или alternate-interface forwarding.
- [x] **`APL-SMART3-PHYSICAL-DIAGNOSTICS-001`**: iPhone 13, iOS 27.2: live PacketTunnel получил 1 healthy + 2 blocked CONNECT к реальным DNS host, Swift collector записал 2 сессии; при включённом VPN TLS через Wi-Fi независим от mock proxy, физический XCUITest PASS, VPN автоматически отключился, оригинальная `.app` восстановлена. [Протокол](APL_IOS_SMART3_PHYSICAL_EGRESS_QA_2026-11-02.md). **Это не per-host Safari DIRECT!**
- [ ] **`APL-SMART3-DEVICE-001`**: физический iPhone, пример A→auth.A, два подтверждённых выхода, смена сети и rollback. Не выдавать Core-подготовку за готовую автоматизацию сайта.


### 02.11 — Возврат к исходной задаче Smart Exclusions: A → B/C автоматически

- [x] **`APL-SMART-DEPENDENCIES-AUTO-20261102`** — 119/119 Swift, 11/11 Python, 4/4 selected UI XCTest PASS: при добавлении домена APL автоматически сканирует HTML + реальные запросы WebKit, автоматически включает только подтверждённые двумя источниками безопасные first-party поддомены, предлагает слабые связи и сторонние B/C на подтверждение; UI показывает включённые автоматически, доступны повторный поиск и Undo. [Логика, доказательства и ограничения](APL_IOS_SMART_EXCLUSIONS_AUTODISCOVERY_2026-11-02.md).
- [x] **Отмена нежелательного Gateway**: отдельный сервер/новый тип iOS профиля удалён из текущей ветки, потому что это не соответствует запросу пользователя. Старые сетевые профили и Apple релизы не затронуты.


### 02.11 — Smart Exclusions 2.0: обнаруженные shared-IP конфликты закрыты, точное доменное исключение ещё нет

- [x] **`APL-SMART-FLOW-001A` (Rust classifier / эксперимент, НЕ DIRECT egress):** добавлен и pin-версионирован `tun2proxy-flow-intent.patch` к существующему `tun2proxy v0.8.3`: exact QNAME, привязанный к виртуальному IP конкретной TCP-сессии, исключение raw IP/wildcard/неразрешённого SNI. Новый CLI `--flow-direct-candidate` **не активирован в iOS**, кандидат остаётся на прежнем прокси; 8/8 Rust tests PASS, reproducible patch apply и cross-compile iPhoneOS+Simulator, ARM64 simulator app BUILD. [Платформенное архитектурное решение / Apple TN3120](APL_SMART_FLOW_PER_CONNECTION_ADR_2026-11-02.md).
- [ ] **`APL-SMART-FLOW-002` (platform feasibility / требуется решение):** Apple TN3120 не рекомендует локальный listener/proxy в Packet Tunnel или произвольную пересылку захваченного трафика через другой интерфейс. До разрешённого API + физического split-egress E2E **не включать прямой per-flow маршрут**; риск неизвестного shared-IP при legacy excludedRoutes остаётся.


- [x] **`APL-SMART-SHAREDIP-GUARD-020`:** новый `SharedIPRouteGuard` включён в iOS `PacketTunnelProvider`: адреса разрешённого домена не получают прямой `/32`/`/128` маршрут, если известный pending/rejected домен разделяет этот IP (IPv4/IPv6, канонизация IPv6); неопределённый DNS для отрицательной записи — fail closed, budget 32 DNS-запроса на запуск. Точный исходный конфиг прокси и пользовательские разрешения сохранены. [Технический отчёт, тестовые доказательства, ограничения](APL_IOS_SMART_EXCLUSIONS_SHARED_IP_GUARD_2026-11-02.md).
- [x] **Контролируемый TCP live-lab:** продемонстрировано, что старый IP-wide bypass выпускает неразрешённый host на том же IP, а guarded-plan при известной коллизии переводит все конфликтующие подключения в PROXY; связанные HTML/JS/CSS/API на бесконфликтном адресе выходят DIRECT. **113/113 Swift**, 8/8 Python, ARM64 Simulator BUILD PASS. Реальный `www.gosuslugi.ru` недоступен с текущего Mac; `gu-st.ru` отдаёт HTTP 403, `arvectum.com` HTTP 200 — физический iOS E2E не подменять DNS/loopback тестом.
- [ ] **`APL-SMART-FLOW-001` / BLOCKED для полной гарантии:** глобальные Apple `excludedRoutes` *не умеют различать неизвестный сторонний домен на shared CDN IP*. До физически принятого точного per-flow маршрутизатора `TUN → QNAME → DIRECT/PROXY` полного безопасного исключения чужих сайтов **нет**. Этот пункт не объявлять выполненным; не включать необоснованные обещания или сетевые bypass-оптимизации в текущий App Store релиз. Existing user iPhone/Apple Review/ads/privacy не затронуты.


**Единственный оперативный индекс на 02.11.2026.** [Приоритетный план по этапам и Definition of Done](APL_EXECUTION_PLAN_AFTER_IOS_64_UIUX_2026-11-02.md). Ниже — журнал исторических фактов и предыдущие срезы; прежние «current»/P0 или `[ ]` о 50/53 языках не являются актуальными после завершения 64 языков. Проверено: branch `feat/ios-020-product-plan-20261101`, Draft PR #296; iOS 0.2.0 (48). **Релиз iOS не отправлен в Apple.**

| Порядок | ID / платформы | Состояние | Что реально делаем дальше |
|---|---|---|---|
| **DONE** | `APL-I18N-050`, `APL-I18N-FSU15`, `APL-IOS-020-FINAL-64-UIUX` / iOS | **64/64 UI-языка, 320 `.strings`, 50/50 offline ASO-локализаций, 100 screenshots**. UI-автоматизация вкладок 64/64, 16 углублённых языков, XXL 11 новых + de/ar, 39/39 адресных Python PASS. | Не повторять перевод/UX QA без новых изменений; отдельная редактура носителями остаётся публикационным gate |
| **P0 / 1** | `APL-IOS-UPGRADE-020` / iOS 0.2.0 | **Не закрыто**: не аттестована именно миграция финального App Store 0.1.41 → 0.2.0 | Сначала воспроизводимый симуляторный fixture, App Group/Keychain/profiles/группы/backup и rollback; потребует подлинный baseline 0.1.41 |
| **P0 / 2** | `APL-IOS-020-RELEASE-CANDIDATE` / iOS 0.2.0 | UI/сеть проверены, но имеющийся App Store IPA **устарел после новых 64 локализаций**; exact-head CI/новая подпись/выгрузка не закрыты | Freeze scope, release delta и ASO, новый signed IPA из финального tree, read-only check Apple Review 0.1.41; загрузка/публикация строго после разрешения владельца |
| **P0 / параллельно** | `APL-I18N-NATIVE-QA-020` / языки | Модельная смысловая редактура проведена; независимой проверки носителями пока **нет** | Пакет ключевых строк для human QA: вначале `tk/tg/ky/ka/hy`, затем прочие новые `be/az/kk/or/sl/uk`; правки по замечаниям и адресные тесты |
| **P1 / 3** | `APL-SMART-EXCL-020` / iOS | Graph/WebKit + approve/revoke/rollback; **detected shared-IP guard реализован и протестирован**, но IP-wide bypass неизвестных сайтов остаётся возможным | Отдельный `APL-SMART-FLOW-001` per-flow TCP/UDP direct/proxy и физический shared-CDN E2E; без такого proof нельзя обещать точность |
| **P1 / параллельно** | `APL-PROX-001` → `002..005` / desktop core | Proxifier/правила исследованы как план; **Windows per-app WinDivert уже физически реализован** | Сравнительная матрица существующего APL и Proxifier, оригинальный общий rule engine, адаптер к Windows, затем отдельные macOS/Linux gates |
| **P1 / параллельно** | `APL-QRG-001` → `002..006` / gateway | QRVPN-like — пока архитектурный план, своего продукта/сервера нет | ADR/threat model, потом непубличный PoC шлюза с server-only upstream secrets; QR/provisioning/коммерческий сервис в отдельных релизах |
| **P1 / отдельно** | `APL-MAC-020-REVIEW`, `APL-ANDROID-RUSTORE-001` | Последние зафиксированные срезы: macOS 0.2.20 build 10 TestFlight/65-min soak, **PR #274 MERGED**; Android 0.1.38 (39) RuStore moderation/manual | Прежде чем менять Apple/RuStore, read-only проверить фактические статусы, macOS App Review/build 10 и новые Apple agreement; только потом owner action |
| **P2 / позже** | `APL-I18N-MARKETS-175`, `APL-ICLOUD-EXCLUSIONS-001`, `APL-REL-016`, `APL-REG-001` | Storefront coverage, CloudKit, Windows native signing, государственные заявки — не закрыты как выпуск/подача | Региональная матрица, iCloud-entitlements отдельным решением, Authenticode и реестровая подача с человеческими условиями |

**Ближайшее автономное действие:** `APL-IOS-UPGRADE-020` с тестом миграции **с реального 0.1.41**, одновременно research/spec для `APL-PROX-001` и `APL-QRG-001`. `Smart Exclusions` ограничивать доказуемым поведением; не блокировать технический выпуск 0.2.0 будущим шлюзом/desktop драйверами. **Не изменять** App Store 0.1.41, live ASO/privacy label, два рекламных формата, реальные прокси, Watchdog и status Draft PR без нового решения.

---

## 02.11.2026 — iOS 0.2.0: финальная UI/UX-приёмка всех 64 языков

- [x] **APL-IOS-020-FINAL-64-UIUX:** визуальный проход **64/64** языков на компактном iPhone SE 3 (128 настоящих Home/Settings скриншотов), локализованная навигация/таббар 64/64 XCTest PASS. Исправлены обрезанные и наложенные названия вкладок в 28 языках, адаптивный выбор темы для длинных локализаций и полные меню языка/темы при Accessibility XXL, исправлены строки в 11 новых языках. [Протокол и снимки](APL_IOS_020_FINAL_64_LOCALE_UIUX_QA_2026-11-02.md).
- [x] **Углублённая регрессия:** 11 новых языков + RTL `ar/he/fa` и `fr/de` на Settings → Exclusions → Profiles → Import: **16/16 PASS**. Крупный шрифт: **11/11 + de/ar PASS**, 320 `.strings` lint, 39/39 targeted Python, 3/3 Keyboard/Settings/Navigation XCTest PASS; 8 dark-mode QA captures.
- [ ] **Релизный gate (не часть технической приёмки):** независимая языковая вычитка носителями, особенно малоресурсных языков; выпуск нового подписанного IPA только после разрешения владельца и учёта состояния 0.1.41 в Apple Review. Текущие ASO 50/50, реклама/privacy и реальный iPhone не изменены.

## 02.11.2026 — iOS 0.2.0: смысловая редакторская ревизия 11 новых языков

- [x] **Проверка post-Soviet UI / 11 языков:** самостоятельно сопоставлены важные действия и предупреждения с RU/EN, устранены **350** конкретных дефектных значений, включая опасную путаницу `VPN bypass`/`VPN block`, несанкционированную перезапись профилей, перепутанные connect/disconnect автоматизации и бессмысленный машинный текст на кнопках. **37/37** адресных тестов, **320/320** `plutil`, 64-language source audit и arm64 iOS Simulator BUILD (64 `.lproj`) — PASS. [Отчёт о редакторских правках](APL_IOS_020_POSTSOVIET_11_EDITORIAL_REVIEW_2026-11-02.md).
- [ ] **Отдельный публикационный gate:** независимая языковая проверка носителями, особенно `tk`, `tg`, `ky`, `ka`, `hy`. Самостоятельная вычитка моделью **не выдаётся за человеческую нативную сертификацию** 3 784 переводов. Текущий Apple Review 0.1.41 и карточка конфиденциальности не изменены.

## 02.11.2026 — iOS 0.2.0: языки всех 15 бывших союзных республик (работа над 64 UI локалями)

- [x] **APL-I18N-FSU15 / P1 — 64 языка интерфейса:** добавить полные каталоги для белорусского `be`, эстонского `et`, латышского `lv`, литовского `lt`, грузинского `ka`, армянского `hy`, азербайджанского `az`, казахского `kk`, туркменского `tk`, киргизского `ky`, таджикского `tg`. Существующие `ru`, `uk`, `uz`, `ro` обеспечивают языки остальных республик; итог **15 республик / 15 основных языков**, 11 новых языков × 344 ключа = 3 784 строки, **64 UI языка / 320 `.strings` файлов**. Включить native picker, системы выбора языка, адаптированные названия рекламы, идентификаторы протоколов и технический аудит. [Языковая матрица и ограничения](APL_IOS_020_64_POSTSOVIET_UI_LOCALIZATIONS_2026-11-02.md).
- [x] **Техническая редактура и контракты 64 языков:** 11 новых каталогов по 344 строки, чистые `%d` / `%@`, `host:port`, URL/протоколы, DNS/исключения и ключевые системные термины, контроль письменности и 64 рекламных подписей; 44/44 целевых теста и 320/320 `plutil -lint` — PASS. **Отдельно остаётся редакторская проверка носителями:** все 11 переводов первоначально созданы машиной, техническая проверка не удостоверяет полноценное языковое качество. [Отчёт](APL_IOS_020_64_POSTSOVIET_UI_LOCALIZATIONS_2026-11-02.md).
- [x] **Apple ASO без изменений:** официальных 50 App Store Connect локализаций уже подготовлено, 100 реальных App Store скриншотов; новые 11 UI языков поддерживаются *внутри приложения* без вымышленных ASO языковых кодов. Apple 0.1.41 под review, текущую заявку не трогать.

## 02.11.2026 — ИСТОРИЧЕСКИЙ продуктовый план до закрытия 64 языков: 50 ASO locales, Proxifier, QRVPN

**Решение владельца:** iOS 0.1.41 по-прежнему находится на App Review; 0.2.0 разрабатываем без нового App Store/TestFlight upload, merge и изменения текущей карточки. Подробный приоритизированный [план дальнейшей работы](APL_IOS_020_GLOBAL_FEATURES_AND_MARKETS_ROADMAP_2026-11-02.md) с ID задач, этапами реализации и Definition of Done.

- [x] **Инвентаризация локализаций Apple / APL-I18N-050:** App Store Connect официально поддерживает **50** вариантов метаданных для App Store в **175** странах/регионах. В iOS UI уже **50** языков, однако `ASO` готова только для **47/50** локализаций и **94** скриншотов. Точные недостающие Apple locales: `or-IN`, `sl-SI`, `uk`; в самом приложении нет `or`, `sl`, `uk`. Существующие переводы и ASO-источники не считать опубликованными.
- [x] **P0 / 0.2.0 — 53 языка UI / 50/50 Apple ASO:** добавлены Odia, словенский и украинский (+3×344 строк интерфейса); **53 `.lproj`, 265 `.strings`, 50 ASO-вариантов, 100 настоящих скриншотов iOS Simulator**. Код выбора языка, XcodeGen, метаданные, тесты и технические термины обновлены. **Отдельный gate перед публикацией:** независимая редакторская проверка носителями новых переводов, особенно Odia; текущие новые переводы — машинный черновик с адресной технической вычиткой, не профессионально сертифицированный. [Протокол](APL_IOS_020_53_LANGUAGE_COMPLETION_2026-11-02.md). App Store Connect не изменяли.
- [ ] **P0 / 0.2.0 — upgrade:** адресно проверить миграцию с финального Apple-одобренного 0.1.41 → 0.2.0, без потери Keychain, профилей, групп и `.aplbackup`, плюс окончательные release-скриншоты/ASO. Старые успешные физические тесты failover/VoiceOver без изменений сетевого кода не повторять.
- [ ] **P1 / APL-PROX-001..005 — обратный инжиниринг Proxifier (законный black-box) и собственная реализация:** матрица функций по платформам → независимый rule engine (process/domain/IP/port, direct/proxy/block, DNS) → desktop per-app routing на системных API → цепочки/резервы → безопасный обмен правилами. Не копировать закрытый код, не обещать недоступный iOS per-app enforcement. Исследование/движок можно начать в 0.2.0; полная совместимость — отдельные этапы.
- [ ] **P1/P2 / APL-QRG-001..006 — обратный инжиниринг QRVPN (законный black-box) и внедрение аналога в APL:** проверить server/client, QR/keys, NAT traversal → создать свой APL Gateway PoC → клиентские ключи/отзыв → серверные маршруты/мультиплатформенные клиенты → legal/security gate для SaaS. Upstream-credentials хранятся только на сервере; клиент видит адрес шлюза/внешний IP. В 0.2.0 только анализ и непубличный PoC, публичный сервис — последующий релиз.
- [ ] **P2 / APL-I18N-MARKETS-175:** карта всех **175** App Store витрин → применимый Apple ASO fallback → доступность/региональные ограничения (read-only) → постепенное расширение UI на языки вне официальных 50 метаданных там, где это технически оправдано. Не трактовать 175 витрин как 175 отдельных переводов.

**Историческая граница на тот момент (актуальные completed/pending — в оперативном индексе выше):** `PR #296` Draft; Apple 0.1.41 не трогать, рекламу/сведения о конфиденциальности не изменять, iCloud entitlements/новый Watchdog не включать. Все пункты с `[ ]` — **ещё не реализованы**. Исторические срезы ниже могут содержать устаревшие ожидания релиза; статус текущей очереди выше приоритетнее.

## 02.11.2026 — iOS 0.2.0: реальный обрыв TCP, автоматический A → «Резерв США» → A

- [x] **iPhone 13 / реальный TCP listener stop/restart**: XCUITest **PASS 1/1, 110,281 с**, автоматическое переключение A (`Нидерланды 2`) → B (`Резерв США`) → A и восстановление прямого IP после VPN OFF; два независимых HTTPS IP-сервиса подтвердили все этапы. Системный VPN остался ON при переходах, отключён по окончании. [Подробный протокол](APL_IOS_020_REAL_TCP_FAILOVER_2026-11-02.md).
- [x] Private NetworkExtension telemetry подтвердило `qa tcp upstream stopped`, `proxy unavailable`, `failover`, `qa tcp upstream restarted`, `primary restored`. Тестовый listener работал на loopback внутри iPhone, а не в удалённом дата-центре.
- [x] QA-инъекция полностью удалена; установлена обычная подписанная Debug 0.2.0(48), VPN OFF подтверждён отдельным XCUITest PASS, 3 профиля/10 настроек восстановлены побайтно, Keychain и инфраструктура коммерческих прокси не менялись.
- [ ] Отдельная расширенная приёмка (не препятствует завершению текущего функционального теста): физическая авария **удалённого upstream**/Wi-Fi/LTE и восстановление при смене сети. Нужен отдельный управляемый внешний стенд, без нарушения существующих коммерческих подключений.

## 02.11.2026 — iOS 0.2.0: аппаратный Auto failover с «Резерв США»

- [x] Реальный iPhone 13: VPN egress `Нидерланды 2` → `Резерв США` → `Нидерланды 2` при управляемой DEBUG-only имитации отказа health-probe **PASS 1/1 за 91,998 с**; два независимых HTTPS-сервиса подтвердили каждый переход, после VPN OFF исходный IP восстановился.
- [x] Обычный подписанный Debug 0.2.0(48) установлен вместо временного тестового; исходные 3/3 профиля и 10/10 полей настроек восстановлены побайтно, тестовый код и сервер удалены. [Протокол и ограничения](APL_IOS_020_MANAGED_US_FAILOVER_2026-11-02.md).
- [ ] Отдельный релизный gate: **реальное отключение и восстановление upstream TCP**, а не только моделирование health-check. Требует доступного iPhone управляемого тестового сервера; коммерческие прокси не отключать.

## 02.11.2026 — iOS 0.2.0: физические iPhone-гейты после разрешения владельца

- [x] Signed Debug iOS 0.2.0(48) установлен in-place; 3/3 профильных записи и 10/10 настроек сохранились. Read-only статус VPN `OFF` подтверждён до и после тестов.
- [x] **Два настоящих upstream** на iPhone по очереди дали VPN ON и изменённый egress IP в **двух независимых HTTPS-сервисах**; после OFF внешний IP вернулся к исходному, первоначальный выбранный профиль восстановлен.
- [x] **Реальный VoiceOver на физическом iPhone**: обнаружен и исправлен тестовый жест (focus vs activate); Settings → Exclusions открываются, Accessibility Audit 0 ошибок, тест PASS. VoiceOver возвращён в исходное состояние OFF.
- [x] Полное восстановление пользовательских данных по завершении: оригинальный App Group prefs **10/10 байт-эквивалент**, 3/3 профиля, SHA256 исходного и финального plist совпали; учётные данные не читали. [Подробности](APL_IOS_020_FINAL_ACCEPTANCE_2026-11-02.md).
- [ ] **Auto failover A→B→A при живом отказе провайдера** ещё НЕ проверен: нужны подконтрольный primary-upstream и возможность безопасно его остановить/восстановить. Ручное переключение двух работающих прокси не считается этой проверкой.
- [x] Exact-head Mobile iOS CI после исправления VoiceOver `6d6bb4c3` **SUCCESS 3/3** — [run 41416211778](https://github.com/arvectum2/proxy-launcher/actions/runs/41416211778). Release/merge/upload остаются отдельно не разрешёнными.

## 02.11.2026 — iOS 0.2.0: DNS-recovery merge, новый source tree и подписанная IPA

- [x] После успешного CI 3/3 на `6b38f6a3` в ветку 0.2.0 объединено исправление socket/DNS recovery (`31d5cdc5`). Актуальное дерево `mobile/ios`: `ee4d247944aff9d6c97a9ce146f23768c1f1e1ff`. Перепроверены **106/106 Swift Core** и **44/44 Python** PASS. Предыдущие UI-локализационные тесты остаются актуальными для неизменённого интерфейса.
- [x] Новый подписанный архив и App Store export из дерева `ee4d2479`: `ARCHIVE SUCCEEDED`, `EXPORT SUCCEEDED`, две подписи PASS, версия обеих целей **0.2.0 (48)**, все 50 `.lproj`, IPA ZIP PASS. SHA256 **`afa930e1542d1d758f64ea47b1fa66cddc37e42cfe346588b7cd462a2cb409d7`**. Путь и details в [отчёте](APL_IOS_020_FINAL_ACCEPTANCE_2026-11-02.md).
- [ ] GitHub `Mobile iOS personal` run `41413811197` для исходников после merge пока **QUEUED**; старый 3/3 SUCCESS `41412264592` действителен для `6b38f6a3`, не для нового DNS-кода.
- [ ] Физические A→B→A failover / независимый egress / VoiceOver — ждут разрешения на временные изменения iPhone и согласованной пары тестовых прокси. Без merge/publish, Apple metadata и пользовательские настройки не трогать.

## 02.11.2026 — iOS 0.2.0: CI и финальная подписанная IPA — PASS

- [x] Source commit `6b38f6a3` (iOS tree `2a1e4e9c28768a77f9761cad4d69ec42fba9c772`), GitHub `Mobile iOS personal` [run 41412264592](https://github.com/arvectum2/proxy-launcher/actions/runs/41412264592): **3/3 SUCCESS** (Core, Debug с iOS Simulator UI-test target, Release).
- [x] Полнота локализаций 50/50, Swift Core 104/104, Python iOS **44/44**, 5/5 signed Simulator UI, Accessibility Audit 0 ошибок. Сборщик `tun2proxy` исправлен: два патченных pinned Rust slice для iPhone и ARM64 Simulator, локальная компиляция `build-for-testing` PASS.
- [x] Свежая Apple Distribution IPA экспортирована и отдельно проверена: `0.2.0 (48)`, app+PacketTunnel подписи и ZIP PASS, 50 локализаций, SHA256 `a775f666d3e3886a56b7db6d07aa9426ac4fddd617475500b0a7ab190949830b`. [Финальный отчёт](APL_IOS_020_FINAL_ACCEPTANCE_2026-11-02.md).
- [ ] Только физические гейты: основной→резерв→основной на двух согласованных upstream и реальный VoiceOver на iPhone. Без изменения текущих профилей, VPN, карточки Apple и без релиза до отдельного разрешения. **Исторические пометки QUEUED ниже устарели.**

## 02.11.2026 — iOS 0.2.0: финальная исходниковая приёмка и релизный кандидат

- [x] Source version 0.2.0 (48) в PR #296; Swift **104/104**, Python iOS **44/44**, все **50/50** языков и **250/250** файлов корректны, 0 новых English fallback.
- [x] Исправлена компиляция `SmartExclusionsUITests` после добавления `TunnelEngineHandoff` и устаревшее имя экрана в a11y тесте; 4/4 адресных signed Simulator XCUITest PASS (включая 10 языков, XXL немецкий/арабский и Accessibility Audit 0 замечаний). Отдельная `build-for-testing` PASS, новый шаг теперь обязателен в CI.
- [x] Новый Apple Distribution IPA из `6b38f6a3`: обе подписи и версии 0.2.0(48), 50 локализаций, целостность ZIP, SHA-256 PASS. [Отчёт](APL_IOS_020_FINAL_ACCEPTANCE_2026-11-02.md).
- [x] GitHub Mobile iOS personal CI **3/3 SUCCESS** для `6b38f6a3`, [run 41412264592](https://github.com/arvectum2/proxy-launcher/actions/runs/41412264592); оба патченных среза Rust XCFramework воспроизводимы, UI-target CI собирается.
- [ ] Физический двухпрокси failover и независимый egress + реальный VoiceOver на iPhone не выполнены на новом бинарнике: нужны согласованные временные изменения пользовательского устройства и контролируемый тестовый primary/backup. Никаких изменений iPhone/App Store/merge.

## Proxifier / QRVPN — старый короткий бэклог заменён подробными этапами

- [ ] **Системная задача:** оригинальный APL routing engine и будущий APL Gateway после законного black-box исследования Proxifier / QRVPN. Стадии `APL-PROX-001..005` и `APL-QRG-001..006`, platform/legal/security ограничения и DoD — в [актуальной спецификации](APL_IOS_020_GLOBAL_FEATURES_AND_MARKETS_ROADMAP_2026-11-02.md). Для 0.2.0 допустимы исследование/дизайн и ограниченный непубличный PoC; публичный шлюз и полное desktop per-app enforcement отложены. Не копировать закрытый код/действующие ключи upstream.

## 02.11.2026 — iOS 0.2.0: безопасный handoff движка при Auto/failover

- [x] Устранена гонка переключения `tun2proxy`: вместо ожидания 300 мс новое соединение запускается только после подтверждённого освобождения последовательной `engineQueue`. Лимит ожидания 5 секунд; при таймауте VPN останавливается с безопасной причиной `VPN`, а не остаётся в ложном состоянии Connected.
- [x] Проверены отдельные сценарии остановки, зависшего старого движка и позднего ответа: **3/3 Swift PASS**; плюс 1/1 для кода ошибки, весь Swift Core **104/104 PASS**. Пересобран XcodeGen-проект.
- [x] ARM64 iOS Simulator Debug **BUILD SUCCEEDED**, 41/41 Python, XcodeGen+plutil и git diff PASS. [ ] Hosted macOS CI всё ещё в очереди, а аппаратный failover с двумя реальными прокси — отдельный релизный gate; пользовательский VPN не переключали. [Детали](APL_IOS_020_ENGINE_HANDOFF_2026-11-02.md).

## 02.11.2026 — iOS 0.2.0: защита от работы с устаревшей версией

- [x] Подтверждено, что исходная ветка разработки — `feat/ios-020-product-plan-20261101` (Draft PR #296), XcodeGen и Xcode project — **0.2.0 (48)**, установленная на iPhone версия по CoreDevice тоже **0.2.0 (48)**. GitHub `main` исторически ещё содержит 0.1.42 и не является базой для следующих этапов 0.2.
- [x] Ошибочный PR #299 по 0.1.42 закрыт без merge. Жесты клавиатуры и два адаптивных рекламных слота уже реализованы в 0.2; прежние правки повторно не переносим.
- [x] Добавлен `mobile/ios/Config/active-development.json` и read-only preflight в CI, сверяющий `project.yml`, generated Xcode version/build и отсутствие разрешения на Apple upload; отрицательные тесты предотвращают тихий откат к 0.1.42/47.
- [ ] Сохраняем Draft PR #296; актуальный exact-head CI проверяем после preflight-коммитов. Никаких публикаций, merge, изменений карточки Apple или пользовательских прокси.

## 02.11.2026 — Продолжение без релиза: модульная библиотека прокси-профилей

- [x] `ContentView.swift` сокращён ещё с **1122 до 850 строк**. Выделены `ProfilesScreenView`, `ProfileLibraryFiltersView`, `ProfileLibraryRowView` с группами/избранным и `ProfileLibraryBulkActionsView`. Используется исходная `AppViewModel`, все import/edit/backup sheets сохранены.
- [x] Чистая `SharedCore/ProfileLibrarySelectionPolicy` сохраняет поиск по имени/хосту, сортировку «избранное сначала», групповые фильтры, защиту массовых действий **пересечением выбранных и видимых ID**. При смене поиска/фильтра выбор очищается, при удалении/импорте очищаются устаревшие UUID; удаление не выполняется при активном VPN, диагностика ограничена 10 элементами.
- [x] Подписанный Simulator iPhone 13: импорт тестового `.invalid` прокси → поиск → избранное → группа → фильтр → мультивыбор → подтверждённое удаление **1/1 PASS (48,459 с)**. Изолированная read-only локализационная проверка de+ar **1/1 PASS (20,996 с)**, снимки просмотрены. Все **100/100 Swift core**, включая 4 новых policy-теста; **73/73 Python contracts PASS**; навигационный read-only UI-test по 7 экранам **1/1 PASS (23,409 с)**. 50 языков не изменялись, новые English fallback 0.
- [x] Выявлен и исправлен дефект Accessibility XXL на маленьком iPhone SE: три верхние кнопки переводятся в вертикальную полноширинную компоновку, заголовок/выбор и панель массовых действий адаптивны; при обычном шрифте ряд кнопок сохранён.
- [x] **SE3 Accessibility XXL de+ar повторно 1/1 PASS (21,475 с)**: усечение названий устранено, два скриншота просмотрены, состояние симуляторов восстановлено. Финальный CI GitHub отслеживается отдельно для нового PR head.

Без публикации: старую IPA не перезаписывать, текущую заявку Apple/карточку/сведения о рекламе и аналитику не менять; PR остаётся Draft, Watchdog выключен.

## 02.11.2026 — Продолжение разработки без релиза: модульный UI и Accessibility

- [x] `ContentView.swift` сокращён с **1500 до 1122 строк**: выделены `CompactSettingsView`, `ActivityScreenView`, `BrandTheme`, `AppDestination`, `EqualHeightDashboardLayout`, удалены два неиспользуемых стиля. Действия и состояние берутся из исходной модели без дублирования/миграций.
- [x] **Dynamic Type XXL:** настройки «Тема / Язык» перестраиваются в вертикальные пары, тема переключается через меню, действия имеют адаптивную высоту от 44 pt, иконки не налезают на текст. Активность показывает длинный статус VPN отдельно от кнопки обновления. Версия скрыта только в шапке при XXL, остаётся на странице настроек.
- [x] **71/71 Python unittest + 11/11 прямых проверок** + iOS Simulator arm64 BUILD PASS. На iPhone 13 Simulator: немецкий и арабский Accessibility XXL Settings/Activity XCUITest **1/1 PASS (31,054 с)**, normal-size compact Settings/Home **1/1 PASS (10,092 с)**. До/после скриншоты просмотрены; 50 локализаций остались без ресурсных ошибок.
- [x] **Малый iPhone SE 3 / Accessibility XXL** — подписанный UI-тест de+ar Settings/Activity **1/1 PASS (33,723 с)**, шесть снимков, кнопки/переключатель доступны вертикальной прокруткой, возврат состояния симуляторов подтверждён.
- [x] Декомпозиция экрана «Профили» выполнена отдельным этапом 02.11.2026, см. отчёт `docs/APL_IOS_020_PROFILE_LIBRARY_REFACTOR_QA_2026-11-02.md`.
- [ ] Реальная VoiceOver-проверка с включённым экранным диктором на физическом устройстве остаётся отдельной задачей; не смешивать с локализацией, рекламой и ранее завершёнными VPN/backup-тестами.
- [ ] Реальная дополнительная проверка upstream egress/failover/счётчиков только с согласованными рабочими прокси и сохранением исходного VPN-состояния; **не запускать повторный VPN-тест без необходимости**.

Режим: **никаких App Store/TestFlight upload, merge, публикаций, изменений карточки, нового Watchdog или CloudKit entitlements**. Прежняя подписанная IPA после рефакторинга считается предыдущим артефактом, новую собирать только перед будущей санкционированной публикацией.

## 02.11.2026 — Все 50 локализаций iOS 0.2.0 завершены в исходниках

- [x] Заполнены все **50 языков**, пять iOS-таблиц на язык: базовая `Localizable` (155 строк), `ProfileManagement` (101), `ProxyImport` (40), `SmartExclusions` (45), `QuickActions` (3). **50×344 = 17 200** записей, **0** новых English fallback; ранее 48 языков отображали английские дополнительные строки, а 34 языка не имели QuickActions.
- [x] Предметная редактура терминов proxy/primary, опасных предупреждений о VPN-исключениях/подтверждении, удалении, сохранении и восстановлении; 48×11 важных фраз проверены смысловым обратным переводом. Источники машинной черновой редакции обозначены прозрачно, профессиональная сертификация всеми носителями не заявляется.
- [x] **250/250** файлов `.strings` прошли `plutil -lint`, **24/24** профильных теста и **11/11** специализированных л10н-тестов, iOS Simulator BUILD SUCCEEDED с 50 языками, **10** языков × экраны настроек/исключений/импорта проверены подписанным UI-тестом (**PASS 198 секунд**, 30 скриншотов). На снимках исправлено усечение больших заголовков исключений во французском/амхарском: короткое нативное «Исключения», inline-заголовок. Повторный подписанный Simulator UI-test обоих проблемных языков 1/1 PASS, оба скриншота визуально подтверждают исправление.
- [x] Инкрементальная установка подписанной версии 0.2.0 (48) с рабочей РСЯ на физическом iPhone, визуально проверен Home с двумя настоящими объявлениями, хэш всех 3 профилей и 10 ключей настроек **идентичны до/после**. После фикса короткого заголовка финальное повторное обновление на устройстве выполнено; подписанная development-сборка содержит 50 языков, 3/3 профиля сохранены, снимок Home проверен.
- [ ] Отдельная независимая языковая/VoiceOver/Dynamic Type приёмка по мере необходимости, Apple Distribution IPA пересобрать после утверждения. Не публиковать в Apple без решения владельца.

Детальный отчёт и все 50 языков: `docs/APL_IOS_020_50_LANGUAGE_EDITORIAL_QA_2026-11-02.md`.

## 01.11.2026 — Свайп клавиатуры, равные рекламные блоки, SDK-оптимизация

- [x] **Клавиатура:** отдельная кнопка «Готово» для закрытия полностью убрана. Свайп **вверх** по содержимому редактора или скроллинг закрывают обычную, цифровую, защищённую и многострочную клавиатуру. Покрыто: поиск профилей, редактор, импорт, пароли копии, исключения. Системный Home-жест не перехватывается.
- [x] **Равные рекламные слоты:** высота рассчитывается из свободного пространства экрана и одинакова для адаптивного inline и native; для стандартного iPhone 13 Simulator — **236+236 pt**, четыре VPN-состояния без сдвига, Connect/профиль/таббар видимы.
- [x] **Адаптивный SDK:** основной баннер остаётся `.inline(width:maxHeight:)`, без фиксирования габаритов самого рекламного креатива. Кэш native перенесён в долгоживущий контроллер, предзагрузка начинается до `model.prepare`, без скрытых/offscreen «показов». Автообновление sticky выполняет SDK примерно раз в минуту; ручной refresh-таймер не добавлять.
- [x] **Адресные проверки:** XCUITest реального жеста вверх в пяти формах **1/1 PASS**, 13 source unit + 8 Home contracts PASS, 4/4 frame probes PASS, подписанная production-ads development iOS device build PASS.
- [x] **Реальная РСЯ в Simulator:** оба production unit объявления (inline + native) загрузились, оба зарегистрировали `impression` в SDK, креативы видны без перекрытия Connect/профиля. Подписанная development `.app` (0.2.0/48) сохранена на SSD Mac mini для безопасной установки после восстановления CoreDevice. Снимок и путь: `docs/APL_IOS_020_SWIPE_ADS_QA_2026-11-01.md`.
- [ ] **Установка на iPhone:** физический iPhone 13 сейчас сообщает `unavailable` по CoreDevice; повторная in-place установка не выполнена. Повторить при восстановлении связи, не удалять приложение/профили. Предыдущая установленная версия не изменена.
- [ ] Финальная обратная связь владельца по реальным объявлениям и жесту; после утверждения продолжить 48 локализаций.

## 01.11.2026 — Swipe-up клавиатуры и Yandex SDK adaptive ads

- [x] Отдельные кнопки закрытия клавиатуры убраны. Свайп **снизу вверх по содержимому** и штатная прокрутка сворачивают text/secure/numberPad/TextEditor на всех формах, в том числе в поиске. Отдельный подписанный симуляторный XCUITest на 5 полях **1/1 PASS**.
- [x] Верхний inline SDK-баннер и нижний native теперь располагаются в **равновысоких** адаптивных слотах, рассчитанных из ширины/высоты экрана и необходимого места под кнопки. QA iPhone 13: **236/236 pt**, 0 pt зазоров, 4/4 состояния подключения и отсутствие перекрытия таббара; нет hardcoded 320×50.
- [x] Refresh Rate сохранён за SDK: согласно Яндексу iOS adaptive banners обновляются **автоматически примерно раз в 60 с**; дублирующий manual refresh отключён/не добавлялся. Специальные 30 с требуют настройки через менеджера, не произвольного повторения запросов внутри приложения.
- [x] Нативная РСЯ **предзагружается** при создании ContentView, кэшируется сильной ссылкой через `@StateObject` при переходах по вкладкам; основной SwiftUI banner загружается SDK при отображении, без скрытых имитаций показов.
- [ ] Финальная физическая in-place установка/визуальная проверка двух настоящих объявлений и пяти типов свайпов на iPhone 13 (CoreDevice должен снова показать `available`), сверка профилей до/после. Подробности: `docs/APL_IOS_020_SWIPE_ADS_QA_2026-11-01.md`.

## 01.11.2026 — UX-правки по обратной связи: бренд, native, клавиатура

- [x] На Home единая надпись **Arvectum Proxy Launcher** рядом с оригинальным фирменным знаком, одинаковое начертание и выравнивание по левому краю контента; версия видна справа.
- [x] Нативная РСЯ расширена до **205 pt** на обычном iPhone, 150 pt на компактной высоте. Существующая рекламная маркировка и SDK сохранены, главный баннер расположен над native; нижние Connect/профиль/таббар на одной странице без прокрутки.
- [x] Убраны дублирующие иконки стрелки/Stop справа от Connect. При смене VPN статуса ProgressView остаётся рядом с надписью внутри **70 pt** кнопки.
- [x] Единая явная кнопка **«Готово»/свернуть клавиатуру** для всех текстовых форм: редактор прокси и цифровой порт, импорт TextEditor, пароль резервной копии, исключения. У поиска профилей отдельная кнопка при фокусе, group Alert имеет стандартную Отмена/Сохранить. Встроено интерактивное скрытие при скролле (iOS 16+).
- [x] Фокусный XCUITest на подписанном iPhone 13 Simulator: **5 сценариев закрытия клавиатуры, 1/1 PASS (42,889 с)**. Старые целевые контракты Home/UX и новый keyboard/brand test PASS.
- [x] Подписанная development APL **0.2.0 (48) повторно установлена на физический iPhone 13 поверх текущей**. Оба настоящих рекламных блока видны, главный экран визуально проверен, **3/3 сохранённых профиля и исходные 10 ключей App Group не изменились**. В Apple ничего не публиковали.
- [ ] Владелец проверяет клавиатуры и обновлённый Home на iPhone, присылает замечания. Только после утверждения интерфейса — расширение локализаций 0.2.0 на 48 языков.

## 01.11.2026 — UI/UX cross-review iOS 0.2.0 на физическом iPhone

- [x] Первый этап: подписанная версия 0.2.0 (48) установлена **поверх** существующего приложения на физический iPhone 13. Сравнён исходный и обновлённый снимок App Group: все **3/3** сохранённых прокси и их UUID/параметры не изменились. Приложение открылось, главный экран осмотрен.
- [x] Проведён адресный кросс-аудит по Apple HIG, WCAG/Apple Accessibility и 10 эвристикам Nielsen. Подробные находки, мотивировка и границы — `docs/APL_IOS_020_UI_UX_CROSS_REVIEW_2026-11-01.md`.
- [x] Убрана дублирующая карточка текущего прокси из «Профилей», активный профиль помечен на строке; статус VPN показывает стрелку/стоп/спиннер **внутри неизменных 70 pt**. Сокращены второстепенные подписи, расширены маленькие touch targets до **44 pt**. Уточнены backup VoiceOver и пустое состояние списка.
- [x] По реальным скриншотам симулятора дополнительно исправлены перенос «Сохранить» в исключениях, избыточное описание backup (теперь раскрываемое), сырой `IPC failed` в «Активности». Рекламные SDK и порядок блоков на Home оставлены как утвердил владелец.
- [x] **Повторная установка на физический iPhone 13 выполнена**: подписанный 0.2.0 (48) с настоящими RSYA banner + native под хэдером. SDK main banner=impression, native=loaded, secondary=impression. Сохранены **3/3 профиля с теми же UUID/параметрами** и исходный набор ключей App Group. Адресный 7-экранный XCUITest подписанного симулятора **1/1 PASS**.
- [ ] Обратная связь владельца по новой UI-компоновке; **только после одобрения** отдельно выполнять перевод новых строк для 48 языков.

## 01.11.2026 — Аудит UI/UX всех 50 локализаций iOS 0.2.0

- [x] **Все 50 `.lproj` проверены:** полные старые каталоги 155/155, ноль ошибок плейсхолдеров/дубликатов/пустых строк. **50/50 языков реально присутствуют** в собранной iOS Simulator `.app`.
- [x] Новые короткие пункты **«Домой», «Тема», «Язык», «Автоматизация»** теперь получают нативные переводы из существующих каталогов 50 языков, а не английский fallback. Исправлены «Close» резервной копии, название «Домой» в русском онбординге, LTR для `host:port` в RTL-интерфейсах и RU/EN формулировки нескольких ошибок.
- [x] **Геометрический QA 50/50 языков** в iPhone 13 Simulator (debug QA-данные); дополнительно **13** визуальных снимков настроек и **8** снимков Home на подписанной сборке, включая RTL, европейские языки, арабскую, индийскую и восточноазиатские письменности. В проверенной выборке элементы помещаются в экран; 18/18 адресных локализационных контрактов PASS, ARM64 iOS Simulator build PASS.
- [x] **P1: завершить перевод iOS 0.2.0 на остальные 48 языков.** Старые 155 ключей переведены везде, но 95 новых строк 0.2 пока имеют собственный перевод только в RU/EN; на остальных языках безопасно отображаются по-английски. Требуется редакторская локализация и отдельная приёмка терминов по каждому из 48 языков. Отчёт и матрица: `docs/APL_IOS_020_LOCALIZATION_AUDIT_2026-11-01.md`.
- [x] **P1:** расширить `QuickActions.strings` с 16 до 50 языков (34 не имеют отдельной таблицы). **P2:** проверить Dynamic Type/малые iPhone/VoiceOver и грамматические plural forms. Не повторять ради этого уже пройденные VPN и Keychain тесты.
- **Релизная граница:** данная итерация — локализационная; не меняет текущий IPA, PR остаётся Draft, App Store не затрагивался. Подписанный IPA был подготовлен до этих исправлений и при выпуске должен быть пересобран. Решение о сроках остальных 48 переводов — отдельно от аппаратной приёмки текущей версии.

## Backlog — APL-ICLOUD-EXCLUSIONS-001: синхронизация исключений через iCloud

**Статус:** отложено, не входит в iOS 0.2.0 (48); **приоритет:** P2, после релиза. Не включать в текущий scope, не разрабатывать и не добавлять iCloud entitlements до отдельного решения о реализации.

**Цель:** список исключений и подтверждённых связанных доменов пользователя автоматически становится одинаковым на его устройствах Apple, авторизованных в одной учётной записи iCloud (iPhone, iPad, macOS).

**Предлагаемая схема:** приватная база CloudKit / iCloud, локальное хранилище как источник работы VPN офлайн; фоновая синхронизация изменений после восстановления сети и при запуске. В облако передавать **только исключения и необходимые метаданные синхронизации**, не передавать адреса прокси, логины, пароли, Keychain или весь профиль VPN. Синхронизация опциональная, с явным включением и понятным индикатором состояния.

**Требования к реализации / приёмка:**
- Первое включение не стирает существующие локальные исключения; предлагает объединение, без скрытого сброса.
- Добавление, изменение и удаление исключения на одном устройстве отражается на остальных, включая удаления и подтверждённые зависимости; конфликты разрешаются детерминированно с учётом версии/времени и маркеров удаления (tombstones), без возвращения удалённых записей.
- Без сети APL продолжает маршрутизировать по локальному списку; после восстановления связи изменения сходятся на всех устройствах.
- При отсутствии iCloud, выходе из учётной записи или ошибке CloudKit локальные исключения остаются на месте, синхронизация не ломает туннель и сообщает о проблеме без лишнего текста на главном экране.
- Изоляция пользователей: применяется только к приватной базе текущей учётной записи iCloud; никакие исключения не публикуются и не передаются другим пользователям.
- Проверка на двух устройствах Apple: старт с разными списками → объединение → одновременные изменения → удаление → офлайн/онлайн → повторная установка приложения без потери сохранённых правил.

**Граница:** здесь речь об устройствах Apple с CloudKit. Для Windows/Linux/Android перенос через iCloud требует отдельного исследования и решения о межплатформенном механизме; текущая задача не обещает такую поддержку. Исторический запрет облачной синхронизации в scope iOS 0.2.0 сохраняется — этот пункт относится исключительно к будущей версии.

## 01.11.2026 — iPhone Home: фиксированная кнопка и два баннера без зазора

- [x] Переключение VPN больше не добавляет отдельный статус под кнопкой: **«Подключение…» / «Отключение…» отображается внутри самой кнопки фиксированной высоты 70 pt**. Верхний баннер не сдвигается, блок кнопки и профиль не меняют размеры.
- [x] Верхняя реклама примыкает к хэдеру, нативная — непосредственно к первому баннеру: оба объявления находятся в одном `VStack(spacing: 0)`. Гибкий отступ остаётся **только после рекламного блока**, над нижними кнопками. У нативного слота фиксирована высота при загрузке и отсутствии объявления.
- [x] **Аппаратно независимый геометрический QA**: на iPhone 13 Simulator замерены состояния `off`, `connecting`, `connected`, `disconnecting` с debug-only подставными объявлениями и профилем. Во всех четырёх состояниях `primaryAction.y=560`, `height=70`, зазор `header → banner=0`, `banner → native=0`; профиль и таббар доступны без прокрутки. Проверка воспроизводится `scripts/ios_home_layout_geometry_qa.py` по JSON `HomeLayoutProbe`.
- [x] Исправлены две Windows CI проверки, ошибочно читавшие `ApplicationExclusionsView` и `ExclusionsView` из старого монолитного `ContentView.swift`; теперь проверяются реальные файлы после рефакторинга. Существующие интерфейсные тесты обновлены без повторения полной батареи.
- [ ] Проверить финальную сборку на физическом iPhone, когда устройство снова будет доступно через ARC/CoreDevice; текущий статус устройства — unavailable. Не удалять приложение и профили.

## 01.11.2026 — Решение владельца: реклама и сведения App Store окончательно зафиксированы

- **Решено, не пересматривать:** действующую интеграцию РСЯ и AppMetrica, а также существующие ответы и сведения в App Store Connect сохранять **без изменений**. Apple ранее приняла выпуск с этим подходом. Не вводить новые блокирующие проверки, не предлагать изменение карточки, не возвращаться к этому обсуждению и не включать его в релизные отчёты без **новой прямой команды владельца**.
- **Текущий релиз 0.2.0:** сосредоточиться на работоспособности VPN, резервном копировании, интерфейсе, релизной сборке, тестах и публикации после согласования. Предыдущие исторические пункты о необходимости повторных проверок в этой области считаются закрытыми и неактуальными для данного релиза.

## 01.11.2026 — Рефакторинг iOS 0.2.0 и подписанный релизный архив

- [x] Монолитный iOS ContentView (2258 строк) разделён на экран/компоненты `ContentView`, `ProfileEditorView`, `ExclusionsView`, `ApplicationExclusionsView`, `JournalView`, `ExclusionWebScanner`. Проект XcodeGen обновлён, ARM64 iOS Simulator Build прошёл. Тесты с привязкой к старым именам файлов изменены точечно, 8/8 PASS.
- [x] Исправлены физические XCTest-селекторы после отказа от ненужного статуса «Отключено»: теперь сравниваются реальные кнопки Подключиться/Отключить, без повторной активации VPN. Сохранены прежние QA-таймауты.
- [x] `ProfileStore.save/delete` больше не могут затереть существующую нечитаемую базу `profiles.v1` при новом сохранении: явная ошибка до работы с Keychain. Целевой source-инвариант PASS.
- [x] Тест реальной семантики тумблера возврата к основному профилю на `.stayOnCurrent` и `.returnToPrimary` — **Swift Core 1/1 PASS**.
- [x] **Подписан и пересобран после UI-исправлений Release archive iOS 0.2.0 (48)**; новый IPA для App Store экспортирован локально **без загрузки в Apple**. Подписи Apple Distribution обеих целей, App Group/Keychain/NetworkExtension, ZIP целостность — PASS; актуальные местоположение и SHA-256 в `docs/APL_IOS_020_RELEASE_READINESS_2026-11-01.md`.
- [x] Системный цикл `.aplbackup` проверен **до конца** на подписанном iPhone 13 Simulator: экспорт в «Файлы», `Save`, повторный выбор `.aplbackup`, ввод пароля, расшифровка, корректная дедупликация (0 новых профилей). Один адресный `EncryptedFilesRoundtripUITests` **1/1 PASS, 32,459 с**. Исправлена неправильная тестовая координата кнопки Save iOS 27; XCTest остаётся строго opt-in (`APL_RUN_EXPLICIT_FILES_QA`), пользовательский iPhone и реальные Keychain-данные не затронуты.
- [ ] Физические egress IP (два провайдера) и failover основной↔резерв не проверены заново: iPhone в CoreDevice сейчас `unavailable`, прежняя автоматизация требовала разрешения непосредственно на телефоне. Исторический физический HTTPS smoke остаётся PASS.
- [x] Текущий exact-head PR #296 CI на коммите `4e34eaf7` — **21/21 PASS**. [ ] Остаётся повторное чтение CI после последней QA-правки, решение о выпуске и TestFlight/App Review после приёмки. Watchdog выключен, main и текущая карточка Apple не менялись.

## 01.11.2026 — Переосмысление UI + два рекламных формата (физический iPhone)

- [x] Главная: при отключении кнопка VPN **контурная**, со стандартным фоном; при подключении — яркая. Лишний статус «Отключено» убран (во время переходов отображается «Подключение…» / «Отключение…»). Основная кнопка остаётся над профилем и нижним таббаром.
- [x] Второй рекламный слот между крупным баннером и VPN. **Приоритет — нативная реклама РСЯ `R-M-20288304-2`**, SDK `NativeAdLoader` + `NativeAdView` с зарегистрированными обязательными креативными элементами, маркировкой «Реклама», переходом и `NativeAdDelegate` для impressions. При недоступности — резервный компактный баннер с прежним ID `R-M-20288304-1`; он не скрывает кнопку подключения. На очень маленьких экранах второй слот отключён для сохранения экрана без скролла.
- [x] На реальном iPhone получены **два `impression`**: большой inline-баннер и **нативный**. Попытка сначала не прошла `NativeAd.bind`: SDK потребовал asset `domain`, добавлены домен и остальные asset outlets; после исправления нативная реклама успешно отобразилась. Оба реальных объявления на одном экране, пользовательские прокси не изменены.
- [x] Профили: порт отображается как **техническая строка без группировки тысяч** (`8000`, а не `8 000`); источник и сохранение профилей не менялись.
- [x] Настройки iPhone: убраны дублирующие заголовки и подсказки, тема и язык оформлены в компактные строки, язык — справа через Picker/Menu, действия первого запуска/исключений/VPN-команд/автоматизации сохранены. Блок Auto переименован в **«Основной прокси»** с выбором сервера и тумблером **«Возвращаться к основному»**; пояснение отключённого состояния — меньше переключений, оставаться на рабочем резервном. Для обычных iPhone обзор настроек подгоняется в один экран; для iOS 15/малых экранов и крупных шрифтов — ScrollView fallback без потери функций.
- [x] Раздел автоматизации приложений: убраны длинные повторяющиеся шаги, сохранены два реальных триггера Shortcuts, переключение режима и ссылка на системное приложение. Без ложных обещаний создавать системные автоматизации автоматически.
- [x] Проверка компоновки настроек: **один новый адресный XCUITest на выделенном iPhone 13 Simulator — PASS (12,6 с)**, автоматическая проверка доступности меню языка и тумблера, скриншот подтверждает, что всё помещается в один экран (без прокрутки). Для теста используется только debug-флаг `-aplHomeProfileQA`, не затрагиваются реальные профили и Keychain.
- [ ] На физическом iPhone тест XCUITest запросил системный код-пароль на включение UI Automation: ввод не выполнялся, тест остановлен; физическая проверка финального экрана настроек остаётся опциональным UX-гейтом, **сама нативная реклама уже проверена на устройстве**. Аппаратное приложение и данные не удалялись. CI exact-head после публикации ветки ещё требуется. TestFlight/App Store не менялись.

## 01.11.2026 — Вторая эргономическая итерация Home: крупная реклама и нижние кнопки

- [x] На iPhone увеличен рекламный формат: вместо компактного `.sticky()` используется поддерживаемый Yandex SDK `.inline(width:maxHeight:)` с адаптивной верхней границей **120 / 160 / 220 pt** для маленьких / компактных / обычных экранов. Не масштабируем картинку рекламодателя искусственно; рекламный блок задаёт высоту средствами SDK.
- [x] Главный экран теперь **хэдер → увеличенная РСЯ → свободное пространство → кнопка VPN со статусом → кнопка выбранного профиля → нативный нижний tab bar**. Spacer перемещён **перед** управлением, поэтому кнопки визуально закреплены ближе к нижней навигации, без скролла и перекрытий.
- [x] Самая левая вкладка обозначена **«Домой»** с `house.fill`; остальные пункты сохранены, новая дублирующая кнопка не добавлялась. Для macOS Catalyst прежнее название «Главная» сохранено.
- [x] Собран и установлен **dev-signed iOS 0.2.0 (48)** поверх текущей без удаления на физический iPhone 13. На реальном снимке видны увеличенная креативная реклама, нижние кнопки и «Домой»; ad SDK сообщил `impression`. **Три исходных профиля остались без изменений**, предшествующие ключи настроек сохранены. Целевые Python-контракты и сборка пройдены; не выполняли повторно полный набор VPN/Swift-тестов.

## 01.11.2026 — Home iOS: новый порядок элементов (аппаратная приёмка)

- По явному требованию владельца на **главной вкладке iPhone** порядок стал: **хэдер → реальный баннер РСЯ → «Подключиться» / «Отключить» → кнопка выбора текущего профиля → системное нижнее tab-меню**. У баннера больше нет постоянного положения под вкладками; он в Home, непосредственно под шапкой и не перекрывает кнопки. Порядок отличается от Catalyst (на macOS прежняя двухколоночная компоновка сохранена).
- Хэдер сохраняет брендовый знак/wordmark, подпись `Proxy Launcher` выровнена оптически (`offset y+2`) и имеет жирность `bold`, визуально согласованную с Arvectum.
- Вместо двух крупных карточек Home теперь одна крупная кнопка подключения, небольшая отдельная строка статуса и одна кнопка выбора текущего прокси без повторных «Прокси / Сменить». Навигация остаётся закреплённой внизу. Никаких новых виджетов подключения и дополнительных рекламных действий.
- Реальная dev-подписанная сборка 0.2.0 (48) с производственной РСЯ проверена на физическом iPhone: порядок и реклама видны, UI помещается без скролла, кнопки не перекрыты. Локальные тесты проверяют структуру и единственный экземпляр `SettingsBannerView`. Выпуск TestFlight/App Store не выполнялся.

## 01.11.2026 — iPhone QA: реклама и компактный интерфейс 0.2.0 (48)

- **Факт, не предположение:** на физическом iPhone 13 была установлена **0.1.42 (47)**; на снятом экране рекламный баннер отсутствовал. Исходный обработчик `.onAdFailure` навсегда убирал рекламный компонент из UI на весь запуск. В версии 0.2 инициализация Yandex Mobile Ads выполняется до баннера, первая неудача приводит максимум к одному повтору после 45 секунд, есть локальная диагностика без вывода технических кодов на главный экран. Ширина баннера увеличена до контейнера без боковых отступов.
- **Проверено на железе:** тестовая, подписанная Apple Development сборка **0.2.0 (48)** установлена поверх прежней **без удаления данных**. Сохранён локальный базовый снимок app/group preferences в закрытом каталоге Mac mini. После обновления **3/3 профиля и UUID идентичны**, сохранены прежние ключи настроек. На экране появился **реальный производственный баннер РСЯ** (не demo), status SDK `impression` подтверждён чтением локального события приложения. Основная кнопка VPN доступна, баннер её не перекрывает. **В App Store Connect изменений нет**.
- **UI без лишнего текста:** Home содержит статус, крупное «Подключиться», активный прокси и «Сменить», без вспомогательных абзацев или повторной навигации. В «Профилях» действия «Добавить», «Импорт», «Копия» расположены одной строкой, многовыборные действия убраны в меню, сложный Auto/приоритет доступен в настройках. Обновлён текст информации внутри приложения, чтобы не обещать отсутствие рекламы при наличии SDK; **публичную карточку Apple и настройки передачи данных не меняли**.
- **Аппаратный VPN smoke выполнен:** на iPhone 13 пройден один ограниченный тест `PhysicalVPNControlledUITests.testTemporaryTunnelConnectAndRealHTTPS` (19,36 с): открытие вкладки «Профили» и кратких кнопок, включение VPN через существующий профиль, реальный HTTP 200 от `https://example.com/`, отключение и возвращение статуса OFF. **Он не проверяет смену внешнего IP и не доказывает поведение всех профилей**. Исходно тест преградил системный диалог iOS «Низкий заряд (10%)», исправлено только его закрытие в тесте, без изменения приложения. Результат повторного адресного теста 1/1 PASS. После него возвращена физическая dev-сборка 0.2 с **производственной РСЯ**, и подтверждены 3/3 исходных профиля и SDK ad `impression`.
- **Открытые гейты:** реальный Files backup round-trip без раскрытия пользовательских секретов, комплексный failover и egress IP с двух независимых источников, TestFlight/App Review. Сведения App Store оставляем без изменений по решению владельца. GitHub PR #296 остаётся Draft; App Store Connect не менялся.

## 01.11.2026 — APL iOS 0.2: крупный релиз после 0.1.41

**Решение владельца:** заметно расширить продукт в 0.2, сохранив рекламу РСЯ и **главную кнопку подключения внутри приложения** как основной пользовательский сценарий. Не добавлять новые виджеты/Control Center one-tap connect: они сокращают открытия приложения и потенциальные рекламные показы. Существующие Shortcuts не ломать, но не выводить на первый план. Не требовать просмотра рекламы ради подключения. [Спецификация](APL_IOS_020_RELEASE_SCOPE_2026-11-01.md). **0.2 ещё не опубликована.**

- **P0 Импорт:** [x] `ip:порт:логин:пароль`, TXT/CSV/XML, URL/QR, предпросмотр и дубликаты (PR #295, main); [x] при массовом импорте запускается только одна ограниченная проверка после сохранения партии, без до 200 отдельных задач сканирования; [ ] регрессия на iPhone с обновлением 0.1.41 → 0.2.
- **P0 Организация профилей:** [x] поиск, избранное, собственные группы, фильтр, мультивыбор/массовое удаление с подтверждением и управлением ошибками Keychain в отдельной ветке; [x] хранение метаданных отдельно от прежних профилей, модульные тесты; [ ] физическая проверка сохранности Keychain и сценариев массового удаления.
- **P0 Скорость и трафик:** [x] уже существуют `scanProfiles`/`ProxyProbe`; [x] добавлены максимум 3 автоматических проверки / пакет до 10 ручных, cooldown 180/10 сек., отображение задержки, защита от параллельного сканирования, тесты политики; [x] ручная проверка только выбранных 1–10 профилей, без продвижения курсора массового сканирования; [ ] физически проверить трафик на тарифном прокси.
- **P0 Автовыбор и восстановление:** [x] `FailoverPolicy` (cooldown, порог, подавление недоступных серверов, возврат к приоритетному); [x] резервные серверы ранжируются по локальным замерам задержки до 10 минут, без изменения выбора приоритетного/последнего успешного; [ ] аппаратные тесты отказа/восстановления и давления соединений.
- **P0 UX/реклама:** [x] Home, onboarding, темы/языки, нижний баннер уже есть; [ ] улучшения интерфейса/локализаций, реальная проверка рекламы на iPhone, доступность и диагностика ошибок.
- **P1 · Зашифрованная резервная копия:** [x] в ветке 0.2.0 реализованы создание и восстановление `.aplbackup` (AES-256-GCM + PBKDF2-HMAC-SHA256, 210 000 итераций, случайная соль), включены пароли Keychain, избранное и группы; резервная копия не создаёт открытый JSON с учётными данными; восстановление не перезаписывает существующие профили, проверяет лимиты до записи и сохраняет текущий режим VPN/Auto. [x] новая криптография и план миграции покрыты отдельными Swift-тестами; [ ] системный `fileExporter`/`fileImporter` и UX на физическом iPhone, реальная проверка round-trip.
- **P1 · Остальное:** Smart Exclusions на iOS — аппаратная проверка маршрутов, IP/DNS-диагностика — только после проверки ограничений платформы. Никаких виджетов для подключения.
- **Не включать:** новый виджет подключения, VLESS+REALITY, маркетплейс прокси, облачную синхронизацию.
- **Source RC 0.2.0 (48) — верификация без iPhone, 01.11:** **83/83 Swift Core**, **53/53 iOS Python-контрактов**, **один подписанный симуляторный UI smoke PASS** (импорт тестового прокси с паролем, поиск, избранное, массовое удаление с корректным Keychain), ARM64 **Release iOS Simulator BUILD SUCCEEDED**, ARM64 **Release iphoneos BUILD SUCCEEDED без подписи**. Проверены `CFBundleShortVersionString=0.2.0`, `CFBundleVersion=48` и встраивание Yandex Mobile Ads в симуляторную Release-сборку. Физические VPN/реклама/миграция с 0.1.41 остаются обязательными gates. В Apple сборка не загружалась; PR #296 остаётся Draft.
- **Продолжение без физического iPhone (01.11):** версия-кандидат `0.2.0 (48)` зафиксирована в Xcode и `project.yml`, примечания к релизу RU/EN подготовлены; **в Apple ничего не загружено**. Для Auto установлен предел 6 подключаемых кандидатов за одну попытку (при большом списке) и 30-секундный минимум между проверками основного прокси; мониторинг 10 секунд, переключение после двух подряд ошибок, с cooldown. Запуск туннеля отменяется при остановке VPN. Сохранение пароля использует `SecItemUpdate` до фиксации профиля, без delete-then-add. UI-тест импорта, Keychain, избранного и удаления на подписанном симуляторе PASS (42.125 с), без реального прокси. Аппаратная проверка обязательна перед релизом.
- **Доработка 01.11 без повторения полного тестового набора:** после 16/16 успешных CI на исходном релизном кандидате устранены три риска: выбор Auto фиксируется как успешный только после запуска туннеля (при неудачном переключении VPN завершает работу с ошибкой), массовый импорт не сбрасывает выбранный профиль/Auto и сообщает о неполном откате, массовое удаление и назначение групп ограничены видимыми профилями (добавлены «Выбрать все видимые» и массовое избранное). **Проверены только новые изменения:** один целевой Swift unit, пять source-контрактов, iOS Simulator Debug build — PASS. Аппаратная приёмка остаётся открытой.
- **Защита диагностики и оптимизация повторных подключений (01.11):** устранены произвольные `localizedDescription` в событиях Packet Tunnel и списках ошибок Auto: сохраняются только диагностические коды, транспорт и задержка, без адреса upstream и учётных данных. Недавно отказавший прокси исключён из списка кандидатов Auto до завершения suppression, включая короткие списки из 1–6 серверов; ручной выбор остаётся доступным. В релизном кандидате 0.2.0 это защищает историю ошибок от попадания URL с паролем и уменьшает повторные подключения к проблемному тарифному серверу. Целевые проверки новой логики и сборка симулятора — отдельный gate, ранее выполненные наборы не запускать повторно.
- **Приёмка:** целевые unit/UI тесты и сборка, отсутствие потери профилей/секретов/исключений при обновлении, физический iPhone, рекламный smoke, TestFlight, затем отдельное решение об App Review. Приватность в карточке Apple не менять без отдельного анализа.

## 01.11.2026 — iOS 0.1.42: универсальный импорт файлов поставщиков

- [x] Добавлен приём `IP:порт:логин:пароль` прямо из текста и массового TXT, CSV (с заголовками или без, запятая/точка с запятой/табуляция), а также структурированного XML; прежние HTTP/HTTPS/SOCKS5 URL/QR сохранены.
- [x] Выбор HTTP/HTTPS/SOCKS5 по умолчанию для строк без протокола, предпросмотр и фильтр дубликатов без отображения паролей; отклонение некорректной партии целиком, лимиты 200 записей / 256 KB, локальный XML без DTD/сущностей.
- [ ] После зелёного CI и проверки App Review 0.1.41 подготовить отдельный релиз 0.1.42. Поддержка остальных приложений APL и нестандартных XML-схем поставщиков — отдельный объём. [Подробности](APL_IOS_042_BULK_PROXY_IMPORT_2026-11-01.md).

## 31.10.2026 — iOS 0.1.42: пользовательские сценарии и релизная готовность

- [x] По авторизованному Apple API версия 0.1.41 (46) и отправленная заявка — **WAITING_FOR_REVIEW**; Apple Connect не изменяли.
- [x] Прямой импорт ссылки/QR в onboarding; локализованный импорт (6 приоритетных языков и English fallback), объяснение дубликатов, защита от пустого буфера, безопасное закрытие камеры.
- [x] Кнопки профилей адаптированы под длинные подписи; локальные тесты интерфейса RU/EN и перехода из инструкции проходят, simulator build PASS.
- [x] **Реальное оптическое QR-сканирование PASS:** пользователь навёл iPhone на QR с другого дисплея, ассистент независимо подтвердил по снимку `APL QR check`, HTTP, `qr-check.invalid:8080`, предпросмотр (1); фиктивный профиль не сохранён. Исправлена косметическая группировка цифр порта в SwiftUI. [Отчёт](APL_IOS_042_PRODUCT_READINESS_2026-10-31.md).
- [ ] После исхода Apple Review 0.1.41 подготовить отдельный Release IPA 0.1.42 (47) и отправить только после отдельного релизного решения.

## 31.10.2026 — iOS: аппаратная аттестация внешнего IP (0.1.42)

- [x] Два независимых HTTPS-источника подтверждают **смену публичного IP 2/2** при подключённом APL VPN и восстановление **2/2** после отключения (второй read-only замер после короткого периода перестроения маршрутов). Строгий физический XCUITest PASS; отдельный postflight подтверждает OFF, профили сохранены, телефон доступен.
- [x] Проверка устойчивости baseline перед VPN, а также отсутствие публичных IP и паролей в логах; тест изолирован от обычного CI флагом `APL_RUN_EXPLICIT_VPN_QA`.
- [ ] Агрегированные счётчики трафика внутри `PacketTunnel` и точное подтверждение выбранного upstream-прокси; восстановление сторонних VPN; оптический QR выполнен отдельно 31.10.2026. [Аппаратный отчёт](APL_IOS_042_PUBLIC_EGRESS_ACCEPTANCE_2026-10-31.md).

## 31.10.2026 — iOS 0.1.42: разрешённый живой VPN smoke на iPhone

- [x] Подписанная DEBUG-сборка и три аппаратных XCUITest: APL VPN до теста **OFF**, кратковременное соединение реально достигло **ON**, внешний HTTPS через отдельный test runner — **HTTP 200**, штатное отключение и повторная независимая проверка **OFF**. Все 3 теста PASS, телефон доступен, профили сохранены.
- [x] Предусмотрены независимые DEBUG-only автоматические отключения через 20/25 секунд, но в успешном тесте они не понадобились.
- [ ] Расширенная проверка: внешний IP/счётчики фактически проксированных байтов (нельзя делать вывод о конкретном proxy egress только по HTTPS 200); состояние другого VPN после временного переключения; оптический QR подтверждён отдельно 31.10.2026. [Отчёт](APL_IOS_042_LIVE_VPN_SMOKE_2026-10-31.md).

## 31.10.2026 — iOS 0.1.42: продолжение аппаратной приёмки

- [x] Smart Exclusions: **8 → 0 замечаний** штатного физического accessibility-аудита; поддержка Dynamic Type и контраст исправлены без удаления основных предупреждений.
- [x] Два аппаратных теста распознавания QR через Core Image + Vision и передачу результата в production `ProxyImport` (валидный SOCKS5/некорректный VLESS); AVFoundation камера отдельно уже проверена.
- [x] Защищённый DEBUG-only opt-in сценарий реального VPN со страховочными отключениями через 20/25 секунд, но **сам туннель не включался** из-за возможного конфликта с другими VPN на iPhone.
- [ ] Оптический QR и краткий live VPN smoke выполнены 31.10.2026; остаётся ручной VoiceOver остальных экранов. [Подробности](APL_IOS_042_A11Y_QR_VPN_FOLLOWUP_20261031.md).

## 31.10.2026 — iOS next candidate 0.1.42 (47): correct debug/build identity

- [x] Проверено, что `0.1.41 (46)` — отдельный подписанный архив, уже отправленный в Apple App Review 30.10.2026; его файл и анкеты App Store Connect не менялись. Исходный `main` после PR #286 содержит больше новых функций, но ошибочно оставлял `0.1.40 (45)` в Xcode-проекте.
- [x] Следующая **тестовая** сборка на базе актуального `main` помечена `0.1.42 (47)`; в `project.yml` и сгенерированном проекте Xcode версия согласована; подписанная Debug-сборка установлена и запущена на iPhone 13 без удаления пользовательских данных, номер `0.1.42` виден в интерфейсе.
- [x] Повторный запрос iOS XCTest автоматизации сработал: на **0.1.42 (47)** полный физический прогон **23/23 PASS**, включая реальную камеру QR (без оптического распознавания), WebKit, EN/HE, Smart Exclusions, Network.framework и accessibility (8 оставшихся замечаний).
- [ ] `0.1.42 (47)` **НЕ** загружена в Apple и не отправлена на проверку. Единая приёмка всех сценариев (рабочий VPN/оптический QR/VoiceOver) и решение о релизе — отдельный этап после подтверждения состояния `0.1.41` в Apple.

## 31.10.2026 — iOS: приёмка на физическом iPhone 13

- [x] Спаренный по Wi‑Fi iPhone 13/iOS 27.2: подписанная тестовая сборка, 6 UI-тестов импорта/QR-камеры/EN+HE/Shortcuts, 9 реальных тестов Network.framework, 5 Smart Exclusions и 1 read-only VPN status — **21/21 успешная проверка** после исправления диагностики DNS/TLS и устранения нестабильного ожидания WebKit.
- [x] Отдельный Xcode accessibility-аудит: выявлено 15 проблем, часть UX/контраста/крупного текста исправлена; на симуляторе после правок — 7 оставшихся замечаний (по состоянию 31.10.2026). Полный VoiceOver-приёмочный gate не закрыт.
- [ ] После последних UX-изменений повторить XCUITest на iPhone, когда сервис iOS снова позволит `enable automation mode` (сейчас Xcode timeout). Проверить живой VPN через разрешённый прокси и оптическое QR-считывание с другого экрана, сохранив состояние устройства.
- [ ] Реальный per-domain bypass, коммерческое получение подписок/оплата и полная WCAG/VoiceOver приёмка не включены в этот источник изменений. [Аппаратный отчёт](APL_IOS_PHYSICAL_ACCEPTANCE_2026-10-31.md).

## 31.10.2026 — iOS Marketplace: технический контракт без продаж

- [x] Подписанная Ed25519 модель управляемого манифеста: HTTPS-источник, issuer/ключ, 32 профиля, TTL, revision, строгие поля и запрет тихой смены сервера/транспорта.
- [x] Подготовлены API-контуры будущего backend, Keychain и политика отката на последнюю действительную подписку. Проверка модели без сетевого обращения и денег.
- [ ] Реальный HTTP client, подписанные доверенные ключи, StoreKit/рублёвая оплата, серверы, право на услугу и обработка ПД — после конкретного решения владельца и проверки Apple 3.1/5.4 и применимого права РФ. [Проект](APL_IOS_MANAGED_MARKETPLACE_ARCH_2026-10-31.md).
- [ ] Общая аппаратная приёмка обновлённой iOS версии, включая managed profile, только после подключения реально разрешённого сервиса.

## 31.10.2026 — iOS Shortcuts: ручные быстрые действия VPN

- [x] Три новые App Intents: «Подключить APL», «Отключить APL», «Переключить APL» (iOS 16+), защищённые от двойных вызовов/состояния disconnecting; прежняя автоматизация по приложениям сохранена.
- [x] Отдельные переводы названий команд на 16 языков, раздел справки в настройках, переход в «Команды», 50×155 старых переводов сохранены.
- [x] Swift unit, Python source contracts, сборка симулятора и экран помощи проверены; [документ](APL_IOS_QUICK_ACTIONS_2026-10-31.md).
- [ ] Реальное исполнение App Intents/Shortcuts и VoiceOver на обновлённой версии iPhone. Control Center/WidgetKit — отдельный этап, не считать выполненным.

## 03.11.2026 — iOS 0.2.0: автоматическое расширение и группировка исключений

- [x] Решение владельца: автоматическое расширение связанных исключений по умолчанию; тумблер ручного режима в настройках, значение сохраняется. Для автоматического одобрения пока подходят только проверенные первичные домены с двумя независимыми видами наблюдений.
- [x] Группы `сайт A → связанные A1/A2` в основном списке; отдельные добавления сторонних доменов пользователем, запрет/отзыв/удаление и сохранение запретов при повторном анализе. Ошибка предварительного сканирования не блокирует сохранение базового сайта.
- [x] Изменения изолированы в Draft PR #302 (целевая ветка iOS 0.2.0 PR #296); см. [контракт](APL_IOS_020_AUTO_EXPANSION_GROUPS_2026-11-03.md).
- [x] QA: Swift Core 131/131, пять целевых сценариев iPhone Simulator, 36 Python-контрактов (+3 subtests), unsigned Release iOS 0.2.0(48) BUILD SUCCEEDED (Mac mini, 03.11). Apex/www-пара объединена в одну группу и сохраняет связи при удалении одного адреса.
- [x] Smart Exclusions: шесть новых строк локализованы во всех 64 языковых каталогах (384 значения); исправлены 24 неверных перевода «Сохранение…», добавлены проверки формата и полноты (03.11.2026).
- [x] Повторная QA локализаций (03.11): 131/131 Swift Core, 66/66 Python + 73 подтеста, 64/64 Apple plutil, 2/2 iPhone 17 Pro iOS27 Simulator EN/HE-RTL UI, iOS 0.2.0(48) unsigned Release BUILD SUCCEEDED.
- [x] Проверены публичные API Apple, включая URL Filter (не маршрутизирует), excludedDomains (MDM per-app), IP-only excludedRoutes и TN3120. [Ограничение iOS](APL_IOS_020_EXACT_HOST_DIRECT_PLATFORM_GATE_2026-11-03.md).
- [ ] Блокер релиза 0.2.0: полностью автоматическая схема `ошибка Safari → доказанный независимый DIRECT → запоминание маршрута только нужного hostname` не доказана на потребительском iOS PacketTunnel; нельзя автоматически расширять сторонние CDN/IP без обхода shared-IP риска.

## 03.11.2026 — Smart3: настоящий exact-host TCP DIRECT, без промежуточной публикации

- [x] Физический iPhone 13: после двух тайм-аутов upstream CONNECT независимые physical TLS-пробы прошли, точный VirtualDNS hostname динамически одобрен; новый TCP через IP_BOUND_IF открыл TLS и реально получил данные. Mock proxy увидел только первые два CONNECT нужного host, не третий. [Подробный протокол](APL_IOS_020_SMART3_EXACT_FLOW_DIRECT_LAB_2026-11-03.md).
- [x] В экспериментальном, выключенном в Release Rust движке реализована попытка восстановления **исходного захваченного TCP** после провала proxy handshake (максимум 5 секунд на проверенное разрешение exact-host), отдельное событие same-flow recovery и строгие аппаратные проверки оригинального TLS payload. Cargo 12/12, Swift Core 131/131, Python iOS 151/151 (+73 subtests), подписанный Debug device и unsigned Release — PASS.
- [x] **Физический iPhone13, iOS27.2 — same-flow TLS PASS (03.11, 16:34 МСК)**: после двух proxy-ошибок, двух независимых DIRECT TLS-проб первоначальные **два TCP/TLS-потока восстановились без нового соединения**: события original TCP + клиентские/серверные байты, TLS ready и HTTP-данные; отдельный новый поток получил TLS-данные. Строгий XCUITest PASS. Это ещё **не реальная навигация Safari**. Исходники/логи: [протокол](APL_IOS_020_SMART3_EXACT_FLOW_DIRECT_LAB_2026-11-03.md).
- [x] **Реальный Safari A→B, iPhone13**: HTTP-редирект с синтетической страницы на HTTPS www.apple.com, две ошибки CONNECT, две TLS-пробы DIRECT, изначальный TCP-поток восстановился без ручного обновления; Safari отобразил страницу. XCTest PASS 37с (03.11 16:54 МСК).
- [ ] Два домена на общем физическом CDN IPv4/IPv6, QUIC/DoH/ECH/raw-IP fail-closed, смена Wi-Fi/LTE, TTL/rollback и Apple App Review решает допустимость; DTS не обязательное предварительное условие. iOS 0.2.0 не публиковать.  Версию 0.2.0 НЕ публиковать/НЕ загружать без этой ключевой функции.

## 04.11.2026 — Smart3: исправлен IPv6-only DIRECT, аппаратный Wi-Fi → LTE → Wi-Fi

- [x] iPhone13 iOS27.2: у Wi-Fi IPv6 DIRECT физический TCP CONNECT проходил, но сервер сбрасывал TLS ClientHello; независимые HTTPS по IPv6 и Wi-Fi, и LTE успешны.
- [x] Rust: полный ограниченный ClientHello/первый ServerHello, предпочтительно физический Wi-Fi, затем при ошибке первого TLS-ответа повтор **того же Hello** на bound LTE; иначе отзыв exact-host и fail-closed. Не трогать raw IP, UDP и другие VirtualDNS-host.
- [x] В реальном IPv6-only опыте после исправления два исходных TLS-соединения восстановились с HTTP-ответом, новое третье получило HTTP-ответ; три физических IPv6 DIRECT, отдельный соседний AAAA-host остался upstream proxy CONNECT. USB RVI подтвердил Wi-Fi RST и успешный cellular IPv6.
- [x] При Control Center Wi-Fi disconnect во время активного Smart3 NWPathMonitor отозвал DIRECT (network changed). При этом Wi-Fi модуль не выключается — Apple оставляет его работающим для Continuity.
- [x] Три последовательных реальных HTTPS-маршрута с настоящего iPhone: Wi-Fi → LTE → Wi-Fi, каждый вернул 512 байт, NWConnection bound=1, IPv6=1. USB RVI отдельно подтвердил 48/56/34 исходящих пакета с соответствующих физических адресов и портов.
- [x] Независимая 2-секундная проверка физических en0/pdp_ip* интерфейсов в Packet Tunnel; при изменении — отзыв всех DIRECT, адреса никуда не сохраняются.
- [x] Rust 17/17, Python 176/176 +73 subtests, повторное наложение pinned patch byte-for-byte PASS; iPhone owner prefs восстановлены 11/11 +19/19, на телефоне Release с РСЯ.
- [x] Новый Apple Distribution iOS 0.2.0 (48) архив и IPA, SHA-256 7e716fad3a946fc4c7623acef57fe174939eae9ddf612617358ec5f1f9fe60fe, 9 070 959 байт. ARCHIVE/EXPORT/ZIP/APP+EXTENSION CODESIGN PASS; боевые РСЯ SDK и 228 SKAdNetwork IDs на месте. В экспортированном Packet Tunnel реально есть новый Rust IPv6 TLS fallback. Предыдущие локальные IPA устарели, загрузки в App Store не было.
- [ ] Полное выключение Wi-Fi радио через iOS Настройки при активном туннеле специально не проводили: iPhone Mirroring может отключиться. Трёхступенчатая проверка — реальный выбор физического маршрута для отдельных соединений, не TCP migration. [Аппаратный отчёт](APL_IOS_020_SMART3_DUALSTACK_RADIO_HARDWARE_QA_2026-11-04.md).

## 04.11.2026 — Smart3: аппаратный QUIC/h3 и безопасный raw-IP/DoH endpoint

- [x] Реальный iPhone13: Network.framework QUIC(h3) для ранее одобренного TCP-host дал два engine-side подтверждения Rust UDP/proxy branch; физического DIRECT UDP нет. Полный QUIC handshake намеренно недоступен с no-forwarding mock.
- [x] Raw IP общего CDN и hostname dns.google:443 (DoH endpoint) сохранились через upstream: по одному независимому proxy CONNECT; DoH payload/ECH не декодировались и не считаются подтверждёнными.
- [x] Оба исходных TLS-потока восстановились, дополнительный TLS получил ответ, 3 физических DIRECT IPv4, 0 DIRECT IPv6. Независимая проверка REAL_QUIC_ENGINE_UDP_PROXY_FAILCLOSED_DEVICE_PASS.
- [x] На настоящем iPhone NWPathMonitor наблюдал изменение сети и отозвал правило DIRECT. Контролируемое переключение радиоканала Wi-Fi↔LTE пока НЕ тестировалось.
- [x] Настройки iPhone точно восстановлены (App Group 11/11 + app 19/19), на телефоне Release с настоящей РСЯ. Rust 13/13, Python 173/173+73 PASS.
- [x] Итоговый подписанный локальный IPA iOS 0.2.0 (48) с Rust QUIC fail-closed и включёнными баннерами: ARCHIVE/EXPORT/CODESIGN/ZIP PASS; SHA256 d8f2442c51ebd9e1f960d212d673890135a458f8ff3e2f8e6c686789cdffe4d3, 228 SKAdNetworkItems.
- [ ] Реальный Wi-Fi↔LTE handoff и полноценный IPv6-only DIRECT остаются не закрыты. IPv6-only сейчас корректно остаётся на PROXY. [Протокол](APL_IOS_020_SMART3_OPAQUE_QUIC_HARDWARE_QA_2026-11-04.md).

## 03.11.2026 — РСЯ: устранена причина отсутствия рекламы на iPhone, проверен настоящий Release

- [x] Причина: предыдущие аппаратные Smart3 QA оставляли на iPhone Debug-сборку с намеренно отключённой рекламой. Это не поведение Release.
- [x] После очистки только диагностических маркеров получили реальные impression события SDK: Debug demo — primary, secondary, native; оптимизированный Release с боевыми местами R-M-20288304-1 и R-M-20288304-2 — primary и native.
- [x] На iPhone оставлена Development-signed Release-компиляция 0.2.0(48) с рекламой, все App Group 11/11 + app prefs 20/20 восстановлены точными SHA-256.
- [x] Поправлена изоляция Debug native (официальный demo unit) и ограниченные повторы при no-fill: не чаще 15/30 минут в новой активной сессии. Реальные ID и privacy не изменялись.
- [x] Новый Apple Distribution .xcarchive и локальный IPA: ARCHIVE/EXPORT/CODESIGN/ZIP PASS; SHA256 5ef331c13fcd81995e313e77a97245807edd65ac1ef00e6aee324809f1940ff7; SDK и 228 SKAdNetworkItems в артефакте.
- [x] Добавлен обязательный RSYA source preflight и --ipa gate для подписанного артефакта; без рабочих рекламных интеграций подготовка Release завершается ошибкой. [Протокол](APL_IOS_020_RSYA_DEVICE_AND_RELEASE_QA_2026-11-03.md).
- [ ] Реальная выдача рекламного креатива каждому пользователю зависит от доступности рекламы и сервера РСЯ; App Store upload только после остальных Smart3 gate.

## 03.11.2026 — Smart3: обнаружен и закрыт fail-closed дефект physical IPv6

- [x] iPhone13: IPv6-only прямое TCP-соединение реально устанавливалось, но TLS зависал. Это негативный тест, не успешный DIRECT. Соседний canonical hostname оставался на upstream proxy.
- [x] Исправление в pinned tun2proxy: physical DIRECT допустим только для публичного IPv4, IPv6-only всегда остаётся PROXY / отзывается без утечки. **Физический повторный fail-closed тест PASS** (0 DIRECT IPv6, 0 DIRECT TLS ответов, 1 canonical neighbor proxy CONNECT, 2 rollback), App Group 11/11 и app 20/20 restored.
- [x] После защиты IPv6 настоящий shared-CDN IPv4 iPhone13 regression **PASS**: 2 recovered TLS, 1 fresh TLS, 1 соседний proxy CONNECT, 3 DIRECT IPv4 и 0 DIRECT IPv6; все 31 preference restored.
- [x] Новый подписанный Apple Distribution iOS 0.2.0 (48) .xcarchive и безопасный локально экспортированный IPA: **ARCHIVE / EXPORT / ZIP / CODE SIGN PASS**; SHA256 IPA 13df688a6865520cb1d6c321a56c4f2d94fd687c92005c1e0329e3f137ba0890. Предыдущий IPA до IPv6-фикса не использовать. Python 159/159 +73, Rust 13/13, Swift Core 132/132. [Протокол](APL_IOS_020_SMART3_FINAL_DEVICE_QA_2026-11-03.md).
- [ ] Успешный автоматический DIRECT для IPv6-only сайтов **не реализован** — безопасный PROXY fallback. Настоящий Wi-Fi↔LTE переход и adversarial QUIC/ECH/DoH остаются отдельными gates; App Store допустимость решает Apple Review.

## 03.11.2026 — Smart3: финальные аппаратные rollback/TTL и локальный signed RC

- [x] Настоящий iPhone 13 iOS27.2: две отдельные проверки отката **2/2 PASS** — после имитации смены пути и после сокращённого QA TTL. Для каждого режима: 2 исходных TLS-ответа до отзыва, 1 повторный CONNECT через upstream proxy после, **0 DIRECT TLS-ответов после**. Проверены App Group telemetry и журнал независимого mock proxy.
- [x] Все 11/11 App Group и 20/20 app preferences восстановлены на телефоне после обоих тестов, per-value SHA256 match.
- [x] Rust 13/13 PASS, Swift Core 132/132 PASS, Python iOS 156/156 + 73 subtests PASS; signed Debug iPhone и unsigned Release iPhoneOS BUILD SUCCEEDED.
- [x] Локальный Apple Distribution .xcarchive **ARCHIVE SUCCEEDED**, App Store-format IPA **EXPORT SUCCEEDED**, ZIP и deep codesign PASS, 0.2.0 (48), Packet Tunnel и YandexMobileAds на месте. Никакого upload/merge. [Подробный протокол](APL_IOS_020_SMART3_FINAL_DEVICE_QA_2026-11-03.md).
- [ ] Физический радио Wi-Fi↔LTE, IPv6 shared-CDN two-host и adversarial QUIC/DoH/ECH требуют проверки отдельно от имитации события и модели. Допустимость App Store решает Apple Review при подаче, предварительный DTS не обязателен.

## 03.11.2026 — Smart3: отдельная проверка iOS Simulator

- [x] iPhone 17 Pro Simulator (iOS 27.0): 8/8 целевых UI PASS, EN/HE RTL, автоматические группы apex/www, предупреждения и доступность. После полного сброса Simulator: ещё 1/1 PASS — автоматическое расширение включено по умолчанию. [Протокол](APL_IOS_020_SMART3_SIMULATOR_QA_2026-11-03.md).
- [x] Swift Core 132/132, Rust 12/12, Python iOS 153/153 + 73 подтеста. Модель одинакового CDN IPv4/IPv6: только одобренное hostname DIRECT; сосед, неизвестный хост и raw-IP остаются PROXY.
- [x] ARM64 iOS Simulator Release BUILD SUCCEEDED (Xcode 27.1). Generic x86_64 Simulator не предусмотрен текущим arm64-only Rust XCFramework.
- [x] iPhone13: один CDN IPv4 www.apple.com / www.apple.com.cn, первый DIRECT, соседний PROXY. XCTest PASS 40.645 с, 2/2 TLS same-flow, независимый аудит и 31/31 настроек восстановлены; совпадение адресов подтверждено DNS Mac mini. [Протокол](APL_IOS_020_SMART3_EXACT_FLOW_DIRECT_LAB_2026-11-03.md).
- [ ] Отдельно: физический IPv6, QUIC/DoH/ECH, смена сети, TTL и rollback, включение и QA Release. По решению владельца допуск архитектуры решает непосредственно Apple App Review, предварительное DTS не обязательно. Промежуточную 0.2.0 не публиковать; рекламу и privacy не менять.

## 03.11.2026 — iOS 0.2.0: подписанный RC, iPhone и языковая QA

- [x] Подписанный архив Apple Distribution 0.2.0(48) и App Store IPA экспортированы **локально**, без публикации. Подписи приложения и Packet Tunnel, 64 локализации, YandexMobileAds и ZIP — PASS. [Протокол и SHA-256](APL_IOS_020_SIGNED_PHYSICAL_RELEASE_QA_2026-11-03.md); Draft PR #304 к #303.
- [x] Физический iPhone 13 (iOS 27.2): 6/6 XCTest Smart Exclusions/EN/HE-RTL/автообнаружение/группы/предупреждения/диагностика PASS, **VPN не включали**. После QA восстановлена Development-сборка 0.2.0(48); 11/11 ключей App Group и 20/20 app preferences совпадают с резервной копией.
- [x] Повторный Core 131/131, Python iOS 147/147 + 73 подтеста, GitHub CI PR #303 три relevant runs SUCCESS.
- [x] Новый полный прогон 64/64 языков на iPhone Simulator: 4 вкладки, настройки и селектор языка доступны; 16/16 углублённых проверок новых локалей/RTL/исключений/импорта PASS. Это **не** переписывает историческую 50-языковую матрицу семи состояний рекламного баннера.
- [x] iPhone Simulator, content size accessibility-extra-extra-large: 11/11 языковых сценариев Settings PASS, новый тумблер автоисключений доступен; отдельный автоматический аудит доступности экрана исключений 0 замечаний (03.11). Это не аудит всех экранов приложения.
- [ ] Исходный Smart3 release gate остаётся: потребительский iOS PacketTunnel не даёт подтверждённого физического DIRECT только для hostname без утечки соседей с общего IP. Для выпуска в упрощённом режиме нужно отдельное продуктовое согласование; подписанный IPA не отправлен в Apple.

## 31.10.2026 — iOS UX/локализация Smart Exclusions 2.0

- [x] Исправлено ручное переключение языка для кнопок настроек, добавлена безопасная английская fallback-редакция новых сообщений.
- [x] Основные действия/статусы Smart Exclusions переведены на 14 приоритетных языков, включая `ar`, `fa`, `he`; 50 исходных каталогов по 155 ключей без изменений.
- [x] Увеличены области нажатия и добавлены уникальные accessibility labels для опасных действий; iOS Simulator UI-проверки EN и HE/RTL PASS.
- [ ] Длинные тексты на 36 языках используют EN fallback; полноценная редактура и физический VoiceOver/увеличенный шрифт входят в общую приёмку обновлённой версии. [Детали](APL_IOS_SMART2_UX_LOCALIZATION_2026-10-31.md).

## 31.10.2026 — Smart Exclusions 2.0 (исходники и симулятор; iPhone позже)

- [x] Локальный граф связанных доменов с доказательствами, TTL семь дней и явным согласием, индивидуальным удалением, Undo и совместимой миграцией старых правил.
- [x] Сторонние HTTPS/CDN видимы как подсказки, но не добавляются автоматически. Сохраняется предупреждение об общих IP.
- [x] Тесты Swift/Python и симулятора; ограничения и план динамического per-flow движка в [техническом документе](APL_IOS_SMART_EXCLUSIONS_2_2026-10-31.md).
- [ ] Phase C: pure Swift policy prototype тестируется; настоящий per-domain/per-flow bypass, аппаратные проверки shared IP, IPv6/QUIC и полной загрузки сайтов.
- [ ] Совместная приёмка на следующей новой iOS версии, без изменений текущей заявки Apple.

## 31.10.2026 — iOS P1: типизированная диагностика недоступности профилей (source QA)

- [x] Выведены безопасные, локально отображаемые причины NET/DNS/TCP/TLS/AUTH/HTTP 407/PROXY/TIMEOUT/PROTOCOL/VPN; UI не отображает исходный текст системной ошибки, адрес/логин/пароль профиля в диагностическом коде.
- [x] HTTP CONNECT 407 (включая Digest challenge) больше не принимается за успешный CONNECT; неверные методы SOCKS5 отклоняются.
- [x] Сетевые callback защищены однократным завершением и таймаутом; асинхронный мониторинг профилей — от устаревших результатов.
- [x] 38 Swift core tests, 1086 Python unittest (1 skipped), 3/3 iOS Simulator UI, Debug build — PASS. Техническое описание: [APL_IOS_CONNECTION_DIAGNOSTICS_2026-10-31.md](APL_IOS_CONNECTION_DIAGNOSTICS_2026-10-31.md).
- [ ] Протестировать физические сценарии DNS/TCP/HTTP407 с тестовыми прокси и реальным VPN Packet Tunnel; App Store релиз/отправку не выполнять автоматически.

## 30.10.2026 — iOS 0.1.41 (46): App Review submission

- [x] Apple created 0.1.41, processed signed build 46 to VALID and attached it; contains all 50 UI locales, PacketTunnel and real Yandex mobile banner integration.
- [x] Imported all 47 localized App Store ASO cards and 94 actual iPhone screenshots; every screenshot reached Apple COMPLETE state.
- [x] Preserved original privacy-policy URL exactly in all newly added market locales, without changing existing ru/en-US links or privacy questionnaire.
- [x] Submitted App Store version to Apple's review workflow; submission ID `57577081-0511-42b1-b05c-c01e26c27b9c`.
- [ ] External: await Apple review and publish automatically if accepted; verify App Store Connect READY_FOR_SALE.

## 30.10.2026 — iOS 0.1.41: восстановлен реальный баннер РСЯ, вычитаны 50 языков

- [x] По реальному опубликованному архиву 0.1.40 (45) восстановлены YandexMobileAds 8.6.0, блок R-M-20288304-1, флаг `-ObjC`, 228 официальных SKAdNetwork ID.
- [x] Исправлено соседнее расположение `TabView` и sticky-баннера: реальная демо-реклама с 50-ю переводами подписи отображается на iPhone SE, нижняя навигация не вытесняется. Проверены немецкий и иврит RTL с загруженным SDK-баннером.
- [x] Редакторская проверка 50 iOS-локалей: заменены два неактуальных поясняющих значения в каждой из 50 локализаций; 22 UI-термина исправлены вручную; 50 подписей рекламы локализованы; ключи/плейсхолдеры сохранены.
- [x] Полная техническая проверка всех 50 iOS-каталогов и 47 App Store ASO / 94 скриншотов; подписанный iOS 0.1.41(46) кандидат сохранён на SSD, не загружен в Apple.
- [ ] Релиз 0.1.41: после завершения CI и решения пользователя импортировать ASO, загрузить свежий IPA и отправить на Apple Review. Опубликованную 0.1.40 не менять.

## 30.10.2026 — iOS Home: гарантированно без прокрутки с местом под баннер

- [x] Исправлен `ContentView.swift`: iPhone Home больше не `ScrollView`, адаптивная компактная компоновка с кнопкой 56 pt, корректные переводы заголовков, приоритет управления подключением и видимый таббар.
- [x] Полная UI-матрица **50 языков × 7 сценариев = 350** проверок на SE 3, 13 mini, 17 Pro Max и SE 2 с увеличенным шрифтом, с баннерами 90/100 pt; дополнительно 20 проверок в Accessibility Extra Large. **370/370 pass** (+ 10/10 финальных проверок после увеличения области нажатия до 44 pt).
- [x] Сохранены 370 реальных SwiftUI геометрических измерений, 50 снимков симулятора и матрица в `docs/APL_IOS_HOME_BANNER_QA_MATRIX_2026-10-30.csv` (QA-артефакты на ArvectumSSD).
- [x] Подписан новый локальный iOS 0.1.41 (46) архив с PacketTunnel и 50 языками. Текущую отправленную заявку Apple 0.1.40 не менять.
- [ ] При реальном подключении баннерного компонента проверить фактический размер адаптивного баннера (текущие измерения выполнены с отладочной областью 90/100 pt), не менять текущую заявку Apple.

## 30.10.2026 — Подготовка iOS 0.1.41 (46) с полным ASO без изменения проверки 0.1.40

- [x] Проверены Apple API и действующая проверка: 0.1.40 WAITING_FOR_REVIEW, build 45; 0.1.41 ещё не создана.
- [x] Подписанная локальная 0.1.41 (46) с PacketTunnel и 50 языками, архив+IPA сохранены на ArvectumSSD, SHA256 в `docs/APL_IOS_041_ASO_RELEASE_PREPARATION_2026-10-30.md`.
- [x] Готовы 47 ASO-локализаций и 94 скриншота, сценарии read-only проверки, создания 0.1.41 после публикации 0.1.40, поэтапного импорта ASO и проверки Apple COMPLETE/MD5, доставки IPA и привязки VALID build 46.
- [x] Добавлены unit-тесты безопасности: отказ при 0.1.40 в App Review, защита от дубликатов и подмены версий/сборок, повторная проверка состояний.
- [ ] Внешнее условие: Apple завершит рассмотрение 0.1.40 и версия станет READY_FOR_SALE. Только после этого можно выполнить записывающие Apple API операции по подготовленному runbook.
- [ ] После создания новой версии и проверки импорта отправка 0.1.41 на App Review — отдельный явный этап выпуска; текущая проверка не затронута.

## 30.10.2026 — iOS 50 UI languages: editorial ASO package complete

- [x] GPT multilingual editorial + automated 50×155 iOS UI catalog consistency review; corrected erroneous bypass-exception terminology in 17 languages and disconnect action wording in three, plus literal `host:port` in eight.
- [x] Restored correct visible Arvectum wordmark in three iOS app UI placements; screenshot checked on Simulator.
- [x] Full editable App Store ASO corpus for 47 official Apple locales / 42 relevant iOS source languages: localized name, subtitle, description, keywords, promotional text, update text, and screenshot feature copy. Regional English/French/Spanish variants reviewed independently.
- [x] Real iOS Simulator screenshot pairs per locale: 94 Apple-compliant 1206×2622 opaque JPEG files; no fabricated product states.
- [x] Apple metadata/UTF-8 byte validation, 30 iOS/localization tests, all 50 `.strings` lint, signed full iOS archive and IPA export passed. App Store Connect remains unchanged.
- [ ] Optional external human linguistic certification, wider device/a11y QA and keyword ranking measurement can supplement the completed source package before a new ASO campaign.

## 30.10.2026 · iOS-only release localization: 50 source languages complete

- [x] 50/50 full **iOS** `.lproj` catalogs (155 translated UI strings per language); 10 new: ha, am, sv, da, fi, nb, bg, sr, hr, ca. Android/desktop not changed; cross-platform registry remains 40/50.
- [x] iOS native language picker and system scripts; 21 runtime mappings PASS, 50 plutil PASS; unsigned UI-only iOS Simulator bundle and signed App Store archive with PacketTunnel PASS; local QA IPA exported, **not uploaded**.
- [x] Default-size iOS simulator visual review: English, Amharic, Hausa, Serbian Cyrillic, Finnish and Hebrew RTL; retained source QA evidence in `/tmp`.
- [ ] Release signoff: review user-facing “no advertising/no ad SDK” claim versus advertising configured in published app; independent native language & device accessibility QA; choose new version/build number and submit only after owner's explicit approval.

## 30.10.2026 · Редакторская вычитка ChatGPT / Tier-3 черновики

- [x] В 40 полных локализациях исправлен контекст предупреждения Windows-автозапуска: чужие записи автозапуска, а не «записи других людей» или «сетевые настройки других программ»; сохранено название кнопки журнала.
- [x] Исправлены четыре английские строки узбекского desktop и одна французского Android; тест против длинных английских пропусков по всем 40 языкам.
- [x] Черновой редакторский материал для остающихся 10 языков: 280 переводов терминов (28×10) и 160 ключевых инструкций iOS (16×10) — ChatGPT-авторство, не локальная модель/внешний переводчик.
- [ ] Для статуса 50/50 заполнить весь корпус 155 iOS + 104 Android + 193 desktop на каждый язык, включая ошибки, сетевую диагностику, все сообщения автозапуска, редактуру и тесты.
- [ ] До релиза независимая носительская проверка и QA на устройствах; не менять Apple Connect и выключенный Watchdog.

## 29.10.2026 · APL Core-40: cs, sk, el, he (Tier-2 завершён)

- [x] Добавлены полные исходные каталоги чешского, словацкого, греческого и иврита: по 155 iOS / 104 Android / 193 desktop значения, всего 40/50 языков.
- [x] Для иврита добавлен RTL; 64 ключевые инструкции и 16 предупреждений сети отредактированы. Проверки Python и iOS/Android сборки прошли.
- [x] В таблице `docs/APL_LOCALIZATION_COVERAGE_2026-10-29.md`: Tier-1 — 20/20, Tier-2 — 20/20, Tier-3 — 0/10.
- [ ] Следом Tier-3: `ha`, `am`, `sv`, `da`, `fi`, `nb`, `bg`, `sr`, `hr`, `ca`.
- [ ] До релиза: носительская вычитка, реальное устройство, проверка RTL/доступности и подписанный PacketTunnel archive.

## 29.10.2026 · APL Core-36 — ms, fil, sw, ro, hu

- [x] Пять полных языков второго приоритета: малайский, филиппинский, суахили, румынский, венгерский (155 iOS / 104 Android / 193 desktop на язык). Всего 36/50.
- [x] Редакторские правки 80 ключевых инструкций и 20 предупреждений восстановления сети; 28 терминов × 5. Source parity, Python/iOS/Android тесты и сборки пройдены.
- [x] Таблица 50 языков, готовых и запланированных: `docs/APL_LOCALIZATION_COVERAGE_2026-10-29.md`.
- [ ] Следующие Tier-2: `cs`, `sk`, `el`, `he` (иврит RTL); Tier-3 после этого: `ha`, `am`, `sv`, `da`, `fi`, `nb`, `bg`, `sr`, `hr`, `ca`.
- [ ] Отдельные релизные проверки: независимая редактура носителями, физические устройства, переполнения/доступность, signed PacketTunnel.

## 29.10.2026 · APL Core-31: mr, gu, kn, ml, uz-Latn

- [x] Полные исходные локализации маратхи, гуджарати, каннада, малаялам и узбекского (латиница): по 155 iOS / 104 Android / 193 desktop строки, всего 31 язык.
- [x] Вычитаны 80 инструкций и 20 предупреждений сети; 28 терминов × 5; системный выбор локали, script-specific Uzbek Latin, source parity, Python и iOS/Android сборки.
- [ ] Отдельный QA перед релизом: независимая языковая редактура и физические устройства, доступность, длинные подписи, шрифты и названия Shortcuts.

## 29.10.2026 · APL Core-26 / ur, bn, pa-Guru, ta, te

- [x] Полные каталоги Tier-2 (урду, бенгальский, панджаби гурмукхи, тамильский, телугу), 155 iOS/104 Android/193 desktop на язык, итого 26 языков.
- [x] 28 терминов × 5, редактура 80 инструкций и 20 сетевых предупреждений, защита урду RTL; уточнение script-specific Punjabi Gurmukhi; tests, iOS Simulator UI-only и Android Public/Private.
- [ ] В отдельном QA: native-speaker proofread, физические устройства, VoiceOver/TalkBack, LTR IP/URL и полное зеркалирование Tk при необходимости.

## 29.10.2026 · APL Core-21 — hi/ar/vi/pl/th

- [x] Полные локализации хинди, арабского, вьетнамского, польского, тайского: 155 iOS + 104 Android + 193 desktop строк для каждого языка; всего 21 язык.
- [x] Терминологическая вычитка, исправление 80 инструкций и 5 сообщений восстановления сети; арабский RTL, LTR поля адресов/IP; 21 языковой тест, проверки Python/iOS/Android.
- [ ] До следующего релиза: визуальная QA на реальных устройствах, имена локализованных Shortcuts и корректная геометрия RTL в desktop; независимая носительская редактура при необходимости.

## 29.10.2026 · APL Core-16 / NL, ID, TR

- [x] Добавлено 3 полных языка из Core: нидерландский `nl`, индонезийский `id`, турецкий `tr`, по 452 строки/язык (iOS 155, Android 104, desktop 193).
- [x] Внедрены языковые селекторы и 28 терминов глоссария; вычитаны 54 длинные инструкции и 21 предупреждение о восстановлении сети; регрессионные тесты добавлены.
- [ ] Реальная UI/VoiceOver/TalkBack проверка всех трёх локалей перед включением в релиз. Документ QA: `docs/APL_CORE16_LOCALIZATION_QA_2026-10-29.md`.

## 29.10.2026 · Core-13: редактура + фарси (PR #272)

- [x] Повторная вычитка 12 существующих языков: 67 дополнительно исправленных текстов автоматизации, режимов и инструкций.
- [x] Полный корпус `fa` — 155 iOS, 104 Android, 193 настольные строки; iOS picker + RTL, Android RTL и desktop-поддержка текста справа налево; добавлены тесты.
- [ ] Приёмка персидского RTL на реальных устройствах и зеркалирование сетки Tk, если потребуется. См. `docs/APL_CORE13_PERSIAN_EDITORIAL_QA_2026-10-29.md`.

# Arvectum Proxy Launcher — canonical roadmap

## 31.10.2026 · iOS/macOS release reconciliation (supersedes dated snapshots below)

- **PUBLIC / VERIFIED:** Apple iTunes Lookup RU, app ID `6816013574`: **iOS 0.1.40 (build 45)** published **2026-10-30T17:04:45Z**. Historical 0.1.37–0.1.39 status claims below are not current.
- **0.1.38 PUBLISHED:** System/Light/Dark themes; arvectum.com support and marketing URLs.
- **0.1.39 PUBLISHED:** skippable onboarding, proxy-field help, System/Russian/English language selection, Yandex RSYA banner integration `R-M-20288304-1`.
- **0.1.40 PUBLISHED / ADS ACCEPTED:** moved banner into TabView safe area; added ad diagnostics. Owner confirms the RSYA banner is visible in published **0.1.40 and 0.1.41**; the 0.1.40 App Store review passed with the existing no-data-collected privacy declaration. Treat advertising implementation as **DONE**, not an open product blocker. The 0.1.41 public status is owner-reported (not independently Apple-Lookup-verified in this documentation update).
- **SOURCE INTEGRATION DONE:** iOS ads, Smart Exclusions, universal import, 50 iOS locales and 47 ASO locales merged to `main` in PR #278 (commit `b4e8a9fd`); 36 GitHub checks PASS, 4 conditional SKIPPED. Physical iPhone previously passed 3 import UI tests and running QR camera. No new App Store binary was uploaded by this merge.
- **iOS 0.1.41 (build 46):** 50 locale catalogs, 47 App Store ASO localizations and 94 iPhone screenshots were prepared and 0.1.41 submitted for Apple review; distinguish review submission from independently verified public availability. Source merged to GitHub `main` via PR #278; App Store review/publication is independent of source integration.
- **P1 IMPLEMENTED SOURCE / VALIDATED:** Smart Exclusions dependency scan and universal import (clipboard/files/QR/deep link) have Swift/simulator tests; iPhone 13 import UI tests 3/3 PASS and camera readiness confirmed. Real QR acquisition remains optional before release. **P1 OPEN:** failure diagnostics (offline/DNS/TCP/HTTP 407/tunnel), physical VoiceOver/accessibility QA.
- **P2 / RESEARCH:** widgets/quick actions, managed profiles and marketplace, advanced VPN transports, GOST VPN feasibility.
- **OWNER DECISION / ADS CLOSED:** do not repeatedly reopen speculative Apple VPN-advertising or privacy-declaration warnings. Preserve the accepted App Store privacy declaration; revisit only on material new evidence or explicit owner request. Apple approval is recorded for the submitted version, not as a blanket future ruling.
- **macOS 0.2.20:** signed build 10 was submitted for App Review; the build/upload obstacle is closed. Apple approval and publication are separate pending external results.
- **WORKTREE SAFETY:** Mac mini local `main` has uncommitted user changes. Do not reset/rebase/overwrite its checkpoint or working files; use a clean integration worktree.

## 29.10.2026 · Core-12 редакторский проход (PR #272)

- [x] Вычитка смысла и технических терминов на 12 языках для iOS/Android/desktop: 5424 записей проверены структурно, 425 переводов исправлены; каталог из 28 терминов и регрессионные проверки введены в source. См. [редакторский QA](APL_CORE12_EDITORIAL_QA_2026-10-29.md).
- [ ] Независимая редактура носителями, проверка точных названий Shortcut actions и UI на устройствах, VoiceOver/TalkBack, privacy/ads соответствие фактическому бинарнику — отдельные обязательные гейты до релиза.
- [ ] В исходном iOS тексте остаются старые фактические утверждения «Без аналитики и рекламы»; при появлении рекламного SDK они не должны попасть в новую сборку без сверки. **Текущую Apple карточку/подачу не менять этой задачей.**

## 29.10.2026 · APL localization / Core-12 — первая исходная волна

- [x] Из канонического реестра Arvectum Tools Core перенесена базовая 12-язычная матрица: `en`, `ru`, `es`, `fr`, `de`, `it`, `pt-BR`, `pt-PT`, `ja`, `ko`, `zh-Hans`, `zh-Hant` (источники, не магазинные карточки).
- [x] iOS: по 155 существующих UI/онбординг/приватность ключей на язык, 12 вариантов в переключателе и корректный системный fallback; Android: штатные ресурсы для 12 языков, статические надписи и динамические сообщения; desktop (macOS/Windows/Linux): 193 локализованные исходные фразы Tk и выбор по языку ОС.
- [ ] Следующая волна — расширять реестр только реально переведёнными каталожными наборами, начиная с `nl` (в Core пока частично), далее Tier 1 `hi, ar, id, tr, vi, pl, th`; задача будущей волны, не часть текущего релиза.
- [ ] Профессиональная редактура, реальный device/simulator GUI QA, экранные переполнения, accessibility, App Store локализованные карточки/скриншоты и отдельное разрешение публикации. Структурная полнота **не означает публикацию**.
- [ ] Полная iOS-сборка требует штатного patched `tun2proxy.xcframework` для CI/подписанного архива; локализации проверяются отдельно. Последняя версия в App Store Connect/проверке, карточки приватности и текущие бинарники этой задачей **не изменяются**.

[Матрица и условия приёмки](../localization/README.md).


## 28.10.2026 · C19 — macOS wake guard безопасное автоматическое восстановление UI

- [x] Текущий macOS GUI автоматически обновляет recovery controls после истечения wake guard без focus/click, повторный сон продлевает guard до безопасного expiry, а обычный Off остаётся доступным. 47/47 `test_proxy_gui` PASS (Python 3.12 + Tk 9.1); исходники в отдельном PR. [C19 QA](APL_MAC_WAKE_GUARD_C19_QA_2026-10-28.md).
- [ ] Реальная проверка сна/пробуждения MacBook, статуса proxy worker и Safari/ChatGPT, обновлённая подписанная сборка — не пройдены и не заявляются.


Updated: 2026-10-31 (iOS 0.1.40 public release verified; dated sections below are historical snapshots)
Canonical GitHub repository: `arvectum2/proxy-launcher`  
Canonical branch: `main`  
Current stable product line: 0.2.16 — public release for Windows x64, Astra Linux 1.8 x86-64, RED OS 8.0.3 x86-64, generic Linux x86-64 AppImage and Developer ID-signed/notarized macOS Apple Silicon/Intel DMGs

Status legend: **DONE**, **PUBLISHED**, **CURRENT**, **READY NOW**, **READY**, **IMPLEMENTED**, **PARTIAL**, **HUMAN/LEGAL PENDING**, **STOP-GATE**, **PAUSED**, **DEFERRED**, **FUTURE**.

## 28.10.2026 · C18 публичная iOS-проверка (новее нижнего среза 27.10)

- [x] **APL iOS 0.1.38 опубликована:** Apple Lookup по одному ID на страну подтвердил `0.1.38` в **15/16** проверенных регионах, дата `2026-10-27T20:24:47Z`, RU минимум iOS 15.0. **CN — `resultCount=0`**, версия/причина недоступности неизвестны. [Доказательство](monetization/APL_IOS_C18_PUBLIC_CHECK_2026-10-28.md).
- [x] Исходники тем и Support/Marketing URL объединены PR #265; прежняя запись ниже «не опубликовано» относится только к исходному состоянию 27.10, **не** к текущему магазину.
- [ ] Реклама в iOS APL пока отсутствует, Apple VPN Guideline 5.4 и vendor ad-data STOP-GATE сохраняются; [план](monetization/ios-appstore-advertising.md). Публикация новой версии/SDK/metadata только по отдельному разрешению.

## Синхронизация 27.10.2026 · мобильные приложения, продуктовая очередь

Этот блок новее исторических дат ниже. Последний стабильный desktop baseline в GitHub `main` на момент сверки — 0.2.16; точную публичную версию по каждому каналу и статус Mac App Store 0.2.19 (8) необходимо перепроверить, а не считать прошлую подачу публикацией.

- [x] Android: рабочий мобильный VpnService/TUN, профили, failover, реальная 0.1.17 опубликована; 0.1.19 site exclusions интегрированы и физически принимались, но факт публичного релиза этой версии требует отдельной проверки.
- [ ] Android P0/P1: MOB-004 Yandex Ads и двухканальная дистрибуция (публичный APK с рекламой и приватный без SDK), решение об update/package identity, consent/QA/реальные устройства. Монетизация — owner-gated, не запускать автоматически.
- [x] **iOS APL:** опубликована **0.1.37 (build 41)**; Apple API verified в [PR #264](https://github.com/arvectum2/proxy-launcher/pull/264); владельцем сообщено 100+ установок (количество не сверено с ASC Analytics). Старую запись 0.1.36 (40) как текущую считать ошибочной.
- [x] iOS P0 **реализовано в PR #265**, не опубликовано: выбор System/Light/Dark, сохранение AppStorage, семантические цвета на основных экранах; **0.1.38 (build 42)** подписан и IPA экспортирован, пакетные тесты PASS. [ ] Отдельно нужны CI/слияние, физическая проверка VoiceOver/контраста и проверка фактического Apple Review/publication.
- [x] iOS P0: **https://arvectum.com/app-ads.txt** проверен; 0.1.38 (42) [PR #265](https://github.com/arvectum2/proxy-launcher/pull/265) готовит **Support URL и Marketing URL = https://arvectum.com/** для RU/en-US, ASC metadata write/readback HTTP 200. [ ] В опубликованной 0.1.37 ссылки **не изменены** (Apple API 409 STATE_ERROR при попытке правки READY_FOR_SALE); подтвердить live после отдельного релиза.
- [ ] iOS P1 реклама: план в [PR #262](https://github.com/arvectum2/proxy-launcher/pull/262), [issue #261](https://github.com/arvectum2/proxy-launcher/issues/261). В **0.1.38 (42) рекламного SDK нет**. Прежде чем внедрять нативный баннер РСЯ, пройти юридическую/Apple App Review Guideline **5.4 (VPN-app advertisement)** проверку, privacy/consent, real fill/no-fill и доходность; не обещать рекламу в VPN-клиенте как заранее разрешённую.
- [ ] Common P1: Smart Exclusions — on-device анализ зависимых доменов (например, gu-st.ru для gosuslugi.ru), понятное управление, защита privacy/rollback; не смешивать с уже реализованным ручным исключением.
- [ ] Research: коммерческий ГОСТ-VPN клиент для Apple/macOS/iOS — API/криптография, интероперабельность, правовая квалификация, лицензирование и сертификация, App Store допуск; **не заявлять сертификацию или совместимость до проверки**.
- [ ] Desktop: Windows full-trust publisher signing; per-app routing architecture; macOS production notarization и Store status; Linux acceptance. Сохранять fail-safe rollback/owner gates из канонического плана.

**Граница:** без отправки новых App Store/Google/RuStore билдов, изменений опубликованных карточек, сертификатов или платного API. Проверка статуса — read-only. Бэклог не равен одобренной разработке каждой отложенной ветки.


## 0. Repository authority and release baseline

- **DONE** — source/history/tags were recovered into `arvectum2/proxy-launcher`; `main` is the canonical integration branch.
- **DONE** — current governance, installer/support and repository-identity references are normalized to the canonical slug without rewriting historical provenance.
- **DONE** — GitVerse mirror logic is owner-independent on the GitHub side and current GitHub/GitVerse release mirroring is operational.
- **DONE** — exact-SHA GitHub Actions evidence was rebuilt in the canonical repository for Windows portable, Windows installer/Gate R6, SAST, SBOM, provenance and release evidence.
- **DONE** — `main` protection is governed by the active `Protect main` ruleset; PR + required `build` enforcement and negative merge acceptance have been proven.
- **DONE** — stale Windows PowerShell 5.1 signing-chain encoding contract was corrected in PR #43; `Windows Russian-first Production Signing` is green again without changing production signing behavior.
- **MIGRATION CLOSED** — the `arvectum1 -> arvectum2` repository migration is no longer an active project gate.

Historical repository identifiers remain valid only inside explicit provenance, closed acceptance, immutable baseline or historical workflow material. They are not current operational authorities.

## 1. Current stable product line

- **CURRENT / PUBLISHED — v0.2.16** (published 2026-09-25): Windows x64 Setup + portable ZIP, Astra Linux x86-64 DEB, RED OS 8.0.3 x86-64 RPM, generic Linux x86-64 AppImage, Developer ID-signed/notarized macOS Apple Silicon + Intel DMGs, plus SHA256SUMS.txt.
- **EXACT RELEASE OBJECT** — immutable v0.2.16 annotated tag/release points to `6799297bf1492d352ca9d78a0a49b2adf3345d2a`; GitHub asset digests, exact-SHA Release Evidence Package, Developer ID/notarization evidence and GitVerse public payload parity were verified.
- **POST-RELEASE METADATA ONLY** — any main commits after the v0.2.16 tag are documentation/checkpoint reconciliation only unless a later product task explicitly changes the product version.
- **v0.2.11** (published 2026-09-20) carried the Windows PAC/WPAD isolation fix and macOS Safari/CONNECT routing hardening.
- **v0.2.12** publishes the verified macOS long-sleep recovery and Android long-sleep/foreground VPN reconciliation while preserving immutable v0.2.11.
- **CURRENT SAFETY CONTRACT** — Windows rollback/recovery retains saved-or-Arvectum ownership/fail-closed semantics; Astra/Fly and RED OS/KDE real-host acceptance remain valid unless a material platform/recovery change requires rerun.
- **DONE / MAC PHYSICAL** — the v0.2.12 macOS long-sleep fix has real MacBook acceptance evidence: roughly 96 seconds Maintenance Sleep recovered without disabling APL or restarting the browser, with fresh CONNECT 200 after wake.
- **DONE / MAC TEST DISTRIBUTION** — `v0.2.10-macos-test.1` and `v0.2.10-macos-test.2` arm64 prereleases exist for dogfood. They are not the stable public macOS lane and do not imply Developer ID/notarization.
- **HISTORICAL ANCHOR** — v0.2.5 remains the first physically sealed Windows CFA-safe baseline and immutable provenance anchor.
- **HISTORICAL PROGRESSION** — v0.2.6 Windows+Astra; v0.2.7 RED OS; v0.2.8 Linux recovery hardening; v0.2.9 Windows recovery symmetry; v0.2.10 AppImage promotion; v0.2.11 PAC/WPAD + Safari routing fixes; v0.2.12 long-sleep recovery.

Current canonical main verified before this roadmap update: 6b3a9c4a2b18585487a3df0504d9b62b0110a292.
## 2. Russian-first release trust and Windows public trust

- **DONE** — APL-REL-010 real Rutoken/CryptoPro detached-signature POC and the Russian release-evidence architecture.
- **DONE / HISTORICAL EVIDENCE** — company УКЭП/CryptoPro remains RELEASE-EVIDENCE-ONLY; it is not Microsoft Authenticode/SmartScreen publisher trust.
- **DONE** — APL-REL-011/012/013 release manifest, verification UX and fail-closed Russian production release gate.
- **CURRENT PUBLIC RELEASE** — v0.2.16 is published without native Windows Authenticode; macOS Developer ID/notarization is a separate platform trust path.
- **READY FOR REVIEW REFRESH — issue #30, PR #161** — #161 is the latest substantive APL-REL-016 packet, but it became stale after later unsigned releases. With immutable v0.2.16 now public, refresh/rebase from current main and make **v0.2.17+** the first eligible future native Authenticode/public-trust release.
- **SUPERSEDED REVIEW HISTORY** — PRs #132 and #157 preserve older v0.2.10/v0.2.12-era preparation but are not the current packet.
- **OWNER GATE** — after refresh, provider/certificate selection, spend, key custody, packet merge as an approved decision, production signing and release remain Owner-reserved.
- **RULE** — never retrofit embedded signing into an immutable published release; every trust change belongs to a new version.

## 3. IP / legal / sovereignty

- **DONE** — APL-IP-002 platform sovereignty audits.
- **DONE** — APL-IP-003 canonical source refactor, Slices 1–23.
- **DONE** — APL-IP-004 promoted-artifact third-party license bundle engineering.
- **[Web] DONE — post-APL-IP-004 review reconciliation** — historical governance anchor remains candidate `ef9846e151a2e4e7046169e0787603969018cc97`; later v0.2.9 filing evidence does not rewrite that historical review.
- **HISTORICAL CONTRACT — CONDITIONAL / POST-APL-IP-004 ENGINEERING RECONCILED / HUMAN-LEGAL PENDING.** This phrase is retained solely for the historical clean-IP/legal-baseline contract; it does not mean the current registry filing-evidence packet is blocked.
- **[Web after explicit APPROVED] — create governed clean-IP baseline/tag** only if a distinct clean-IP/legal-baseline action is deliberately reopened.
- **DONE FOR CURRENT FILING EVIDENCE — APL-IP-001 / v0.2.9.**
- **HISTORICAL ANCHOR** — v0.2.5 remains the first physically sealed Windows CFA-safe IP/provenance baseline; its source/tag/artifact evidence and 2026-09-14 packet are preserved and are not rewritten.
- **DONE / EXACT-OBJECT ENGINEERING** — accepted v0.2.9 source commit `ca7c1019...`, source tree `55f2d50f...`, immutable tag commit `d13d9dac...` and promoted release-package digests are governed.
- **DONE / EXACT-TREE EVIDENCE** — provenance run `35255499712` and CycloneDX SBOM run `35255499669` bind to the exact released source tree.
- **DONE / ENGINEERING DRIFT RECONCILIATION** — material v0.2.5 -> v0.2.9 evolution is classified across Astra/Linux, RED OS/RPM, Linux recovery and Windows rollback-ownership slices.
- **DONE / OWNER FACTS** — the actual 2026-09-14 private sole-participant/rightsholder decision was reviewed; it identifies Arvectum Proxy Launcher without a version number, transfers the exclusive right in full and authorizes modification/reworking. Current Rospatent, corporate/Russian-control and human creative-control facts were confirmed by the Owner.
- **v0.2.9 HISTORICAL SCOPE** — Windows Setup + portable, Astra DEB and RED OS RPM. Owner directive 2026-09-18 separately admits AppImage for the next release; immutable v0.2.9 evidence is not rewritten.
- **PROCESS CORRECTION** — the previously prepared R-1B two-party/self-signing future-rights agreement is not a mandatory APL-IP-001 or registry-filing step. It is retained only as optional external legal hardening for the residual question of later human-authored copyrightable contributions. Do not reintroduce it as a blocker without new Owner/legal input.
- **RULE** — repository evidence is not a legal opinion. If the registry/expert or external counsel specifically requests a stronger chain-of-title instrument for later contributions, handle that as a targeted legal-hardening task rather than per-version compliance ritual.

Canonical current records: `docs/APL_IP_001_V0_2_9_SIGNOFF.md`, `docs/evidence/APL_IP_001_V0_2_9_CANDIDATE_RECONCILIATION_2026-09-18.md`, `docs/evidence/APL_IP_001_V0_2_9_OWNER_FACT_CONFIRMATION_2026-09-18.md`. Historical v0.2.5 records remain evidence.

## 4. Linux / Astra Linux

- **DONE** — APL-LNX-001..009 engineering: environment detection, NetworkManager preflight, capability/PolicyKit UX, autostart, diagnostics, Debian packaging and CI acceptance.
- **DONE / PHYSICAL PASS** — APL-LNX-010 / Gate R8 on Astra Linux Special Edition 1.8/Fly. Real-host evidence covers install, GUI/runtime, NetworkManager enable/disable, exact rollback, crash/reboot recovery, autostart, package lifecycle, diagnostics/privacy and cleanup.
- **DONE** — APL-LNX-011 fixed Firefox system-proxy behavior on Astra/Fly and was closed by PR #71/#72.
- **CURRENT RELEASE** — v0.2.16 publishes Arvectum-Proxy-Launcher-0.2.16-astra-linux-amd64.deb; v0.2.9 remains the governed registry-filing evidence baseline.
- **PROMOTED LANE** — Debian .deb remains the preferred Astra/Linux package.
- **PROMOTED FOR NEXT RELEASE** — the x86_64 AppImage lane uses the same canonical Linux frozen executable, hash-pinned appimagetool/type-2 runtime, embedded runtime/third-party notices, exact-main CI reuse and release checksum coverage. `v0.2.9` remains unchanged.
## 5. Russian Software Register / APL-REG-001

This is an active compliance/filing workstream, but repository dossier preparation is now substantially complete.

- **DECIDED WORKING CLASS** — 02.02 — Программы обслуживания, subject to live classifier/law recheck immediately before filing.
- **DONE / PHYSICAL** — first trusted-OS acceptance record: Astra Linux SE 1.8.
- **DONE / PHYSICAL** — second trusted-OS acceptance record: RED OS 8.0.3 Standard Desktop x86-64, merged in PR #83.
- **DONE** — APL-REG-001D filing-grade documentation dossier for v0.2.9 merged in PR #95; final checkpoint PR #96 records 6/6 focused dossier tests and 10/10 exact-head GitHub workflows successful.
- **CURRENT LEGAL TIMING BASELINE** — under the official baseline rechecked on 2026-09-17, the two-trusted-OS condition for class 02.02 starts on **2027-01-01**. Existing Astra/RED acceptance is retained as future-proof compatibility evidence; exact v0.2.9 reruns are preferred but are not represented as a current 2026 filing prerequisite.
- **PRE-SUBMISSION / HOLD** — external filing is blocked on real HUMAN/PRIVATE/PHYSICAL evidence: exclusive-right/corporate/Russian-control chain, applicable foreign-payment/accounting evidence, APL-REG-001B physical sovereign lifecycle proof, factual Russian support/modification contacts, final exact-v0.2.9 Russian-GUI visual review, signer authority/qualified electronic signature, and a live law/portal recheck.
- **HARD STOP** — automation must not sign or submit the Ministry/registry application or ingest УКЭП/private-key material.

Canonical dossier: docs/registry/. Canonical pre-submission gate: docs/registry/APL_REG_001F_PRE_SUBMISSION_AUDIT.md.
## 31.10.2026 · macOS 0.2.20 build 10 — corrective TLS relay resource lifetime (QA)

- [x] One-hour TestFlight build 9 run FAILED: 101 TCP, 81 CLOSE_WAIT, 9 HTTPS failures, later VPN disconnected. Do not publish build 9.
- [x] Implement HTTPS TLS relay cap (90 connections), 90-second idle reaper / 15-minute max age, guaranteed stop cleanup; signed Release build 10 archived, focused tests PASS.
- [x] Apple server validation/upload: build 10 VALID; Internal TestFlight IN_BETA_TESTING; 0.2.20 draft linked to build 10; Russian release notes ready.
- [x] Live TLS-relay integration: 105 local TCP clients, 90 upstream max, 0 after 90-second inactivity cutoff (PASS).
- [x] Build 10 installed on MacBook; 65-minute soak complete (66 samples): zero HTTPS/VPN/Tailscale failures, stable tunnel PID; 81 TCP max, transient CLOSE_WAIT peak 40 early, draining to 24 TCP/3 CLOSE_WAIT at the end. Human QA accepted with documented threshold warning (raw automatic REVIEW retained).
- [ ] After green PR CI and metadata validation, merge PR #274 and submit build 10 to macOS App Review with MANUAL release. Do not change live macOS 0.2.19 or pending iOS review.

## 30.10.2026 · macOS 0.2.20 / build 9 — socket-pressure hardening, INTERNAL QA

- [x] Apple TestFlight build 9 (0.2.20) processed as VALID; internal group active; saved profiles retained on MacBook.
- [x] Exact pinned patched tun2proxy rebuilt; Debug/Release/extension compiled; CI checks green; PR #274.
- [x] macOS Packet Tunnel bounds CLOSE_WAIT/TCP pressure and TLS relay releases closed connections; legacy external guard unloaded and autostart disabled on QA MacBook.
- [ ] Physical one-hour soak under ordinary load (passive MacBook JSONL monitor launched; first ~18 min stable), verify resilience and real primary recovery when PX6 becomes reachable.
- [x] Deterministic primary/backup/failback policy smoke 10 assertions PASS; PR #274 CI previous run 19 PASS / 4 skipped. Created macOS 0.2.20 App Store draft; current public 0.2.19 untouched.
- [ ] Apple Developer Program License Agreement updated: Account Holder must accept before new public review submission; Admin session cannot accept. Once both physical QA and Apple agreement gates pass, associate TestFlight build 9, finalize ru What's New and submit macOS review.

## 6. macOS

- **DONE** — APL-MAC-001..008 engineering/acceptance track and Gate R9 evidence retained.
- **DONE / TEST DISTRIBUTION** — arm64 prereleases `v0.2.10-macos-test.1` and `v0.2.10-macos-test.2` were published for dogfood and mirrored with checksum parity.
- **DONE / ROUTING + WAKE HARDENING** — PRs #141/#143/#146/#149 plus later v0.2.14/v0.2.15 recovery work close the current direct-distribution routing/sleep baseline.
- **PRODUCTION DISTRIBUTION — DONE / PUBLISHED v0.2.16** — exact-main ARM64/Intel packages were promoted through the Arvectum Mac mini, signed with Developer ID Application, Apple-notarized/stapled, Gatekeeper-verified, published and mirrored with payload parity.
- **NEXT DIRECT DESKTOP RELEASE — MANDATORY macOS recovery inclusion (v0.2.17+).** Carry forward PR #203 (reserved wake-refresh fail-closed sentinel recovery) and PR #207 (exact-endpoint HTTP/HTTPS enable-bit drift recovery). Release acceptance must physically verify: APL start → induced exact-endpoint enable-bit drift → rollback exit 0 → all saved network services match the pre-APL snapshot → direct and ordinary HTTPS succeed → legacy 127.0.0.1:1080/8082 tunnel remains untouched. Do not ship the next direct macOS desktop build from a source point older than merge commit 46aef7ecfd165aa03145d2a74d4aba1ba44d972d.
- **MAC APP STORE — CURRENT 2026-10-14: v0.2.19 build 8 WAITING_FOR_REVIEW / MANUAL RELEASE.** Owner verified Safari site exclusions in TestFlight, Apple accepted the review submission; publicly available macOS Store version remains v0.2.17. The Store lane remains separate from immutable direct v0.2.16. The following build1–3 notes are historical.
  - Initial build 1 was submitted on 2026-09-26 and rejected on 2026-09-28 under Guidelines 2.1.0 App Completeness and 2.4.5 Hardware Compatibility.
  - PR #223 merged the binary remediation at `ad09b2393def6c498daa8d67d2439b1d1aac9502`: passive launch no longer mutates Network Extension preferences, Store help no longer advertises GitHub/self-update behavior, and the Catalyst minimum was corrected.
  - Build 2 remains intentionally unused because its uploaded metadata reported macOS 12.0 minimum.
  - Build 3 remains the accepted binary: ARM64 Mac Catalyst + PacketTunnel, `LSMinimumSystemVersion=13.0`, Apple validation PASS, physical passive-launch smoke PASS, `usesNonExemptEncryption=false`.
  - Apple returned a second review response on 2026-10-01 covering Guideline 5.2.5 product naming plus Guideline 2.1 reviewer access and VPN/data-handling questions. These were metadata/reviewer-information issues, not a new binary defect.
  - On 2026-10-02 the App Store name was changed to `Proxy Launcher by Arvectum`; App Review Information was updated with working reviewer-access instructions and direct VPN/data answers; a reviewer reply was sent; the existing build 3 review item was resolved and resubmitted without rebuilding.
  - **HISTORICAL ASC STATE (2026-10-02):** v0.2.17 (3) was `WAITING_FOR_REVIEW`; it subsequently became public. Current review is v0.2.19 (8), MANUAL release, independent of this old submission.
- **MANDATORY HELP UX — DONE / PHYSICAL PASS.** The standard macOS Help item opens bundled offline help.
  - Direct Developer ID builds may expose GitHub/release links appropriate to direct distribution.
  - Mac App Store builds must remain useful offline and rely on App Store update semantics; the build-3 remediation removes competing GitHub Releases/self-update language from the Store help flow.
  - Core offline sections remain: **Getting Started**, **status meanings**, **proxy formats**, **Troubleshooting**, **About & Privacy**.
  - No Store build may ship a competing self-updater.
- **OPTIONAL FUTURE** — keep `.app`/DMG as the normal direct macOS distribution lane; add a separate portable form only if it provides real benefit without weakening recovery/update semantics.

## 6A. Smart Exclusions — automatic related-site discovery (APL-SMART-001..004)

**OWNER-APPROVED / PLANNED FOR A LATER SPRINT (2026-10-14). NOT PART OF MAC APP STORE 0.2.19 (8).** The user enters one website, and APL discovers its essential supporting domains, maintains a safe local dependency graph and routes those connections directly. Release 0.2.19 (8) has been signed, physically tested and submitted for Apple App Review; do **not** modify or rebuild that binary for Smart Exclusions.

**Baseline / motivating case:** Safari loaded the main `www.gosuslugi.ru` HTML directly (HTTP 200), but lacked styles and JS because the separate `gu-st.ru` asset host was still proxied. PR #255 manually added the verified dependency and is merged; owner confirmed build 8 works. This is a hard-coded workaround, not discovery.

### Phase A — local dependency analysis and test (APL-SMART-001)

- Offer an opt-in **Умное исключение** on a parent URL. A bounded on-device WebKit analysis checks initial redirects, scripts/module imports, CSS, fonts, images, API/fetch hosts and CDN assets when observable. Auth-gated routes and dynamic resource origins require later learning/confirmation; no user passwords, TLS interception or unrelated browsing history.
- Build a local graph `root site → host → resource type/source → confidence/last seen`. Classify first-party/necessary assets separately from analytics, ads and broad third-party/CDN domains. Auto-exclude high-confidence necessary origins only; request confirmation for ambiguous hosts. Enforce maximum graph size and expiry.
- Test **full loading**, not only DNS, TCP or main-frame HTTP 200. Show site-health status, missing resources, retry and manual fallback. Validate `www`, redirects, CNAMEs, A/AAAA, changed IPs, third-party shared CDN, blocked assets, and inaccessible/login-protected flows.
- **DoD:** the user adds only `gosuslugi.ru` and APL discovers `gu-st.ru` without a Gosuslugi-specific hard-coded mapping; physical Safari page fully renders with APL active; `github.com` and unrelated hosts remain on selected proxy. Tests include at least two unrelated real sites. Ship in a NEW feature version, not App Store 0.2.19.

### Phase B — usable rules and bounded refresh (APL-SMART-002)

- Present one parent exception with an expandable, auditable list of auto-discovered child hosts, reason, confidence, last check and owner override. Provide single removal, clear with confirmation and Undo; shared dependency removed only when no other parent references it.
- First use existing macOS/iOS `PacketTunnelProvider.resolveExclusions` and patched tun2proxy DNS `--dns-bypass`: apply both real-IP `NEPacketTunnelNetworkSettings.excludedRoutes` and DNS mappings together, with bounded refresh/reconnect, TTL/IPv6 handling, rollback and clear failure messages. **Do not claim runtime rule editing already exists.**
- Store minimal metadata **on-device**, with user-controlled retention and deletion. Never silently upload browsing logs, secrets or dependency graphs.
- **DoD:** changes survive restart, cleanup is complete, unrelated VPN traffic never silently bypasses its configured proxy, and updates fail safely if DNS or the proxy is unavailable.

### Phase C — dynamic Rust direct/proxy routing (APL-SMART-003)

- Research and prototype a **per-domain/per-connection policy engine** in Rust tun2proxy and Network Extension with direct physical egress, instead of relying on startup-only IP `excludedRoutes`. Validate Apple extension/platform capabilities and safe socket binding before architectural commitment.
- Handle DNS TTL/CNAME/cache changes, IPv4/IPv6, shared CDN IPs, TCP/TLS/WebSocket, UDP/QUIC/HTTP3 where feasible, DNS-over-HTTPS and ECH visibility limitations; avoid DNS leaks, bypass of arbitrary third-party traffic, proxy credential disclosure or direct/utun routing loops.
- **DoD:** new flows observe updated site rules without toggling VPN, non-excluded flows remain proxied, shared-IP and sleep/reconnect/failure regression tests pass on a real MacBook; Android/iOS parity requires separate platform acceptance.

### Phase D — optional Safari extension / runtime learning (APL-SMART-004)

- Consider Safari Web Extension for *per-navigation* dependency attribution after interactive login only with explicit installation and per-site permissions. Do not make the extension mandatory or assert full visibility into every browser/protocol; keep an understandable fallback on Chromium/Firefox.
- Retain observations locally, avoid surveillance of unrelated tabs or credentials, and recheck App Store VPN rules/privacy declarations before requesting permissions.

**Honest promise:** minimize manual domain management, proactively discover and repair gaps, but never promise 100% guaranteed success for arbitrarily dynamic/authenticated sites. Start a separate task/branch after 0.2.19 review; shipping requires real browser QA and owner authorization.

## 7. Per-application routing — application exclusions and desktop enforcement

- **DONE** — APL-ROUTE-001 platform-neutral routing-rule model.
- **DONE** — APL-ROUTE-002 per-platform feasibility matrix.
- **AUTONOMOUS COMPLETE / LOCAL-NATIVE PENDING** — APL-ROUTE-003 Windows read-only/control-plane prototype.
- **DONE** — APL-ROUTE-004 durable ownership/recovery/security journal.
- **APPLICATION EXCLUSIONS CONTROL PLANE — IMPLEMENTED.** PR #183 added deterministic application-exclusion persistence/capability semantics plus Android live enforcement through `VpnService.Builder.addDisallowedApplication`.
- **ANDROID UI / CURRENT MAIN — 0.1.38 / versionCode 39.** The accepted adaptive/profile/application-exclusion baseline is retained; PR #221 layers the current public/private Android distribution flavors on top without regressing manual profiles, Auto, site exclusions or application exclusions.
- **iOS CONSUMER PATH — SHORTCUTS AUTOMATION.** Native unmanaged consumer iOS cannot truthfully offer arbitrary Per-App VPN selection; PRs #185/#187/#189 provide the supported consumer workaround using APL App Intents + Shortcuts Opened/Closed automations. Managed/MDM Per-App VPN remains a different future capability.
- **WINDOWS PRODUCTION ARCHITECTURE — OWNER SELECTED / IMPLEMENTED / PHYSICAL PASS.** Production per-application routing uses the official signed WinDivert 2.2.2 stack plus the narrow Arvectum routing service and local proxy. PR #241 merged the production implementation to main at `61fcf2c0fae1e1b0ca93b2271eb3b907f49db352`; PR #243 merged the physical-installer compatibility fix at `f61f506761c79a882470ebdbf9f34a1aab9baf28`. The Arvectum-owned custom WFP callout path is lab-only and is not the production architecture.
- **WINDOWS PHYSICAL E2E — DONE.** Exact-head Windows CI passed for installer, portable, WinDivert production and public-trust gates. Physical `ArutyunovNS` acceptance proved fresh install, GUI-selected `curl.exe` DIRECT vs unselected `powershell.exe` PROXY, live rule removal/re-add, disconnect/reconnect, forced-runtime-crash rollback and active-session reboot recovery. The production path does not require an Arvectum-owned Microsoft kernel-driver signing certificate.
- **RELEASE BOUNDARY.** These merges update current main only. Published desktop v0.2.16 remains immutable and must not be represented as containing this later Windows per-app implementation. Shipping it requires the next explicit Windows desktop release task and release acceptance.
- **ANDROID ACCEPTANCE BOUNDARY** — implementation and UI are merged, but do not invent the dedicated public-IP bypass proof if it has not been recorded separately.
- **APL-UI-001 GATE — DONE.** The cross-platform Adaptive UI was merged in PR #193 by explicit Owner decision; the remaining unavailable physical-platform acceptance was waived for that merge only and is not claimed as performed.

## 7A. Cross-platform Adaptive UI — APL-UI-001 — DONE / MERGED

Design decision source: `docs/APL_UI_UX_CROSSCHECK_20260926.md`.

- Shared navy/mint tokens, profile/exclusion language, connection-state semantics and one stateful primary Connect/Disconnect action are implemented across supported UI families.
- Mobile remains touch-first; desktop uses compact sidebar/desktop composition and native platform conventions.
- Top-level information model is Home, Profiles, Activity/Diagnostics and Settings.
- macOS recovery-state Home CTA was corrected during physical review.
- Focused desktop/UI regression suite passed 53/53; exact-head cross-platform/security CI was green.
- PR #193 merged on 2026-09-27 after explicit Owner instruction. Unperformed host-specific acceptance is not relabeled as PASS.

## 7B. Universal connection input and managed configuration — APL-CONNECT-001 — FUTURE / PRODUCT-APPROVED

**Product principle:** APL should accept whatever connection material the user already has and keep protocol complexity out of the primary UX. The primary action remains one simple **Add connection / Connect** flow; protocol names and routing internals belong in detected details or an Advanced section.

- **ORDINARY PROXY — RETAIN CURRENT SIMPLE PATH.** Accept `host:port`, `host:port:login:password`, URL-form proxy credentials and the existing manual host/port/login/password fields. Preserve current APL Auto transport behavior across HTTP CONNECT, SOCKS5 and TLS-to-proxy HTTPS instead of forcing the user to select a protocol.
- **VPN LINK / KEY / CONFIG IMPORT — NEW.** Add paste/clipboard, file, QR and deep-link ingestion with deterministic scheme/config detection. Do not label arbitrary opaque text as supported until the corresponding engine can actually connect with it.
- **FIRST ADVANCED FULL-TUNNEL TARGET — VLESS + REALITY.** This is the preferred first VPN-protocol expansion because it matches the planned Arvectum VPS/VLESS+Reality infrastructure and gives Marketplace-issued configurations a native APL path. Keep VLESS/Reality details hidden by default after import.
- **SECONDARY ADVANCED TARGETS — DEMAND DRIVEN.** Evaluate WireGuard/AmneziaWG next; Shadowsocks, Trojan, VMess and Hysteria2 remain later compatibility candidates rather than reasons to turn the main UI into an Xray/sing-box control panel.
- **MTPROTO — TELEGRAM-SPECIFIC CONNECTION TYPE.** Accept manual `server + port + secret` plus standard Telegram proxy links (`tg://proxy...` / `t.me/proxy...`). Treat MTProto truthfully as a Telegram-specific proxy profile: APL may store/manage it and hand it off/open it in Telegram, but must not present MTProto as a device-wide VPN transport.
- **QR / CLIPBOARD / DEEP LINK — REQUIRED IMPORT SURFACES.** A user receiving a supported proxy/VPN/MTProto configuration should be able to scan, paste or open it in APL without retyping credentials.
- **SUBSCRIPTION / MANAGED PROFILE — FUTURE.** Support a URL-backed managed connection collection with bounded automatic refresh, explicit last-refresh/error state and safe rollback to the last known-good configuration. This is the preferred delivery mechanism for Arvectum-managed or third-party provider profiles.
- **MARKETPLACE ZERO-CONFIG DELIVERY — FUTURE.** After purchase, the issued connection should appear in APL automatically; the normal customer should not need to see or copy host/port/login/password or VLESS internals unless they explicitly request/export them.
- **QUICK ACTIONS — FUTURE UX.** Provide connect/disconnect/toggle through platform-appropriate Shortcuts, widgets or Control Center/quick settings where supported, while preserving the existing iOS Shortcuts application-routing workflow.
- **KILL SWITCH — FUTURE / CAPABILITY-GATED.** Expose only on platforms/modes where APL can guarantee fail-closed full-tunnel semantics. Do not use the label for ordinary desktop system-proxy mode unless non-APL direct traffic is actually blocked.
- **LOCAL-FIRST SECRET HANDLING — REQUIRED.** Imported credentials/keys remain in platform secure storage (Keychain/Keystore or equivalent) and must not be uploaded to Arvectum merely because the user pasted or scanned them. A managed Marketplace/subscription flow may contact the issuing backend only as explicitly required to provision/refresh that managed profile.
- **EXPORT/SHARE SAFETY — REQUIRED.** Any export/share action containing secrets must be explicit, preview what will be exposed and never leak credentials through logs, analytics, crash reports or ordinary diagnostic bundles.

### APL-CONNECT-001 staged delivery

1. **Stage A — universal importer shell:** normalize proxy text/URLs, QR, clipboard and deep-link entry; add MTProto profile detection + Telegram handoff; keep current HTTP/SOCKS/HTTPS engines unchanged.
2. **Stage B — VLESS + Reality:** select/pin the engine, implement cross-platform secure profile storage and full-tunnel connection path, then physically validate mobile and desktop behavior before claiming support.
3. **Stage C — managed subscriptions:** signed/validated remote profile refresh with last-known-good rollback, explicit provider/source identity and no silent downgrade to an insecure transport.
4. **Stage D — Marketplace zero-config:** purchase/provision/refresh integration so an Arvectum-issued connection becomes usable in one tap.
5. **Stage E — compatibility expansion:** WireGuard/AmneziaWG first, then additional protocols only when demand/partner interoperability justifies their maintenance cost.

**Anti-clone rule:** competitor breadth is input for compatibility, not the product identity. APL remains optimized for the shortest path from credentials/key/QR to a working connection; advanced routing engines, GeoIP/Geosite rules, raw JSON and protocol diagnostics stay out of the default flow.

## 7C. macOS application exclusions — APL-MAC-PERAPP — FUTURE / PRODUCT-APPROVED

**Goal:** bring real application exclusions to macOS where technically supportable: selected applications use **DIRECT** while other traffic follows the active APL proxy/VPN route, with the same understandable user model as Windows/Android.

- **DIRECT DEVELOPER ID PATH — PRIMARY CONSUMER TARGET.** Treat arbitrary consumer per-app exclusions as a separate macOS networking architecture task, not as a small extension of the current system-proxy/PacketTunnel implementation. The feasibility prototype must choose a supported Network Extension/System Extension design that can attribute flows to their originating application and selectively route them DIRECT or PROXY.
- **MAC APP STORE PATH — CAPABILITY-GATED.** Do not promise arbitrary unmanaged-consumer per-app selection in the Store build. Apple's native `NEAppRule` / per-app VPN path is treated as managed/MDM capability unless a later App Store-specific feasibility review proves a supported consumer design. Store UI must hide unsupported controls rather than emulate them inaccurately.
- **IDENTITY / HELPERS.** Application matching must survive ordinary app updates and handle helper/tool processes deliberately; matching must use stable application identity where possible rather than ephemeral PID-only rules.
- **SAFETY / RECOVERY.** A per-app implementation must preserve APL's ownership journal and rollback discipline, fail safely after crashes, sleep/wake and reboot, and never strand macOS networking or overwrite unrelated proxy/VPN state.
- **UX PARITY.** When supported, expose the same simple model used elsewhere: user picks applications to bypass the proxy, the list shows capability/state clearly, and changes apply through a controlled reconnect without surfacing low-level routing internals.

### APL-MAC-PERAPP staged delivery

1. **Stage A — feasibility / flow attribution:** on a Direct Developer ID test build, prove reliable source-application identification and a real split such as Safari **DIRECT** while another selected test application remains **PROXY** (and vice versa), including helper/tool process behavior.
2. **Stage B — recovery/security:** validate rule changes, disconnect/reconnect, forced runtime failure, sleep/wake, reboot, app update/removal, stale identity handling and exact rollback of APL-owned network state.
3. **Stage C — product UI:** add installed-application selection and exclusions UI aligned with Windows/Android, with capability-gated messaging for unsupported Store/managed contexts.
4. **Stage D — production Direct release:** sign/notarize the required app/system extension components, run physical macOS release acceptance, document uninstall/rollback, and ship only in a new Direct desktop release.
5. **Stage E — managed/MDM option:** if enterprise demand justifies it, add a separate managed `NEAppRule`/Per-App VPN configuration path. Do not conflate this with ordinary consumer App Store functionality.

**Release boundary:** this track is approved for the roadmap but is **not started** and is not part of published v0.2.16 or the current Mac App Store 0.2.17 build 3 review binary. It must not trigger a rebuild/resubmission of the Store candidate while Apple review is pending.

## 7D. International-traffic cost-aware routing — APL-TRAFFIC-001 — FUTURE / PRODUCT-APPROVED / RESEARCH

**Research trigger (2026-10-05):** Russian authorities and mobile operators are reported to be discussing possible charging for high-volume international traffic in 5G networks. Treat the reported **50 GB** threshold and the technical accounting model as provisional until an official rule, tariff methodology or operator implementation is published.

**Product objective:** make APL capable of choosing an economically efficient route without exposing routing complexity to the user. The capability must remain useful independently of any specific 5G charging rule.

- **MULTI-HOP ROUTING — NEW.** Support a provider-neutral chain such as `client -> RU ingress -> foreign exit -> destination`, with health, latency, capacity and price attributes for each hop.
- **COST-AWARE ROUTER — NEW.** Extend Smart Supplier Router so it can compare direct foreign proxy/VPN routes with composed ingress+exit routes and select by availability, quality, latency, price and policy.
- **DIRECT-RU SPLIT — RETAIN.** Russian destinations may remain DIRECT while selected foreign destinations/applications use the configured route; do not turn the whole product into an always-on full-tunnel requirement.
- **PROVIDER-OWNED INFRASTRUCTURE FIRST.** For marketplace design, prefer third-party RU ingress and foreign exit providers so APL remains software/router/marketplace rather than automatically becoming the operator of the transit infrastructure.
- **ARVECTUM-OWNED RU GATEWAY — LEGAL STOP-GATE.** Do not provision or publicly offer an Arvectum-owned Russian traffic gateway until communications/data-processing/licensing and traffic-responsibility implications are separately reviewed.
- **5G/LTE UX — CONDITIONAL.** If an enacted rule applies only to 5G, APL may show usage/context guidance and explain an OS-level LTE option where the platform permits it. Do not claim that APL can programmatically force radio mode on platforms that do not expose that capability.
- **REGULATORY INPUT, NOT EVASION.** Do not implement DPI camouflage, billing-counter manipulation, traffic misclassification or a feature marketed as tariff circumvention. Re-evaluate the route model against the exact official accounting definition before implementation.
- **MEASUREMENT BEFORE PRODUCTIZATION.** When rules become concrete, build a lab matrix across major operators: what endpoint is visible to the operator, how traffic is classified, whether roaming/IPv6/CDN/private relay paths differ, and whether RU-ingress traffic is actually accounted as domestic.
- **FAILOVER / SAFETY.** Multi-hop must degrade predictably: explicit route health, bounded reconnect, no secret leakage, deterministic rollback to the user's prior routing state, and no silent switch from a policy-constrained route to an unapproved one.

Staged delivery:
1. **Stage A — regulatory/technical research:** capture the official rule/methodology and operator implementation; determine exactly what is metered.
2. **Stage B — provider-neutral multi-hop core:** route graph, ingress/exit contracts, health/capacity/price metadata and deterministic selection.
3. **Stage C — lab validation:** real mobile-network measurements for DIRECT vs foreign exit vs RU-ingress→foreign-exit, including IPv4/IPv6 and 5G/LTE where available.
4. **Stage D — product UX:** simple route mode, usage/cost hints, diagnostics and explicit advanced details without protocol jargon in the primary flow.
5. **Stage E — marketplace composition:** supplier auction for ingress and exit capacity only after legal/commercial review and measured benefit.

**Execution boundary:** product-approved research track only. It is not added to the active execution queue and does not reactivate paused APL-NODE-001 or Arvectum Network infrastructure work.

## 8. Mobile applications

### Android — GitHub public 0.1.19 / current-main + RuStore candidate 0.1.38 (39)

- **GITHUB/GITVERSE PUBLIC BASELINE — android-v0.1.19.** This remains the latest published Android release in those channels until a separate publication task creates a later release.
- **CURRENT MAIN — 0.1.38 / versionCode 39.** PR #221 merged the combined RuStore source to main at `676a987105d8f01b8ed32db8b500b58a26e74542`.
- **PUBLIC FLAVOR — ADS ENABLED.** The public flavor includes Yandex Mobile Ads App Open integration using RuStore block `R-M-20130429-1`.
- **PRIVATE FLAVOR — AD-FREE.** A distinct private flavor/package identity is present in the same codebase and does not include the ad integration; separate private distribution remains a delivery concern, not a second divergent application.
- **NO FRIEND/FREE PROFILES IN THE PUBLIC APP.** PR #221 removed the friend/free gateway UX, `FreeGatewayClient`, free-session refresh/recovery behavior and obsolete persisted free selection from the Android public path.
- **CORE USER FEATURES RETAINED.** Manual user-supplied proxy profiles, Auto across user profiles, site exclusions, application exclusions, accepted adaptive UI fixes and VPN recovery behavior remain.
- **RUSTORE — SUBMITTED / WAITING FOR MODERATION.** Version 0.1.38 (39), package `ru.arvectum.proxylauncher`, production-signed APK SHA-256 `21519775dd098fba2c2389ced34e5e991bf3335b6a414af3561b298515f8d572`, audience 100%. Publication mode is **Manual after approval**.
- **HISTORICAL FREE-GATEWAY INFRA.** The prior RU/US friend-test gateway evidence is preserved as historical controlled-test infrastructure, but it is not part of the current public Android client path and must not be reintroduced without an explicit new product task.
- **NEXT GATE.** Wait for RuStore moderation. Any rejection remediation starts from current main; any later GitHub/GitVerse/site 0.1.38+ publication is a separate release task.

### iOS — App Store PUBLISHED: 0.1.38 build 42 (verified 2026-10-28)

- **LIVE STOREFRONT — 0.1.38 (42).** Apple public Lookup `id6816013574` confirms 0.1.38, published 2026-10-27, and developer website `https://arvectum.com/`. Previous 0.1.37 (41) is historical.
- **PUBLISHED 0.1.38 UX.** Includes selectable system/light/dark appearance; user-supplied proxy profiles, Auto/failover, site exclusions, iOS Shortcuts app automation. Apple App Store developer website and Support URL were changed to `arvectum.com` for ru/en-US as part of 0.1.38 review.
- **RСЯ `app-ads.txt` NEXT CHECK.** The canonical `https://arvectum.com/app-ads.txt` is reachable, and the Apple public developer website now correctly points to the same domain. Confirm actual Yandex RСЯ ownership verification status separately; do not mistake Apple link change for Yandex approval.
- **USER FEEDBACK P1 — iOS first connection and language clarity (2026-10-28).** A new peer review liked the minimal design and clear Connect button, but reported beginner confusion about proxy profile setup and language controls.
- **0.1.39 (43) RELEASE CANDIDATE — IN DEVELOPMENT.** Implemented optional three-page first-run guide explaining user-supplied proxy credentials and iOS VPN approval, re-openable via Settings → First Connection. Added contextual explanations for Host/Port/Type/Authentication in the profile editor, a visible Settings → App Language picker (System / Russian / English), and actual RU/EN Localizable.strings covering the main app UI, profile management, help, activity, privacy disclosure and error text. This is a separate product iteration, not yet publicly released.
- **TEST/RELEASE GATE.** Ensure RU/EN resources are packaged in application target and language selection is persisted, modal onboarding is skippable, iOS Release build + Swift tests + Xcode project/tests pass. No changes to PacketTunnel / proxy routing; no Yandex Mobile Ads SDK. GitHub CI and App Store next-version approval must be verified before calling 0.1.39 published.
- **PENDING LATER FEATURES.** Smart Exclusions (related-domain discovery), full-screen/real-device accessibility and localizations QA, wider proxy-profile input/import formats, privacy-gated ad monetization (issue #261). Don't mix Apple VPN 5.4 compliance review with this iOS onboarding update.

## 9. Currently available workstreams

1. **[Desktop release] v0.2.16 — PUBLISHED / IMMUTABLE.** Windows/Astra/RED OS/AppImage plus Developer ID-signed/notarized Apple Silicon + Intel DMGs.
2. **[Android / RuStore] 0.1.38 (39) — SUBMITTED / WAITING FOR MODERATION.** Public flavor has Yandex App Open ads and no friend/free profiles; private flavor is ad-free. RuStore publication is manual after approval.
3. **[iOS App Store] 0.1.38 (42) PUBLISHED / PUBLIC; 0.1.39 (43) ONBOARDING/LOCALIZATION CANDIDATE.** Apple public developer link is now arvectum.com. New feedback is being implemented as optional first-run guide and real RU/EN app language selection; public 0.1.38 remains unchanged.
4. **[macOS App Store] 0.2.19 build 8 — WAITING_FOR_REVIEW / MANUAL RELEASE.** Verified by owner on MacBook; public macOS Store version remains 0.2.17. Review submission received 2026-10-14; publication after Apple approval is a separate manual owner decision.
5. **[Per-app Windows enforcement] IMPLEMENTED / PHYSICAL PASS ON CURRENT MAIN.** Owner selected official signed WinDivert 2.2.2; PR #241 implementation and PR #243 installer fix are merged and physically validated. Custom WFP remains lab-only. Next gate is an explicit future Windows desktop release; published v0.2.16 is unchanged.
6. **[Windows trust / REVIEW] APL-REL-016 — READY FOR REFRESH.** Latest substantive PR #161 remains version-stale against v0.2.16; future native signing starts with a new release, never by mutating v0.2.16.
7. **[Rospatent / HUMAN] program registration package — PREPARED / WAITING FOR APPLICANT FACTS.** PR #181 tracks the checkpoint; official filing/signature remains human.
8. **[Russian Software Register / HUMAN] dossier prepared on exact v0.2.9; external filing remains on hold for real private/infrastructure/signature gates.**
9. **[Adaptive UI] APL-UI-001 — DONE / MERGED #193.** It remains the shared current UI baseline, not an active implementation task.
10. **[Product expansion / FUTURE] APL-CONNECT-001 — PRODUCT-APPROVED.** Universal connection input: ordinary proxy, VPN link/key/config, MTProto, QR/deep link, managed subscriptions and Marketplace zero-config delivery, staged so protocol complexity stays out of the default UX.
11. **[macOS per-app / FUTURE] APL-MAC-PERAPP — PRODUCT-APPROVED / NOT STARTED.** Primary target is a Direct Developer ID implementation with real source-app attribution and DIRECT/PROXY split routing; Mac App Store behavior remains capability-gated, with managed/MDM Per-App VPN treated separately.
12. **[Backlog-only] APL-NODE-001 and Arvectum Network remain intentionally absent from the primary roadmap and execution queue until explicit Owner reactivation.**
13. **[Smart Exclusions] APL-SMART-001..004 — OWNER-APPROVED / PLANNED AFTER 0.2.19 REVIEW.** WebKit dependency discovery and local graph first; dynamic Rust routing later, optional Safari extension last. Not present in build8; see section 6A.

### Repository-hygiene note

Open PRs #81/#103/#132/#157 are superseded Windows-trust preparation history; #161 is the latest substantive stale trust packet. Historical per-app recommendation PRs #68/#144 are superseded by the Owner-selected production WinDivert implementation in merged PR #241 and its physical-installer fix in merged PR #243. Historical rollback/RED OS/mobile closeout branches remain non-authoritative where later merged work exists. Backlog-only paused initiatives are intentionally omitted from this primary roadmap.

### Execution order

- Follow the canonical `.agent/current-task.yaml` for the active user-facing workflow.
- **Android / RuStore:** do not rebuild or resubmit merely because moderation is pending. On RuStore feedback, start a new remediation task from current main and the exact 0.1.38 (39) artifact/source evidence. After approval, publication remains an explicit manual release decision.
- **macOS App Store (2026-10-14):** 0.2.19 build 8 has been submitted for review, releaseType MANUAL; previous 0.2.17 is public and 0.2.18 was withdrawn. Wait for Apple, never auto-publish or change the submitted binary.
- **iOS App Store:** 0.1.38 (42) is published; 0.1.39 (43) onboarding and RU/EN localization is in development and must pass tests/review before publication.
- **APL-CONNECT-001:** product direction is approved; start with Stage A universal import/MTProto handoff when this workstream is explicitly prioritized, then VLESS+Reality as the first full-tunnel expansion.
- **APL-SMART-001..004:** planned for after macOS 0.2.19 review, not part of tested build 8.
- **APL-MAC-PERAPP:** product direction is approved but implementation is not started; first gate is a Direct Developer ID feasibility prototype proving source-app attribution plus real DIRECT/PROXY split routing. Keep the current Mac App Store build unchanged while it is under review.
- **Windows per-app:** production architecture is settled on official signed WinDivert 2.2.2 and physically accepted on current main. Do not revive the custom-WFP production path without a new Owner decision; do not publish/release the merged feature without a separate Windows release gate.
- **Next direct desktop release:** when prioritized, cut a new release from current main (never mutate v0.2.16), include the merged Windows WinDivert production path and mandatory macOS recovery fixes, rerun platform-specific physical acceptance, then publish as a new version.
- **APL-REL-016:** safe REVIEW refresh remains available when prioritized.
- **Registry/Rospatent:** prepare evidence/forms as authorized, but final external signing/submission remains HUMAN.
- Paused backlog-only initiatives must not consume engineering time until the Owner explicitly restores them to the primary roadmap.
- **Proxy Launcher Watchdog remains outside this roadmap update and must not be enabled or modified by this task.**

## 10. Platform / distribution matrix

| Platform / form | Current state | Next gate |
| --- | --- | --- |
| Windows installer | **PUBLISHED v0.2.16; current main also contains physically accepted WinDivert per-app routing** | Next explicit desktop release + physical release acceptance; Authenticode remains a separate trust track |
| Windows portable | **PUBLISHED v0.2.16; current main has later unreleased Windows routing work** | Next explicit desktop feature release; keep v0.2.16 immutable |
| Astra Linux .deb | **PUBLISHED v0.2.16 / PHYSICAL BASELINE PROVEN** | Rerun physical acceptance only for material platform/recovery or filing changes |
| RED OS .rpm | **PUBLISHED v0.2.16 / PHYSICAL BASELINE PROVEN** | Rerun physical acceptance only for material platform/recovery or filing changes |
| Linux AppImage | **PUBLISHED v0.2.16** | Maintain governed runtime/license/release parity |
| macOS .app / DMG | **PUBLISHED v0.2.16 / DEVELOPER ID + NOTARIZED** | Next direct release: mandatory recovery acceptance; APL-MAC-PERAPP may enter only after its Stage A/B feasibility and safety gates pass |
| macOS Mac App Store | **PUBLIC v0.2.17 / v0.2.19 (8) WAITING_FOR_REVIEW; MANUAL release** | Await Apple response and separate owner publication approval; Smart Exclusions in future sprint |
| Android | **GitHub/GitVerse 0.1.19 PUBLIC; current main + RuStore 0.1.38 (39) WAITING FOR MODERATION** | RuStore moderation -> explicit manual publication or targeted remediation; other channels require separate release task |
| iOS | **0.1.38 (42) PUBLISHED / PUBLIC** | **0.1.39 (43) CANDIDATE:** beginner guide, editor glossary and System/RU/EN language setting; build/test/App Review gates before release |

## Completion discipline

Do not substitute CI for physical App Control/Astra/РЕД ОС/mobile-device evidence, detached Russian release evidence for Microsoft native Windows publisher trust, or automation for human/legal decisions. Do not rewrite historical repository identities where they are part of provenance. Do not retarget immutable tags or replace published release assets in place. A documentation-only commit does not create a new product candidate. Current operational references must resolve to `arvectum2/proxy-launcher`.


- [x] APL-IOS-030-NATIVE-WAN-HANDOFF: **CLOSED / DEFERRED by owner 25.11.2026**. No WAN server available or planned; not a release blocker for current scope. Physical native WAN/handoff NOT TESTED; offline 440 Swift/12 Python and unsigned ARM64 PASS; earlier legacy smoke is not native security evidence. Reopen on user complaints or suitable controlled infrastructure. No VPS, port exposure, seamless handoff or universal no-leak claim. [Protocol](APL_IOS_030_WAN_HANDOFF_QA_2026-11-25.md).

Android aa8e520b: independent live authority death during active native VPN and bounded main-thread busy refusal PASS on API36. Final network suite 121 assertions / 13 modes, 2 seed setup assertions and independent observer 6 checks; 117 JVM/71 Python. Prior exact 103138f7 CI 15/15. New exact CI pending. Owner prioritizes Windows PR401; Android activation false, remaining emulator external TLS/DNS/default routing/other protocols, visual/linguistic and physical acceptance gates open. No release.


Live authority loss and busy admission aa8e520b: previous 103138f7 CI 15/15. Single reentrant authority lock; UI main-looper mutation refuses busy promptly without queueing, provider/background authority stays serialized. Runtime actual admitted stall main-looper refusal <1s, no profile change; not a full Activity click or general disk latency guarantee. API36 final 121/121 across 13 modes, actual independent live authority death observer 6/6 twice, IPC 7/7 and 2048 capacity PASS. 117 JVM/71 Python. Owner switches priority to Windows PR401. Android remains draft, activation false; new exact CI, actual public-network HTTPS/DNS/CA, broader routing, autonomous sticky after arbitrary external kill, locale/visual, API26 and physical/power-loss gates remain.
