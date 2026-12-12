# Lumen Desktop — Fast Track 1.0

Decision approved by the project owner. Activation is conditional on completion of Phase A; this document does not change the product, approve a release, or start the next build.

## A — Consolidate RC4

- Current integrated candidate: https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48797097846
- Finish all integrated gates, including actual Fedora Wayland Center and visual evidence. Resolve failures without weakening gates; reuse an unchanged ISO when a QA-only correction is sufficient.
- Review remaining functional gaps against the original requirements. Do not treat a green build alone as completion of Phase A. Batch outstanding essential changes in the minimum necessary candidate builds.
- Freeze new nonessential features when essential functions are implemented.

## Fast Track activation after A

Run independent physical validation, security/update qualification, release documentation and defect closure in parallel. Use a fixed candidate digest for final acceptance. Retest affected gates after changes; run complete release regression on the final artifact. Avoid repeated full image builds for diagnostic-only changes.

## Release gates

| Gate | Required evidence |
| --- | --- |
| Physical | Live boot on real hardware, GPU/driver, network, audio, input, power and suspend/resume; full installed test on a disposable or isolated disk; safe return to existing OS. |
| Installer | Complete interactive graphical install and successful first boot, including security and encryption choices. |
| Security | Secure Boot, SELinux, firewall, immutable root, LUKS2, app sandboxing, signed upgrade and rollback; combined regressions on final media. |
| Updates | Owner-approved permanent registry and trust policy, protected publishing, signing key custody, verified release digest, recovery/rollback procedure. Never use disposable QA keys as production keys. |
| Desktop | Lumen Signature/Fusion, dock, global menu where supported, search, gestures/window overview, native Center and essential management functions. |
| Compatibility | Representative Windows application and game compatibility, VM fallback, antivirus and supported vendor compatibility checks; document limitations. |
| Performance | Installed idle memory below 1 decimal GB and boot at most 15 seconds, with explicit methodology and physical measurements; no silent relaxation. |
| Release | Final ISO checksum and signature, installation and recovery documentation, known issues and reproducible evidence. |

Nonessential cosmetic enhancements may move to later releases; changes to original launch requirements require explicit owner approval. No production credentials or releases are created by this plan. Physical measurements depend on access to actual equipment.

## Phase B–E

B: physical QA. C: functional freeze and blocker fixes. D: final acceptance. E: publish 1.0 only after required evidence is accepted. B–D can overlap when safe; E is gated.

### RC4 consolidation checkpoint

Integrated RC4 nine jobs, signed QA, native Breeze theme and Center passed. Next consolidated desktop smoke job uses the existing ISO to test KRunner, overview and local compatibility infrastructure. The remaining gaps are tracked as explicit blockers, not as inferred passes: physical gestures, default/opt-in layout behavior and global menu coverage, full interactive installer, representative Windows/Wine/Proton and Windows VM execution, actual optional AV and vendor support, RAM target, permanent update channel. Do not activate Fast Track until Phase A is accepted under the preceding criteria.

- Desktop smoke R2 passed: search, overview and unprivileged libvirt session connection. Real guest boot trial in progress upon workflow trigger; does not close Windows-specific gate. RC4 physical Live guide updated; physical and final release gates remain open.

- Actual KVM transient guest passed (48847109335); Windows-specific VM still open. Next actual independent PE via Wine Flatpak on unchanged RC4. Keep scope explicit: this does not qualify Bottles integration, Proton games, or optional antivirus. RAM and variable boot target remain blockers.

- Independent Wine x64 PE execution passed (48852673883). Remaining product-specific integration and antivirus still open. Run actual sandbox boundary and paired Signature layout memory characterization in parallel; no new ISO or production changes. Do not relax original performance targets.

- Wine sandbox R2 and paired layout memory R2 passed diagnostically. Specific namespace and host-canary boundaries verified; RAM target remains unmet even before Signature. R3 measures persisted layout after QA-only shell restart to distinguish retained allocations from steady state. Physical GPU measurements remain necessary; no change to release criteria.

