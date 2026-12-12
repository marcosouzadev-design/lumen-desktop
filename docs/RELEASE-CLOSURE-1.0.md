# Lumen 1.0 — release closure / frozen scope

This is the active execution plan for closing Phase A and preparing final acceptance. It supersedes the sequencing of older planning notes, not the original requirements or approval gates. No new feature work or cosmetic iteration unless a documented original requirement or genuine release blocker requires it. Phase A and Fast Track approval are not asserted here.

## Current frozen engineering candidate — RC6.1 R3 (2026-12-12)

**This section supersedes earlier RC6 candidate identities and operator download links below; older observations remain historical.** Use [RC6.1 R3 physical guide in Portuguese](RC61-R3-PHYSICAL-QA-PTBR.md). Candidate artifact [16640502855](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/49028601010/artifacts/16640502855), ISO SHA256 `f9846f9a7c188a97f859ae08acc42d2c831a8d6e42d0ce742bfbcb001dc9daa5`. Integrated run 49028601010: finalize, installed-secure, gui-secure, encrypted-secure passed. Four original boot failures were report framing only; QA-only fix 0842a23, [same ISO retest 49033094048](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/49033094048) 4/4 PASS, [source 49033094037](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/49033094037) PASS. Native readback prior to manual layout, PT-BR, branding and ldconfig condition skip passed all modes; physical display and installer branding are not thereby approved. VM installed boot 10.278 s, idle 1,403,232 KiB (1.437 decimal GB, NOT MET), renderer llvmpipe. Start physical Live with native screen then HDMI; no new build or unchanged virtual loops. Keep RAM target, full interactive installer, compatibility, production trust and owner release acceptance open. Prior RC6 remains historical fallback. Phase A and Release 1.0 still not declared passed.

## Single candidate and decision rules

- RC6 R2 [48926920136](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926920136) passed all nine integrated jobs; [frozen engineering artifact 16599847173](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926920136/artifacts/16599847173). All original ISO verification gates passed. RC5 is the fallback reference, not the active candidate. No automatic RC7; no new build without an identified blocker.
- Fix product blockers in one grouped change set where possible. QA-only failures: fix the harness, retest affected gate against the same exact ISO. Source-only checks first; verify compiled binaries on pristine runtime before expensive build. No parallel duplicate builds, no repeat of unchanged successful diagnostic scopes.
- Begin independent final-preparation work now, without declaring Phase A passed or waiving final approval. Operator should use the exact frozen RC6 Live/VM artifact for the current manual evidence; repeat affected gates if the final release artifact changes.
- Functional changes after freeze require an identified blocker, affected-gate list and rationale. Cosmetic additions, new extras and optional AV installation go to post-1.0 backlog; original AV deferral remains unchanged. Do not defer an original release requirement without explicit owner agreement. Upstream installer branding is a known open item; cosmetic-only treatment requires owner agreement if part of the approved visual scope.
- No promotion, production secret or registry publication without owner approval and independent verification. Never weaken Secure Boot, SELinux, LUKS2, firewall, sandbox or signature policy to pass tests.

## Fixed release checklist (one source of truth)

| Gate | State and evidence | Next action / owner |
| --- | --- | --- |
| RC6 integrated build | PASS: RC6 R2 all nine gates, Qt matched and pristine runtime passed | Closed for this exact engineering artifact |
| Backup and VM Center dispatch | RC6 installed real Restic 0.19.1 roundtrip, wrong password, restore preservation and menu process passed; VM source dispatch passed | Operator: complete UI flow and verify session connection |
| Full interactive installer and OOBE | RC6 launcher/cancel passed, disk unchanged; automated install and two LUKS2 boots passed; full UI not tested | Operator: fresh isolated VM unencrypted + encrypted, first boot and account setup; no production disk |
| Desktop essential functions | RC6 consolidated regression PASS: native Signature, Center, KRunner, overview and KVM | Operator: global menu in supported apps, gestures, essential settings, backup and VM UI |
| Compatibility | RC6 Wine independent PE and sandbox, KVM transient guest PASS | Operator: representative Windows apps/games and Windows guest using licensed media; record unsupported apps |
| Security | RC6 private signed four boots, negative signature tests and exact rollback PASS; integrated Secure Boot, SELinux, firewall, immutable root and LUKS2 passed | Production-channel and combined signed/encrypted, interruption, rotation and recovery gates remain open per production plan |
| Physical performance | RC6 VM 8.185–11.698 s; idle 1,404,388–1,575,532 KiB (~1.438–1.613 decimal GB); RAM target not met | operator: real hardware GPU, Wi-Fi, audio, input/power/suspend, installed boot <=15 s and idle <1 decimal GB; diagnose measured blockers, no arbitrary service disablement |
| Permanent updates | private QA approved; production not configured | owner: permanent registry identity and protected signing custody; CI/owner: verify release digest, trust, rotation/recovery |
| Final release | no production approval | final signed ISO and checksum, docs, known issues, full required evidence, owner acceptance |

## Execution lanes in parallel

