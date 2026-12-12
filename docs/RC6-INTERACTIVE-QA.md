# RC6 manual interactive qualification — isolated VM only

Engineering ISO: [RC6 artifact 16599847173](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926920136/artifacts/16599847173). Extract ZIP and check ISO SHA256 against SHA256SUMS. On Windows PowerShell use Get-FileHash -Algorithm SHA256 -LiteralPath with the actual extracted ISO path.

Do not install onto the existing Windows NVMe/SATA drive. Create a new VM with UEFI, Secure Boot using a Linux-compatible Microsoft UEFI CA trust template if supported, 4 virtual CPUs, 6 GiB RAM, a new empty virtual disk of at least 40 GiB, and the ISO as virtual optical media. No physical disk passthrough, shared host folders or other virtual disks. Keep network disconnected initially. If Secure Boot is not supported by the selected VM, record that limitation rather than disabling it silently. These are QA VM resource allocations, not final product minimum requirements.

## Run 1: graphical install without encryption

1. Boot Live. Open the shipped installer; cancel the initial warning once, reopen and confirm.
2. Capture welcome/language (Portuguese Brazil if testing localization; record chosen keyboard).
3. Confirm the ONLY destination is the newly created empty virtual disk. Stop immediately if anything else appears. Select entire disk ONLY in that disposable VM.
4. Inspect storage and encryption options. Leave encryption unchecked in run 1. Capture the review before clicking the installation button; ensure the selected target is the disposable disk.
5. Wait for actual success screen; capture it. Shut down via the UI, detach ISO, boot from the virtual disk only.
6. Complete initial user setup, if offered, with temporary QA credentials; never include passwords in evidence. Confirm login and desktop, then log out and log in again. Check Lumen Center, search, overview, panel/dock and settings; on RC6 Signature should appear automatically.
7. In installed terminal run the read-only commands below. Save results (review private information before sharing). No package installation or production update.

```sh
grep -w rd.live.image /proc/cmdline || true
mokutil --sb-state
getenforce
systemctl is-active firewalld
bootc status
findmnt -no SOURCE,OPTIONS /usr
systemd-analyze
free -b
```

## Run 2: encrypted graphical installation

Use a separate new blank VM disk (never reuse a real disk). Repeat the interactive steps, enable encryption, enter a disposable QA passphrase, verify review and actual success, then detach ISO. Confirm passphrase prompt and successful installed boot twice. Verify LUKS2 using lsblk -f and cryptsetup luksDump on the actual identified encrypted virtual partition, with elevated read-only access if needed. Redact UUIDs and credentials from shared evidence. Do not run destructive commands.

Record pass/fail per step, screenshots (welcome, target, review, success, first boot, initial setup, desktop), exact ISO SHA, VM platform and observed errors. Only approve the actual verified scenarios. Automated Kickstart and LUKS tests do not substitute for these interactive runs.

Physical Live test is separate: [RC6-PHYSICAL-QA.md](RC6-PHYSICAL-QA.md). Do not install to either internal Windows disk for this test.


## Consolidate manual results

After installed login, confirm menu global for at least one supported native Qt/KDE application, overview/search, essential Center controls, and virtual machine launcher points to qemu:///session. Use disposable test folders to create an encrypted local Restic repository, backup a sample, restore to a new directory, compare contents, verify integrity and verify cancellation. Do not use private data or passwords in reports. Test representative Windows apps/games and a licensed Windows guest separately; report supported/unsupported cases honestly. Physical touchpad gestures, real GPU and installed performance remain distinct from VM checks. Report each criterion as pass/fail/not tested with screenshots or diagnostic text, candidate SHA256 and hardware/VM type. Installer upstream branding remains known open item. See RELEASE-CLOSURE-1.0.md; no production updates before trust approval.

Frozen ISO SHA256: `507e70b95ecf91d982827a495e1a0475315fd0bdd6aa99cf369425fe82721b92`. Use the [single Portuguese checklist](RC6-TESTES-FINAIS-PTBR.md) for reporting all results. Consolidated CI 3/3 PASS does not substitute for manual install.
