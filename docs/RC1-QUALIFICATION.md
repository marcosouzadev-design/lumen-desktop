# RC1 qualification ledger — 2026-12-10

## Signed update gate — private QA passed

- Source commit: 863e81c6d34d8f22da95d9a01a4a21927e3ae6ac.
- OCI signature/TLS policy: [48607568118](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48607568118), seven cases passed.
- Installed bootc: [48610457704](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48610457704), four cold boots passed.
- Initial unsigned switch and unsigned upgrade rejected; signed switch and upgrade succeeded; rollback restored the exact A digest; /var data persisted.
- Original Beta 6 ISO unchanged; Secure Boot, enforcing SELinux, firewall and immutable root checks retained.
- Scope: disposable private registry, temporary trust keys and test-only modifications to installed VM. No production registry, production signing keys, shipped trust policy, or encrypted signed-update combination qualified yet.

## Open release gates

| Gate | Scope |
|---|---|
| Graphical installer | Normal launch, cancellation, authorization, visual review, then interactive partitioning and installed login; protect existing disks |
| Performance | Measure installed Beta 6 idle RAM and boot time; target below 1 GB and at most 15 s remains a target |
| Production updates | Key custody, trusted channel integration, verified RC payload and signed release/rollback on installed product |
| UX | Lumen Signature/Fusion, Center, Windows compatibility, optional antivirus setup |
| Final | Integrated RC ISO, complete regression and physical hardware tests |

The new GUI launch workflow uses the unchanged ISO and a disposable blank disk, with no debug shell and no installation click. It does not qualify the full interactive install. The Beta 6 idle workflow reuses the existing PSS profiler and does not equate diagnostic completion with a target pass.

## Beta 6 performance baseline and GUI R2 — 2026-12-10

- [48618255861](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48618255861): kernel 0.809 s, initrd 1.501 s, userspace 8.032 s, total 10.343 s (excludes firmware and time to interactive desktop); idle median 1,735,300 KiB, RAM target not met. Real Signature layout readback passed. llvmpipe software OpenGL; plasmashell PSS ~692 MB in KiB units (691,968 KiB). The new software Qt Quick experiment modifies only the disposable QA disk and must pass the existing layout and security assertions; no product change authorized by a diagnostic result alone.
- [48618344541](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48618344541): warning shown and cancellation passed; second dialog shown, launch exited without WebUI evidence. Screenshot 05 shows Yes already focused at 762,426 on 1280x800. R3 uses explicit QMP tablet click, verifies resolution and records exit status. Full interactive installation and visual review still open.

## Software scene graph R1 and GUI R3

- [48624595879](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48624595879): Qt Quick software backend verified on shell; idle median 1,471,000 KiB (-264,300 KiB, -15.23%), shell PSS 422,684 KiB, boot 11.990 s, Signature runtime passed. Decimal GB target not met. Software rendering is still a VM-only trial; no product default change. R2 tests allocator arenas and llvmpipe thread limits, only in the same disposable configuration; effect unknown.
- [48624596410](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48624596410): confirmation click passed; actual Anaconda parser rejected ambiguous --webui. R4 tests the upstream local liveinst flow, preserving the existing payload-only Kickstart and preventing the upstream permissive SELinux transition. No remote mode, no unattended partitioning. This patch is trial-only pending real backend and visual evidence; future build must integrate and requalify.

## Allocator R2 and GUI R4

- [48628391574](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48628391574): 1,458,944 KiB idle, 14.941 s boot; only 12,056 KiB better than R1. Do not ship allocator/thread limits based on this result. R1 remains the more promising diagnostic configuration, not a production default.
- [48628391737](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48628391737): R4 blocked before patch by sudo requiring authentication; installed Anaconda 45.30-1.fc45 and webui 90-1.fc45. R5 prepares a private derivative on the runner, preserving original kernel/initrd, SELinux labels and protected stores, with no guest sudo policy changes or debug shell. Full interactive installation remains unqualified.

## GUI R5 path discovery

- [48632585489](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48632585489): source and original ISO checksum passed. Extraction succeeded; strict candidate count rejected both usr/bin/liveinst and usr/sbin/liveinst before any launcher changes. R6 resolves canonical paths, deduplicates directory/file aliases, handles identical distinct names including hardlinks with atomic replacement, rejects divergent executables or paths escaping extracted usr, and adds regression tests before ISO download. No guest runtime or full installer approval yet.

