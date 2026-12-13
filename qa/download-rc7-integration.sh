#!/bin/bash
# QA-only: retrieve exactly the previously approved RC7 integration artifact.
# Never substitute another artifact or bypass either digest gate.
set -euo pipefail
[[ "${GITHUB_REPOSITORY:?}" == "marcosouzadev-design/lumen-desktop" ]]
: "${GH_TOKEN:?missing Actions read token}"
ziphash=ddc3cbc2b622120eb363213a28be5431c3e627430968b2edcc65c89576f55927
isohash=6478fa630c67e17a54ad9d90b83f6f4c0963432ad16dd4efa25212723844096a
filename=Lumen-RC7-INTEGRATION-ENGINEERING-x86_64.iso
url="https://api.github.com/repos/$GITHUB_REPOSITORY/actions/artifacts/16685732557/zip"
tmp=$(mktemp -d "${RUNNER_TEMP:-/tmp}/lumen-rc7-download.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
archive="$tmp/artifact.zip"
verified=0
expected_bytes=4001431977
# Preserve partial transfers on connection reset. A fresh API request obtains
# a fresh signed redirect on each attempt. Never trust bytes until both hashes pass.
for attempt in 1 2 3 4 5 6; do
    offset=0
    if [[ -f "$archive" ]]; then offset=$(stat -c '%s' "$archive"); fi
    if (( offset > expected_bytes )); then rm -f -- "$archive"; offset=0; fi
    echo "RC7_ARTIFACT_DOWNLOAD_ATTEMPT=$attempt offset=$offset"
    rc=0
    if (( offset < expected_bytes )); then
        curl --silent --show-error --fail --location --proto '=https' --proto-redir '=https' \
             --connect-timeout 20 --max-time 180 --continue-at - \
             -H "Authorization: Bearer $GH_TOKEN" \
             -H 'Accept: application/vnd.github+json' \
             --output "$archive" "$url" || rc=$?
    fi
    size=0
    if [[ -f "$archive" ]]; then size=$(stat -c '%s' "$archive"); fi
    echo "RC7_ARTIFACT_TRANSFER_RESULT rc=$rc bytes=$size"
    if (( size == expected_bytes )); then
        if printf '%s  %s\n' "$ziphash" "$archive" | sha256sum -c -; then
            verified=1
            break
        fi
        echo RC7_ARTIFACT_ZIP_DIGEST_MISMATCH >&2
        rm -f -- "$archive"
    elif (( rc == 33 || size > expected_bytes )); then
        # Server rejected resumption, or transfer size impossible.
        rm -f -- "$archive"
    fi
    if [[ "$attempt" != 6 ]]; then sleep 3; fi
done
[[ "$verified" == 1 ]]
echo RC7_ARTIFACT_ZIP_SHA256=pass
# Extract only the exact expected two entries into a fresh directory.
test ! -e iso
mkdir iso
python3 - "$archive" "$filename" <<'PY'
import pathlib,sys,zipfile
archive,name=sys.argv[1:]
with zipfile.ZipFile(archive) as z:
    assert sorted(z.namelist()) == sorted([name,"SHA256SUMS"]),z.namelist()
    for entry in (name,"SHA256SUMS"):
        assert z.getinfo(entry).file_size>0
        z.extract(entry,"iso")
assert pathlib.Path("iso",name).is_file()
PY
cd iso
test "$(wc -l < SHA256SUMS)" -eq 1
test "$(cat SHA256SUMS)" = "$(printf '%s  %s' "$isohash" "$filename")"
sha256sum -c SHA256SUMS
echo RC7_ARTIFACT_ISO_SHA256=pass
cat SHA256SUMS
