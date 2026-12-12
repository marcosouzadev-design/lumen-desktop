# Lumen 1.0 — release closure / frozen scope

This is the active execution plan for closing Phase A and preparing final acceptance. It supersedes the sequencing of older planning notes, not the original requirements or approval gates. No new feature work or cosmetic iteration unless a documented original requirement or genuine release blocker requires it. Phase A and Fast Track approval are not asserted here.

## Single candidate and decision rules

- RC5 remains the verified engineering reference. RC6 R1 failed before ISO composition. RC6 R2 is the sole current build; once its finalized checksum and integrated results are verified, freeze that artifact for operator QA and final regression. No calendar promise and no automatic RC7.
- Fix product blockers in one grouped change set where possible. QA-only failures: fix the harness, retest affected gate against the same exact ISO. Source-only checks first; verify compiled binaries on pristine runtime before expensive build. No parallel duplicate builds, no repeat of unchanged successful diagnostic scopes.
- Begin independent final-preparation work now, without declaring Phase A passed or waiving final approval. Operator can already use RC5 Live/VM to learn the flow and identify hardware issues; repeat required tests on final candidate.
- Functional changes after freeze require an identified blocker, affected-gate list and rationale. Cosmetic additions, new extras and optional AV installation go to post-1.0 backlog; original AV deferral remains unchanged. Do not defer an original release requirement without explicit owner agreement. Upstream installer branding is a known open item; cosmetic-only treatment requires owner agreement if part of the approved visual scope.
- No promotion, production secret or registry publication without owner approval and independent verification. Never weaken Secure Boot, SELinux, LUKS2, firewall, sandbox or signature policy to pass tests.

## Fixed release checklist (one source of truth)

| Gate | State and evidence | Next action / owner |
| --- | --- | --- |
| RC6 integrated build | R1 fail: Qt build/runtime mismatch; RC5 all nine integrated criteria passed across two runs | CI: exact Qt devel match + pristine-runtime self-test; RC6 R2 all nine gates |
| Backup and VM Center dispatch | source/mock and real Ubuntu Restic tests passed; RC6 payload backup presence passed; installed Fedora verification pending | CI: RC6 installed Restic roundtrip/menu process; operator: complete UI flow |
| Full interactive installer and OOBE | RC5 launcher/cancel passed, disk unchanged; automated install and LUKS2 passed; full UI not tested | Operator: fresh isolated VM unencrypted + encrypted, first boot and account setup; no production disk |
| Desktop essential functions | RC5 first-login Signature, Center, KRunner, overview passed | CI: final regression; operator: global menu in supported apps, gestures, essential settings, backup and VM UI |
| Compatibility | RC5 Wine independent PE and sandbox, KVM transient guest passed | final regression plus operator representative Windows apps/games and Windows guest using licensed media; record unsupported apps |
| Security | RC5 signed four boots, negative signature tests, rollback, Secure Boot, SELinux, firewall, immutable root and LUKS2 passed | final candidate consolidated regression; signed/encrypted and user data/rollback cases per production plan |
| Physical performance | RC5 VM 8.224–12.187 s; idle 1.435–1.606 decimal GB; RAM target not met | operator: real hardware GPU, Wi-Fi, audio, input/power/suspend, installed boot <=15 s and idle <1 decimal GB; diagnose measured blockers, no arbitrary service disablement |
| Permanent updates | private QA approved; production not configured | owner: permanent registry identity and protected signing custody; CI/owner: verify release digest, trust, rotation/recovery |
| Final release | no production approval | final signed ISO and checksum, docs, known issues, full required evidence, owner acceptance |

## Execution lanes in parallel

1. CI: current RC6 R2, then only consolidated final-candidate regressions after candidate checksum is fixed. Use passing exact-artifact evidence where scopes match; final release suite remains mandatory.
2. Operator: start safe physical Live and manual VM checks using guides. No installation on existing Windows SSDs. Real installed final checks depend on spare isolated storage or VM; physical performance requires physical installed system.
3. Release readiness: record exact candidate checksum, support limits, installation/recovery instructions, and prepare production trust decisions. No signing keys in source or QA reuse.

## Definition of done

Phase A: integrated candidate passes, essential implementation gaps resolved and required interactive installation/first login verified, with remaining release-only evidence clearly tracked. Fast Track activation follows the agreed Phase A approval; preparatory parallel lanes may start now. Release 1.0: all original release gates accepted against exact final artifact, with explicit owner approval for any change of scope. The goal is to remove work from the critical path, not hide unresolved gates.