- Memory R3 passed layout persistence but screen locking confounded third sample; RAM target still unmet. No shell restart optimization or lock disablement. Prioritize physical accelerated graphics measurements. Optional rootless ClamAV scan trial launched on unchanged RC4; product integration and database update qualification remain open.

### Clarification: optional antivirus after operational OS

The owner reaffirmed on 2026-12-11 that antivirus is a separately installed optional application, after the operating system is operational. Keep the base ISO free of ClamAV/FreshClam, AV signatures and resident AV services. The base fail-closed scanner-absence checks remain mandatory; Secure Boot, SELinux, firewall, LUKS2, sandbox and signed updates remain independent. Optional scanner motor/database/vendor qualification is deferred to the post-install application workstream and must not block Phase A consolidation or physical OS qualification. Do not silently waive any agreed release acceptance requirements; distinguish base OS readiness from optional software compatibility claims. Do not launch another AV-only workflow now. No changes to product or trust settings.

### Base OS priority after optional AV deferral

Proceed with full graphical installation on the existing RC4 in a disposable Secure Boot VM. Use real Anaconda WebUI controls via accessibility (AT-SPI), strict target serial/size and review guards; no guessed destructive clicks. First scenario is unencrypted with explicit encryption-option readback; encrypted automated install remains previously qualified, encrypted GUI and OOBE separate. Capture first boot from target alone and review. Stop if accessibility or target evidence is ambiguous. No new AV workflows, no new ISO, no production secrets. Remaining base blockers: full installer/OOBE, product branding (installer currently Fedora Kinoite), desktop defaults/global menu, physical performance and gestures, production channel. Optional applications and commercial AV are post-install workstreams.

### R4 automation stop and next candidate desktop work

[48887528701](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48887528701) source passed; [48887528774](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48887528774) failed before first click because accessible bounds were (-1,-1,-1,-1). Four attempts did not prove a product installer defect or complete GUI path. Stop automatic R4 retriggers; workflow retained for manual diagnostics. Use [RC4-INTERACTIVE-QA.md](RC4-INTERACTIVE-QA.md) for real interactive VM tests, both unencrypted/encrypted, account setup and first boot. Gate remains open, not waived. In parallel prepare native Plasma LookAndFeel package for first-start Signature on next candidate. Explicit staging script and mock validation only, not active in the shipped RC4 or current image-build workflows. Existing panels preserved; unsupported screens or missing widgets fall back to KDE default. Integrate into a consolidated next build after source check and review, then verify actual fresh-login layout and upgrade preservation. No antivirus changes, no additional ISO build, no production channel activation.

### RC5 integration

[48889546372](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48889546372) source passed, including six native-default mock scenarios and optional AV absence. Start one RC5 engineering build from the pinned RC4 workflow, add native default staging, package presence/recognition and read-only first-login layout evidence with no manual application call, native session theme check. All nine integrated jobs retained. See RC5-ACCEPTANCE.md. Installer branding remains upstream pending a safe Live-only change; full interactive path still manual, no waiver. No AV trials or production publication. Phase A remains open.

- RC5 R1 payload build completed but a user-scope package-list check failed before Live/ISO composition. Correct global discovery and run early pinned-base preflight in R2; retain actual payload and first-login gates. No candidate release or security changes.

- RC5 R2 generated ISO and passed 8/9 integrated jobs including native first-login Signature, actual session theme and encrypted cold boots. Median installed idle ~1.435 GB, boot 12.187 s; RAM target not met. GUI launch click missed relocated warning button (actual screenshot evidence); isolate a non-destructive requalification against same ISO, not a rebuild or full GUI automation. Manual installer gate remains open. See RC5-ACCEPTANCE.md.

- RC5 integrated launcher requalification passed [48908091813](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48908091813); source [48908091887](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48908091887) passed. All nine integrated criteria evidenced across two runs, not all release gates. Run signed QA bootc and desktop smoke regressions on the existing RC5 artifact in parallel; use native default readback, not manual layout application. Physical Live guide [RC5-PHYSICAL-QA.md](RC5-PHYSICAL-QA.md) and manual installation guide ready. Phase A remains open pending remaining essential functional gaps, installer branding and interactive installation; performance and production trust remain outstanding. No rebuild, no antivirus activity, no production credentials.