## R6 graphical launch approved; integrated engineering build

- [48634734158](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48634734158): all eight path regression cases and integrated source validation passed.
- [48634734232](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48634734232): exact R6 launcher corrected in derived Live filesystem; usr/sbin alias resolved to usr/bin. Both labels bin_t, protected store hashes equal before/after/compressed. Secure Boot, cancellation, authorized native local backend, SELinux enforcing, firewall, loopback port 80 and untouched target verified. Screenshot 08-webui-late.png visibly shows Fedora Kinoite welcome page. No interactive installation or final Lumen branding approval.
- RC1 engineering build combines source-maintenance graphical timer, existing Beta6 features, and R6 Live patch in the finalization pass, without a second ISO repack. Automatic jobs: four firmware modes, unencrypted installed session/idle/maintenance, two late-unlock encrypted boots (product timer, no trial override), and shipped graphical launch. The R1 software-rendering and R2 allocator settings remain trial-only; do not ship them globally. Build artifacts are explicitly engineering-only. Production trust/channel, interactive install and full hardware/UX gates remain open.

## Integrated RC1 engineering ISO — QA passed 2026-12-10

- [Build 48645400658](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48645400658), commit e9daf3462ae4c0a86243ac64f883c837db812228: all nine jobs succeeded (build, finalize, four firmware boots, graphical launch, installed session, encrypted installed boots). [ISO artifact 16461768938](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48645400658/artifacts/16461768938), ZIP 4,000,448,901 bytes; archive contains SHA256SUMS. Engineering only, artifact retention 14 days.
- [GUI evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48645400658/artifacts/16461874425): shipped R6 launcher, cancellation, local backend, enforcing SELinux, unchanged target. Full interactive partitioning and installation not tested by GUI job.
- [Installed evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48645400658/artifacts/16463822181): Signature and optional AV runtime pass, shipped maintenance starts 60.358 s after graphical target. Boot 15.065 s (systemd measurement only), idle median 1,727,696 KiB (1.648 GiB), decimal 1 GB target not met. Both performance targets remain open; do not misread job success as target approval.
- [Encrypted evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48645400658/artifacts/16464452802): two delayed LUKS2 cold boots, maintenance starts 60.029 s and 60.228 s after graphical target without trial override. Secure Boot and installed security gates passed.
- Next test reuses exact integrated ISO from run 48645400658 with existing four-boot signed bootc qualification; no new image build. Temporary private trust keys only, no production registry/channel or encryption combination approval. Physical testing should use Live only first, with backup and no installer/partition changes until appropriate isolated target is available.

## Integrated RC1 signed bootc approved and next source refinement

- [48668606369](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48668606369) passed publisher preflight and four cold boots on exact integrated RC1. Original 6f60e1cc6691, A 6dc8ea8e7e22, B f77c32f127f6, rollback A 6dc8ea8e7e22. Both unsigned attempts rejected, signed switch and upgrade accepted; enforcing SELinux, firewall, read-only root, persistent data and ISO checksum retained. [Evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48668606369/artifacts/16468454567). Disposable trust only.
- Next source refinement expands Lumen Center with explicit read-only diagnostics for networking, time, users, printers, storage, RAM and failed units, keeping existing native tools, partition guard and no direct privilege escalation. Source mocks must pass; visual and physical QA still open. No new ISO built for this source-only round.
- Production trust prerequisites documented in PRODUCTION-UPDATES.md; no production keys or registry configured.

## RC2 source refinement — appearance and scan separation

- [48684673901](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48684673901) passed 13 Center scenarios and existing integrated source tests.
- Added two original Lumen Aurora SVG wallpaper sources (petrol/dark and light), opt-in native Plasma wallpaper application through a Center entry, and six mocked application cases. Existing user layout and Fusion defaults remain unchanged. Visual/runtime review pending.
- Compatibility Center separates scan-only (lumen-scan; propagates scanner exit status) from explicit compatibility dispatch (confirmation + lumen-compat). No automatic execution or added permissions. Nine mocked cases including scanner failures; runtime QA pending. No ISO rebuilt in this round.

## RC2 integrated engineering candidate

