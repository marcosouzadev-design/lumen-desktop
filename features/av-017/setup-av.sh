#!/bin/bash
# Build-time only. Validate the Fedora RPM's account/directory before integration.
set -euo pipefail
rpm -q clamav clamav-freshclam clamav-filesystem
getent passwd clamupdate
getent group clamupdate
test -x /usr/bin/freshclam
test -d /var/lib/clamav
test -f /etc/freshclam.conf
runuser -u clamupdate -- test -w /var/lib/clamav
# Preserve the package config path and metadata (including policy path matching).
cat /tmp/lumen-freshclam.conf > /etc/freshclam.conf
chmod 0644 /etc/freshclam.conf
# Do not run two automatic updaters against the same database.
systemctl --root=/ list-unit-files 'clamav-freshclam*' 'freshclam*' --no-legend > /tmp/lumen-native-av-units
cat /tmp/lumen-native-av-units
if awk '$2 ~ /^enabled(-runtime)?$/ {found=1} END {exit !found}' /tmp/lumen-native-av-units; then
    echo 'Conflicting enabled native updater; inspect before proceeding' >&2
    exit 1
fi
rm /tmp/lumen-native-av-units
systemd-analyze verify /usr/lib/systemd/system/lumen-av-update.service /usr/lib/systemd/system/lumen-av-update.timer
systemctl --root=/ enable lumen-av-update.timer
test -L /etc/systemd/system/timers.target.wants/lumen-av-update.timer
