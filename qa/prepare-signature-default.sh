#!/bin/bash
# Next candidate only. Stage into an extracted image source, never the host.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/signature/default
test "$root" != /
test -f "$root/Containerfile"
test -f "$root/overlay/usr/share/lumen/layout.js"
test -f "$root/overlay/usr/share/color-schemes/LumenFusion.colors"
dest="$root/overlay/usr/share/plasma/look-and-feel/org.lumen.signature.desktop"
test ! -e "$dest"
install -D -m 0644 "$here/metadata.json" "$dest/metadata.json"
install -D -m 0644 "$here/defaults" "$dest/contents/defaults"
python3 - "$root" "$here" "$dest" <<'PY'
import pathlib,sys
root,here,dest=map(pathlib.Path,sys.argv[1:])
layout=(root/"overlay/usr/share/lumen/layout.js").read_text()
wrapper=(here/"first-layout.js").read_text()
anchor="/* LUMEN_LAYOUT_BODY */"
assert wrapper.count(anchor)==1 and "LUMEN_SIGNATURE_LAYOUT=applied" in layout
out=dest/"contents/layouts/org.kde.plasma.desktop-layout.js"
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(wrapper.replace(anchor,layout,1))
cfg=root/"overlay/etc/xdg/kdeglobals"
text=cfg.read_text()
assert text.count("[KDE]\n")==1 and "LookAndFeelPackage=" not in text
cfg.write_text(text.replace("[KDE]\n","[KDE]\nLookAndFeelPackage=org.lumen.signature.desktop\n",1))
PY
node --check "$dest/contents/layouts/org.kde.plasma.desktop-layout.js"
echo 'LUMEN_NATIVE_DEFAULT_SOURCE=prepared; runtime pending'