- RC5 signed bootc and desktop smoke both passed [48910321141](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48910321141), [48910321184](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48910321184). Exact digest rollback and native first login confirmed. Boot 8.224 s and ~1.606 GB post-desktop idle, RAM target not met. Parallel fixed-ISO Wine PE/sandbox and actual KVM guest regressions next. No production publication or additional AV trials. Manual interactive installer/OOBE and physical tests require operator access. Phase A still open; do not infer final readiness.

- RC5 Wine sandbox and KVM guest both passed [48918974310](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48918974310), [48918974343](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48918974343). No further same-scope regression loops on unchanged candidate. Actual functional gap found in Center: backup currently informational only. Stage local encrypted Restic graphical backup, restore into newly created directory, integrity verification with no root, no Live write, no persistent password; source validation and real disposable Restic roundtrip on CI. No new ISO yet. Batch next product changes after source qualification; native Center description will be updated in the consolidated next build. No production release, no AV activity. Physical/manual install still requires operator; Phase A not closed.

- Backup real Restic 0.16.4 roundtrip passed [48925407675](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48925407675). Integrated source [48925407733](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48925407733) failed because legacy shell syntax gate treated Python as Bash. Correct packaging via Bash launcher and private Python backend without changing legacy tests or Restic operations. Add 14 staged mock control-flow cases. No new ISO until integrated source passes; actual UI and remaining product gaps still pending.

- Backup staging correction passed [48926021216](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926021216), including 14 mock flow and 12 original tests. Start RC6 integrated engineering candidate with local backup/restore, corrected non-root VM Center dispatch (qemu:///session, blocked on Live/root), native Center text, previous nine integrated gates and actual Fedora Restic roundtrip/menu-process test. All existing security gates preserved; no AV installation/test, no production keys. Installer branding, actual global-menu coverage and full manual interactive installer/OOBE remain open. Existing RC5 remains primary tested reference until RC6 evidence reviewed. No claim that menu process proves full graphical backup flow.

## Active closure plan — scope freeze

See [RELEASE-CLOSURE-1.0.md](RELEASE-CLOSURE-1.0.md) for the fixed checklist and parallel execution lanes. No new nonessential features, no automatic successive RCs, and no duplicate diagnostic-only regression loops. Begin independent operator and release preparation now; Phase A and formal Fast Track activation remain gated. RC6 R1 [48926360878](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926360878) failed due to compiler Qt 6.12.1 vs pinned runtime Qt 6.11.2, not the backup feature. Source [48926360872](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926360872) and Center prototype [48926360875](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926360875) passed. R2 pins the development package to runtime NEVRA and performs pristine-base binary execution before payload build. If exact package unavailable, stop early and resolve dependency provenance, not blindly upgrade desktop libraries. No production or AV activity.

- RC6 R2 [48926920136](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926920136) passed all nine jobs; source [48926920152](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926920152) passed. Freeze [artifact 16599847173](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926920136/artifacts/16599847173); backup actual Fedora and first login approved. One consolidated regression on exact media: signed QA, desktop/KVM combined, Wine/sandbox separate. Operator guides now target RC6. No new feature/build or AV tests; open manual and production gates in RELEASE-CLOSURE-1.0.md. Phase A is not yet formally closed.

- RC6 consolidated [48977744682](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48977744682) 3/3 PASS, all on SHA256 `507e70b95ecf91d982827a495e1a0475315fd0bdd6aa99cf369425fe82721b92`. Automated engineering round complete; stop unchanged regression loops. Manual operator checklist in Portuguese [RC6-TESTES-FINAIS-PTBR.md](RC6-TESTES-FINAIS-PTBR.md). Phase A remains open pending essential manual evidence and unresolved original requirements; final production trust and performance still gated. No new build, no AV work.