- [48685231448](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48685231448): Center 13, compatibility 9, appearance 6 mocked scenarios passed, along with integrated source checks. No real appearance claim yet.
- RC2 build reuses the qualified RC1 build structure and pinned base/builder references, includes the Center and appearance/compatibility source changes, checks the native wallpaper tool in the payload and adds real installed Plasma wallpaper readback in a disposable QA user (only decision dialogs mocked). Four firmware modes, GUI launch, installed performance, and encrypted maintenance regressions remain active. No production trust changes or final branding claim. Engineering artifacts only.

## RC2 build R1 path regression

- [48686116917](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48686116917) stopped during onboarding source validation before container build. The test compared an absolute path returned by the shipped appearance helper to a relative expected path because the build passed lumen-build, while fast validation passed an absolute temporary directory. R2 canonicalizes the overlay root, requires an absolute exact expected path and the same existing file, and exercises both invocation forms in fast and build gates. No runtime result or RC2 ISO exists from R1. RC1 remains unchanged.

## RC2 R2 integrated engineering QA passed

- [48686712758](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48686712758): nine jobs passed. [ISO](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48686712758/artifacts/16476657401), archive 4,000,448,901 bytes. Engineering only. [Installed evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48686712758/artifacts/16478985115): actual Plasma light/dark wallpaper readback, Signature layout, and maintenance passed. Boot 12.250 s (systemd measurement), idle median 1,584,088 KiB, 8.31% lower than RC1's 1,727,696 KiB; decimal 1 GB target still not met. Different runs are not controlled attribution of improvement.
- [Encrypted evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48686712758/artifacts/16478566359): two delayed unlock boots passed; maintenance after graphical target. [GUI evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48686712758/artifacts/16477948792): local launcher/cancellation/security/unchanged target passed; interactive install still unqualified.
- RC3 source prototype: native Qt Widgets Center, 23 actions, category navigation, accent-insensitive search, closed backend action vocabulary and unchanged confirmations. Offscreen build/test on Ubuntu only; not packaged or deployed in Fedora yet. RC2 manifest has Qt6 base/gui libraries; no Python Qt binding observed. Next image must compile against matching Fedora packages and qualify actual GUI. No changes to current ISO. Repeat private signed bootc on RC2 in parallel.

## RC2 signed qualification and RC3 native Center integration

- [48695479640](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48695479640) passed four cold boots on integrated RC2; original 25c39d80a270, signed A 98d4e505f4b3, B b9c0cd14a3c1, rollback exact A. Both unsigned attempts rejected; firewall, SELinux enforcing, root read-only and original ISO checksum passed. [Evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48695479640/artifacts/16480821610). Private temporary trust only.
- [48695536892](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48695536892) native Qt6 prototype compiled on Ubuntu; parity of 23 actions, categories, accent-insensitive search and simulated safe click passed. Not proof of Fedora ABI or real Wayland rendering.
- RC3 integrates the native Center through the existing desktop ID, keeps the legacy menu and fixed action backend, compiles with the pinned Fedora base in a disposable container, and copies only the executable into the image. Payload offscreen test and installed Wayland window exposure plus real read-only memory action are required. Existing RC2 appearance, firmware, GUI and LUKS2 gates remain. No new permanent service or production trust configuration. Interactive full install and visual review remain open.

## RC3 integrated R1 — eight of nine jobs passed; Center runtime gate open

- [48761251474](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48761251474) and [48761251514](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48761251514) passed. [48761251478](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48761251478): build and finalize passed; four firmware boots, graphical installer launch and encrypted installation passed. [Engineering ISO](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48761251478/artifacts/16515658989) 4,000,448,901-byte ZIP, checksum unchanged. Not fully qualified.
- [Installed job 149941720174](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48761251478/job/149941720174): actual installed session and Signature readback passed, both wallpapers passed, systemd boot 9.088 s, idle median 1,592,992 KiB (decimal 1 GB target not met). Center assertion at center.py line 17 failed; captured stdout/stderr blank, return code not logged. Fedora compile and offscreen payload test passed. No conclusion yet on whether window exposure failed or Qt redirected qInfo to journald.
- R2 reuses the exact RC3 ISO, changes only QA capture (QT_FORCE_STDERR_LOGGING=1, default.info enabled, explicit return code/stdout/stderr and conditional diagnostic commands). Retains strict real Wayland marker, zero return code, backend and all existing installed gates. No product or security modifications, no ISO rebuild. No production release approval.

