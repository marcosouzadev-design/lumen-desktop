#!/bin/bash
# Compile in a disposable container based on the exact Fedora base. Only the binary
# and desktop entry enter the overlay; toolchain packages never enter the payload.
set -euo pipefail
[[ $# == 2 ]]
root=$(realpath "$1")
base=$2
[[ "$base" == quay.io/fedora-ostree-desktops/kinoite@sha256:* ]]
test "$root" != /
test -f "$root/Containerfile"
test -x "$root/overlay/usr/bin/lumen-center"
src=$(dirname "$(realpath "$0")")/../features/center-ui
src=$(realpath "$src")
out=$(mktemp -d)
trap 'sudo rm -rf -- "$out"' EXIT
sudo podman run --rm --pull=never --user 0 --entrypoint /bin/bash \
    -v "$src:/src:ro" -v "$out:/out:rw" "$base" -ec '
    dnf -y --setopt=install_weak_deps=False install gcc-c++ cmake ninja-build qt6-qtbase-devel
    cmake -S /src -B /tmp/center-build -G Ninja -DCMAKE_BUILD_TYPE=Release
    cmake --build /tmp/center-build
    QT_QPA_PLATFORM=offscreen /tmp/center-build/lumen-center-ui --self-test
    install -m 0755 /tmp/center-build/lumen-center-ui /out/lumen-center-ui
    rpm -q qt6-qtbase qt6-qtbase-gui qt6-qtbase-devel
    '
sudo install -o "$(id -u)" -g "$(id -g)" -m 0755 "$out/lumen-center-ui" "$root/overlay/usr/bin/lumen-center-ui"
# Preserve desktop ID used in the existing dock. Keep lumen-center as legacy menu
# and fixed action backend, without silently falling back if the new UI fails.
install -D -m 0644 "$src/lumen-center.desktop" "$root/overlay/usr/share/applications/lumen-center.desktop"
echo LUMEN_CENTER_FEDORA_BUILD=pass
