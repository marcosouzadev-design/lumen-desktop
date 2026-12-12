# RC6 physical Live qualification

Use the finalized RC6 engineering artifact from run 48926920136, artifact 16599847173. Extract the ZIP and compare SHA-256 of the ISO with the included SHA256SUMS. Use a spare USB drive; writing the ISO erases that USB drive. Do not choose an internal disk. Keep Windows recovery information and a verified backup before any firmware changes. Leave Secure Boot enabled if already enabled. Use the one-time firmware boot menu and choose Live mode only. Do not launch the installer or change partitions.

The read-only command is now bundled in the RC6 ISO: open a terminal as the regular Live user and run `lumen-live-diagnostics`. To save to removable media, redirect output to an explicitly selected file on that media. Review the report before sharing it. It makes no uploads, does not install packages, and does not collect serial numbers, SSIDs, MAC addresses or partition tables. Physical execution remains pending.

Record firmware/secure boot, GPU renderer and driver, visible desktop behavior, dock and search, keyboard/touchpad, Wi-Fi connection, audio, and suspend/resume if safe. Confirm the desktop launcher opens the native Lumen Center and inspect the UI. Avoid all disk-modification and update actions. Save any screenshots on removable media only, after reviewing private information. Shut down, remove the USB, and boot the original operating system normally.

Live memory and startup measurements are diagnostic only; they cannot qualify the installed targets. For installed tests later, use a spare isolated drive or disposable VM, never the Windows system disk. Physical QA, full interactive graphical install, performance targets, and production trust remain open.

## RC6 candidate details

[Download RC6 engineering ZIP](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48926920136/artifacts/16599847173). The ZIP contains the ISO and SHA256SUMS. On Windows PowerShell 5.1, run from the extracted directory:

```powershell
$iso = Get-Item -LiteralPath '.\Lumen-RC6-ENGINEERING-x86_64.iso'
$expected = (Get-Content -LiteralPath '.\SHA256SUMS' -Raw).Trim().Split(' ',[System.StringSplitOptions]::RemoveEmptyEntries)[0]
$actual = (Get-FileHash -LiteralPath $iso.FullName -Algorithm SHA256).Hash
if ($expected -ne '507e70b95ecf91d982827a495e1a0475315fd0bdd6aa99cf369425fe82721b92' -or $actual -ne $expected) { throw 'SHA256 mismatch; do not use this ISO' }
'SHA256 OK'
```

Use a dedicated spare USB (at least 8 GB), with a verified backup of any contents, and a trusted raw ISO writer. Confirm the USB capacity and identity before writing. Do not target either internal SSD. On Acer Nitro 5, use the one-time boot menu (typically F12, depending on firmware configuration); leave internal disks and Windows boot configuration unchanged. If boot is unavailable, stop and record the firmware error rather than changing Secure Boot or storage controller mode. In Live, run `lumen-live-diagnostics`, then record whether the GPU renderer is hardware accelerated or llvmpipe. Test Wi-Fi, Bluetooth if available, audio, display, keyboard, touchpad and gestures, brightness, sleep/wake only if safe. Do not launch installation or apply updates. Native Signature should already appear; do not apply it manually before recording the first view. Live RAM cannot qualify installed idle RAM. Return to Windows by shutting down and removing the USB.

For manual installed qualification, use only a new disposable VM disk, per [interactive QA](RC6-INTERACTIVE-QA.md). Do not use the internal Kingston NVMe or HP SATA SSD. Keep credentials and identifiers out of screenshots and reports. RC6 is engineering-only, not production approved.