## RC3 R2 installed qualification passed

- [48778369011](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48778369011) fast source passed (21 Center backend cases). [48778369083](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48778369083) installed R2 passed on exact original RC3 ISO. Qt forced stderr capture produced return code 0, native UI and exposed Wayland window markers, real memory backend marker, both wallpapers and maintenance passed. [Evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48778369083/artifacts/16520108485). Original ISO checksum unchanged. The R1 failure was resolved by QA capture changes, without changing the product binary; this supports the logging hypothesis but does not directly prove the prior journal destination.
- Systemd boot 9.168 s, idle median 1,585,332 KiB (1.512 GiB), decimal 1 GB target not met. Combined R1 eight successful jobs and R2 installed success qualify nine integrated engineering gates across two runs; not production or physical approval. Original workflow status remains failure.
- Repeat signed bootc qualification using RC3 original artifact (48761251478), private temporary trust only. Add optional read-only Live hardware triage source and physical test guide, not bundled in existing ISO. No image rebuild or production credentials.

## RC3 signed qualification passed; RC4 Center visual refinement

- [48780958863](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48780958863) source validation passed, including shell syntax of physical diagnostic (not a physical execution). [48780958860](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48780958860) passed four cold boots on exact RC3: original 13d0e1b0a523, A 7f89ef883bbc, B 1749217a00c4, rollback exact A. Two unsigned images rejected, signed switch/upgrade and rollback succeeded, SELinux enforcing, firewalld, read-only root and original checksum passed. [Evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48780958860/artifacts/16523103129). Private QA trust only.
- RC4 Center source: category icons, palette-aware card/navigation styling, heading, global search across categories (within Center, not system-wide), Ctrl+F and Escape, accessibility labels, compact preview. Existing 23 closed action IDs and confirmations retained. CI exports three actual offscreen renders of the Qt prototype for review, not screenshots from a Fedora desktop. No ISO rebuild or production trust change. Real installed visual QA remains required.

## RC4 integrated candidate preparation

- [48791922316](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48791922316) Qt prototype and [48791922308](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48791922308) source gates passed. [Three actual offscreen previews](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48791922316/artifacts/16526500937) reviewed: overview and global search working, security cards expanded vertically, compact result occupied half width, singular count was plural; Ubuntu lacked KDE icon theme. RC4 adds a trailing expanding spacer, maximum vertical card size policy, full-width single result and singular label. Theme remains native, no hard-coded system-wide overrides.
- RC4 build reuses qualified RC3 infrastructure and all firmware, encrypted, graphical launch, installed appearance and Center checks, including forced Qt stderr capture. New opt-in QA window grab in actual installed Wayland, bounded PNG via serial with SHA-256 verification; export only the application's own test window. Include read-only Live diagnostic command in RC4 overlay (not yet physically validated). No production signing or full interactive installation changes. RC3 ISO unchanged.

## RC4 integrated QA passed; Phase A still open

- [48797097846](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48797097846): nine integrated jobs passed. [ISO](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48797097846/artifacts/16539660014), archive 4,000,448,901 bytes. [Installed evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48797097846/artifacts/16539258225): Wayland window and memory backend passed, preview 1000x660 SHA-256 767526e8c8b078f380c035360cc57de279fc4752e111d8bd1864484357bc7fcb. Signature, wallpapers and maintenance passed. Boot 14.868 s systemd; idle median 1,599,772 KiB, decimal RAM target not met. [Encrypted evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48797097846/artifacts/16538154980): two delayed unlock cold boots passed.
- Preview reviewed: improved card spacing, but Qt reported Fusion and hicolor in minimal QA runuser environment. Manifest includes plasma-integration, plasma-breeze-qt6 and breeze-icon-theme. Repeat on exact RC4 with allowlisted real session presentation variables, strict Breeze style/icon gate and preview. QA-only trial; no product change. Failure requires investigation, not relaxed gates.
- Repeat signed bootc on RC4 unchanged ISO in parallel. Phase A not closed: desktop search/overview/gestures, full installer and Windows/AV/VM compatibility evidence, performance and other essential gaps remain. Fast Track activation conditional per FAST-TRACK-1.0.md.

