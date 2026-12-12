# RC4 manual interactive qualification — isolated VM only

Engineering ISO: [RC4 artifact 16539660014](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48797097846/artifacts/16539660014). Extract ZIP and check ISO SHA256 against SHA256SUMS. On Windows PowerShell use Get-FileHash -Algorithm SHA256 -LiteralPath with the actual extracted ISO path.

Do not install onto the existing Windows NVMe/SATA drive. Create a new VM with UEFI, Secure Boot using a Linux-compatible Microsoft UEFI CA trust template if supported, 4 virtual CPUs, 6 GiB RAM, a new empty virtual disk of at least 40 GiB, and the ISO as virtual optical media. No physical disk passthrough, shared host folders or other virtual disks. Keep network disconnected initially. If Secure Boot is not supported by the selected VM, record that limitation rather than disabling it silently. These are QA VM resource allocations, not final product minimum requirements.

## Run 1: graphical install without encryption

1. Boot Live. Open the shipped installer; cancel the initial warning once, reopen and confirm.
2. Capture welcome/language (Portuguese Brazil if testing localization; record chosen keyboard).
3. Confirm the ONLY destination is the newly created empty virtual disk. Stop immediately if anything else appears. Select entire disk ONLY in that disposable VM.
4. Inspect storage and encryption options. Leave encryption unchecked in run 1. Capture the review before clicking the installation button; ensure the selected target is the disposable disk.
5. Wait for actual success screen; capture it. Shut down via the UI, detach ISO, boot from the virtual disk only.
6. Complete initial user setup, if offered, with temporary QA credentials; never include passwords in evidence. Confirm login and desktop, then log out and log in again. Check Lumen Center, search, overview, panel/dock and settings; on RC4 Signature is still opt-in.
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

Physical Live test is separate: [RC4-PHYSICAL-QA.md](RC4-PHYSICAL-QA.md). Do not install to either internal Windows disk for this test.

## RC5 candidate available

Use [RC5 engineering ISO](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48896684393/artifacts/16584408931) and its own SHA256SUMS for subsequent manual qualification. Unlike RC4, RC5 passed automatic first-login Signature in the disposable installed QA account; verify that behavior manually after initial setup. The RC5 launcher qualification is still pending its isolated click correction. Do not treat this guide or automated results as a completed manual pass.

RC5 non-destructive launch requalification [48908091813](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48908091813) passed on the same ISO. The complete manual interactive flow is still required. For physical Live only, use [RC5-PHYSICAL-QA.md](RC5-PHYSICAL-QA.md).
