#!/bin/bash
# Compile against the exact Qt version of the pinned Fedora base.
# No runtime upgrade to accommodate a compiler; validate in pristine base before full build.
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
    qt=$(rpm -q --qf "%{VERSION}-%{RELEASE}.%{ARCH}" qt6-qtbase)
    test -n "$qt"
    printf "QA_CENTER_BASE_QT=%s\n" "$qt"
    # Exact NEVRA prevents a new upstream Qt update from silently replacing
    # the library against which this candidate will run.
    dnf -y --setopt=install_weak_deps=False install gcc-c++ cmake ninja-build "qt6-qtbase-devel-$qt"
    test "$(rpm -q --qf "%{VERSION}-%{RELEASE}.%{ARCH}" qt6-qtbase)" = "$qt"
    test "$(rpm -q --qf "%{VERSION}-%{RELEASE}.%{ARCH}" qt6-qtbase-gui)" = "$qt"
    test "$(rpm -q --qf "%{VERSION}-%{RELEASE}.%{ARCH}" qt6-qtbase-devel)" = "$qt"
    cmake -S /src -B /tmp/center-build -G Ninja -DCMAKE_BUILD_TYPE=Release
    cmake --build /tmp/center-build
    QT_QPA_PLATFORM=offscreen /tmp/center-build/lumen-center-ui --self-test
    install -m 0755 /tmp/center-build/lumen-center-ui /out/lumen-center-ui
    rpm -q qt6-qtbase qt6-qtbase-gui qt6-qtbase-devel
    '
# Run the freshly compiled binary against the pristine pinned runtime, before
# starting the installed/Live container or ISO builds. No developer packages.
sudo podman run --rm --pull=never --network=none --entrypoint /bin/bash \
    -v "$out:/out:ro" "$base" -ec '
    rpm -q qt6-qtbase qt6-qtbase-gui
    ldd /out/lumen-center-ui
    QT_QPA_PLATFORM=offscreen /out/lumen-center-ui --self-test
    echo QA_CENTER_PRISTINE_RUNTIME=pass
    '
sudo install -o "$(id -u)" -g "$(id -g)" -m 0755 "$out/lumen-center-ui" "$root/overlay/usr/bin/lumen-center-ui"
# Preserve desktop ID used in the existing dock. Keep lumen-center as legacy menu
# and fixed action backend, without silently falling back if the new UI fails.
# Fusion 2 staging explicitly supplies the candidate desktop entry. Preserve its icon.
desktop="$root/overlay/usr/share/applications/lumen-center.desktop"
if [[ -f "$root/overlay/usr/share/color-schemes/LumenFusionDark.colors" ]]; then
    grep -Fx 'Exec=/usr/bin/lumen-center-ui' "$desktop"
    grep -Fx 'Icon=lumen-center' "$desktop"
    test -s "$root/overlay/usr/share/icons/hicolor/scalable/apps/lumen-center.svg"
else
    install -D -m 0644 "$src/lumen-center.desktop" "$root/overlay/usr/share/applications/lumen-center.desktop"
fi
echo LUMEN_CENTER_FEDORA_BUILD=pass