## RC4 signed and native theme QA passed

- [48820169322](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48820169322) source passed. [48820169323](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48820169323) four signed bootc cold boots, two unsigned rejections, switch/upgrade/exact rollback passed: original 54b0e4428fab, A 45d86ea5ae6a, B badef45cf84f, restored A. [Evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48820169323/artifacts/16544704293). Private trust only.
- [48820169309](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48820169309) native KDE presentation environment, Breeze style/icons, real Wayland window and backend passed. [Preview/evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48820169309/artifacts/16542727754), SHA256 ed0cbd6780bf9530c986a31bbf6fb4a2f2a2c40a008b07b1ee6fb66f579f0a68. Visual review: native icons present, one Qt invalid SVG path warning remains to identify; no fatal error. Boot 12.625 s; idle 1,579,244 KiB, RAM target not met. Original ISO unchanged.
- Consolidated desktop smoke trial on same RC4: KRunner query through native D-Bus, overview activation/deactivation through actual KWin shortcut with active effect readback and QMP screenshots, read-only local libvirt session connection and Flatpak/tool inventory. Search results require visual review; no physical touchpad gesture, Windows execution, third-party AV, full interactive install or release approval claimed. No product changes. Phase A still open.

## RC4 consolidated desktop smoke R1 — partial approval

- [48830295114](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48830295114) source passed. [48830295183](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48830295183) installed smoke failed only at virsh qemu:///session, error: Cannot create user runtime directory '/run/user/1000/libvirt': Permission denied. Root cause not established. KRunner native query, KWin overview active/inactive readback, Flatpak 1.18.6 inventory and Center passed. [Evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48830295183/artifacts/16547922443) screenshots reviewed: search shows Lumen Center result, overview shows desktop and Welcome window, dark top panel and centered dock visible in search shot. Layout opt-in was applied by QA; not evidence of first-login defaults or touch gestures.
- R2 retains original ISO, all existing gates, and adds actual unprivileged user-manager transient virsh invocation, runtime ownership/SELinux labels and AVC diagnostics. No chmod/chown, root/system libvirt fallback, SELinux change or service enabling. User session connection required; no VM boot implied. Boot 10.468 s, memory 1,758,916 KiB measured after desktop effects/search workload (not directly comparable to previous idle baseline). Phase A remains open.

## RC4 desktop smoke R2 passed

- [48834394195](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48834394195) source and [48834394092](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48834394092) desktop smoke passed. R1 runuser context was initrc_t; user-manager invocation runs in unconfined_t, same user, qemu:///session query succeeds. No SELinux/perms changes; original checksum unchanged. [Evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48834394092/artifacts/16552975577). KRunner, overview, Flatpak/tool inventory, real user libvirt connection, Breeze and Center passed. Boot 14.850 s; memory 1,747,672 KiB after desktop workload, not a clean baseline or RAM target pass.
- Next QA-only trial boots an original tiny serial-marker guest through a transient libvirt session domain with a single read-only synthetic disk, no network, 128 MiB, no persistence; verifies real guest code execution, domain state and cleanup. Select KVM only if device accessible, otherwise explicitly report QEMU emulation. No Windows guest, UEFI/TPM guest, actual Wine/Proton or AV approval implied. No new ISO build. Update physical guide for RC4 bundled command.

## RC4 actual transient guest boot passed

- [48846987144](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48846987144) source and [48847109335](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48847109335) actual transient guest boot passed. Unprivileged libvirt, domain type KVM, real serial marker, running state, cleanup and original disk/ISO integrity confirmed. [Evidence](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48847109335/artifacts/16556694330). Boot 15.184 s (above 15 s target), idle 1,587,040 KiB (RAM target not met). No Windows guest claim.
- Next: compile a harmless independent 64-bit Windows PE with MinGW on host, inject digest-checked fixture into disposable installed RC4, install versioned Wine Flatpak as QA user through normal Flathub trust, record immutable installed ref/commit, run PE in private app prefix without network or broad filesystem access, require exact marker and exit 42. Outbound NAT only for disposable installed test (no forwarded ports), no new product image, no actual Bottles/Proton or Windows VM qualification. Wine Flatpak is an independent engine trial, not the current product association path. Flathub availability/version/permissions and Wine initialization are possible blockers.
