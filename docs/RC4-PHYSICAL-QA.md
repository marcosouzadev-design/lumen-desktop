# RC4 physical Live qualification

Use the finalized RC4 engineering artifact from run 48797097846, artifact 16539660014. Extract the ZIP and compare SHA-256 of the ISO with the included SHA256SUMS. Use a spare USB drive; writing the ISO erases that USB drive. Do not choose an internal disk. Keep Windows recovery information and a verified backup before any firmware changes. Leave Secure Boot enabled if already enabled. Use the one-time firmware boot menu and choose Live mode only. Do not launch the installer or change partitions.

The read-only command is now bundled in the RC4 ISO: open a terminal as the regular Live user and run `lumen-live-diagnostics`. To save to removable media, redirect output to an explicitly selected file on that media. Review the report before sharing it. It makes no uploads, does not install packages, and does not collect serial numbers, SSIDs, MAC addresses or partition tables. Physical execution remains pending.

Record firmware/secure boot, GPU renderer and driver, visible desktop behavior, dock and search, keyboard/touchpad, Wi-Fi connection, audio, and suspend/resume if safe. Confirm the desktop launcher opens the native Lumen Center and inspect the UI. Avoid all disk-modification and update actions. Save any screenshots on removable media only, after reviewing private information. Shut down, remove the USB, and boot the original operating system normally.

Live memory and startup measurements are diagnostic only; they cannot qualify the installed targets. For installed tests later, use a spare isolated drive or disposable VM, never the Windows system disk. Physical QA, full interactive graphical install, performance targets, and production trust remain open.