1. CI: RC6 integrated 9/9 and consolidated regression 3/3 PASS. All three jobs verified the same ISO SHA256. Stop unchanged engineering regression loops; no new workflow or build until a specific blocker or production qualification requires it. Remaining production/encrypted signed-update and physical/manual gates are not implied by this regression.
2. Operator: start safe physical Live and manual VM checks using guides. No installation on existing Windows SSDs. Real installed final checks depend on spare isolated storage or VM; physical performance requires physical installed system.
3. Release readiness: record exact candidate checksum, support limits, installation/recovery instructions, and prepare production trust decisions. No signing keys in source or QA reuse.

## Definition of done

Phase A: integrated candidate passes, essential implementation gaps resolved and required interactive installation/first login verified, with remaining release-only evidence clearly tracked. Fast Track activation follows the agreed Phase A approval; preparatory parallel lanes may start now. Release 1.0: all original release gates accepted against exact final artifact, with explicit owner approval for any change of scope. The goal is to remove work from the critical path, not hide unresolved gates.

## Operator evidence collection — current candidate

Use [RC6 physical Live guide](RC6-PHYSICAL-QA.md) and [RC6 interactive installation guide](RC6-INTERACTIVE-QA.md). Report manual results together, not after each click. Keep Windows disks intact. Owner must approve permanent registry and signing custody separately; no private keys in chat. The final release remains gated by physical RAM/boot, interactive install, application coverage, agreed branding scope and production trust. CI success does not close these. Do not claim Phase A passed before manual evidence.

## Frozen candidate identity and operator handoff

ISO SHA256: `507e70b95ecf91d982827a495e1a0475315fd0bdd6aa99cf369425fe82721b92`. [Consolidated regression 48977744682](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48977744682) passed on this exact artifact. [Single Portuguese operator checklist](RC6-TESTES-FINAIS-PTBR.md) collects all remaining manual results in one report. Production registry and key custody require owner decisions; the current artifact is engineering-only, not signed for production. Phase A remains open. Artifact retention is finite; preserve a verified local copy before expiration. No feature additions or automated reruns initiated.

- First physical Live entry observed; dual-monitor stock panel, English Fedora welcome and transient external-display static reported. See RC6-ACCEPTANCE.md for observed evidence and source hypothesis. Hardware, branding/localization and multi-display behavior remain open; await diagnostics before fixing drivers or changing candidate. No new build.

- Physical Live diagnostics received: UEFI/Secure Boot, SELinux, firewall, Intel acceleration and Wi-Fi verified; GTX 1050 nouveau bound but display/offload not fully qualified. Live 108.343 s total (50.754 s kernel+initrd+userspace), median RAM 1,763,188 KiB (~1.806 GB). Do not treat Live as installed benchmark; remaining startup and multi-display/locale/theme investigation requires targeted readback and single-screen comparison. No new build or driver changes. See RC6-ACCEPTANCE.md.

- Second physical Live report: operator confirms Bluetooth/audio; dual display recognized, Fusion settings present but layout/wallpaper incomplete, locale C.UTF-8. Boot critical chain ldconfig 27.245 s of 45.264 s userspace; investigate build-side cache/update markers using upstream Fedora issue 2348669, preserve normal service conditions. Graphics static remains unresolved, no driver/security changes. Single-screen fresh boot comparison pending. No new build; group corrective changes after evidence.

- Live ldconfig vendor conditions and post-boot cache/marker timestamps recorded; Fedora build-side correction path identified. Inspect pristine image before applying; retain real maintenance paths and vendor unit. No additional ldconfig commands needed from operator. Fresh single-display boot remains next comparison; no rebuild yet.

- Fresh single-display Live boot still lacks expected Signature; multi-screen alone is not root cause. Total 89.044 s, userspace 44.582 s, only 0.682 s faster in userspace. Prior Live test applied layout before readback, so automatic Live first appearance was not actually gated. Inspect frozen ISO offline for cache, locale and preseeded panel config; no build, no guest execution. Await video and inspection evidence before consolidated corrective build.

- Videos correct initial single-display interpretation: native top panel/dock present, wallpaper/English/branding incomplete. Frozen inspection 49006996152 PASS: cache exists, both update markers absent, locale.conf absent, 572 pt_BR message catalogs. Stage source-only multi-display primary panel pair and first-start Aurora wallpaper, retain existing user config, add native readback gate before any manual layout application. Fast source tests pending. No new ISO; finish remaining locale/cache/branding work before consolidated correction. HDMI transient noise remains unconfirmed; no driver changes.

- RC6.1 single corrective build prepared: native layout/wallpaper, PT-BR locale, display branding and Plymouth watermark assets, audited Live offline cache/stamps; mandatory native first appearance/cache-skip and actual locale gate before opt-in script. Existing security/install/backup tests retained. Actual installer/splash branding, physical dual-monitor/hotplug, HDMI noise and installed RAM/boot remain pending. RC6 fallback unchanged; no production release or AV work.

- RC6.1 R1 source/build SUCCESS, finalization failed at offline hwdb write (ENOSYS); no final ISO. R2 reuses raw 16636805276 from 49013396894, private procfs/PID/mount/network namespace for matching guest tools, retains every required maintenance and security gate. No build job in R2, no skipped failure; runtime pending. See RC6-ACCEPTANCE.md.
