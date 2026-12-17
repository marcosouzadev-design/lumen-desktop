#!/bin/bash
# QA-only: retrieve frozen RC7 R2 artifact.
# Never substitute another artifact or bypass either digest gate.
set -euo pipefail
[[ "${GITHUB_REPOSITORY:?}" == "marcosouzadev-design/lumen-desktop" ]]
: "${GH_TOKEN:?missing Actions read token}"
# Immutable R2 engineering artifact provenance, not the latest build.
filename=Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso
dest=iso
artifact_id=17157251212
expected_bytes=4004381100
ziphash=c9fbac11ba19e096bcf4c353597b6ef9e0b432f7169ac22cc9fcb7041382db76
isohash=5ce4d96f36426881e5479ecea93fc197e1adddb31b122756410b25a52fc6c7fa
metadata=$(gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$artifact_id")
[[ $(jq -er '.id' <<< "$metadata") == "$artifact_id" ]]
[[ $(jq -er '.name' <<< "$metadata") == "${filename%.iso}" ]]
[[ $(jq -er '.size_in_bytes' <<< "$metadata") == "$expected_bytes" ]]
[[ $(jq -er '.digest' <<< "$metadata") == "sha256:$ziphash" ]]
[[ $(jq -r '.expired' <<< "$metadata") == false ]]
[[ $(jq -er '.workflow_run.id' <<< "$metadata") == 50134113905 ]]
[[ $(jq -er '.workflow_run.head_sha' <<< "$metadata") == 021ea596b8a706eac269d81850b5110c70379fe6 ]]
jq '{id,name,size_in_bytes,digest,workflow_run}' <<< "$metadata" > artifact-origin-iso.json
url="https://api.github.com/repos/$GITHUB_REPOSITORY/actions/artifacts/$artifact_id/zip"
tmp=$(mktemp -d "${RUNNER_TEMP:-/tmp}/lumen-rc7-download.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
archive="$tmp/artifact.zip"
verified=0
# Preserve partial transfers on connection reset. A fresh API request obtains
# a fresh signed redirect on each attempt. Never trust bytes until both hashes pass.
for attempt in 1 2 3 4 5 6; do
    offset=0
    if [[ -f "$archive" ]]; then offset=$(stat -c '%s' "$archive"); fi
    if (( offset > expected_bytes )); then rm -f -- "$archive"; offset=0; fi
    echo "RC7_CONSOLIDATED_ARTIFACT_DOWNLOAD_ATTEMPT=$attempt offset=$offset"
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
    echo "RC7_CONSOLIDATED_ARTIFACT_TRANSFER_RESULT rc=$rc bytes=$size"
    if (( size == expected_bytes )); then
        if printf '%s  %s\n' "$ziphash" "$archive" | sha256sum -c -; then
            verified=1
            break
        fi
        echo RC7_CONSOLIDATED_ARTIFACT_ZIP_DIGEST_MISMATCH >&2
        rm -f -- "$archive"
    elif (( rc == 33 || size > expected_bytes )); then
        # Server rejected resumption, or transfer size impossible.
        rm -f -- "$archive"
    fi
    if [[ "$attempt" != 6 ]]; then sleep 3; fi
done
[[ "$verified" == 1 ]]
echo RC7_CONSOLIDATED_ARTIFACT_ZIP_SHA256=pass
# Extract only the exact expected two entries into a fresh directory.
test ! -e "$dest"
mkdir "$dest"
python3 - "$archive" "$filename" "$dest" <<'PY'
import pathlib,sys,zipfile
archive,name,dest=sys.argv[1:]
with zipfile.ZipFile(archive) as z:
    assert sorted(z.namelist()) == sorted([name,"SHA256SUMS"]),z.namelist()
    for entry in (name,"SHA256SUMS"):
        assert z.getinfo(entry).file_size>0
        z.extract(entry,dest)
assert pathlib.Path(dest,name).is_file()
PY
cd "$dest"
python3 - "$filename" <<'PY'
import pathlib,re,sys
text=pathlib.Path("SHA256SUMS").read_text()
assert re.fullmatch(r"[a-f0-9]{64}  "+re.escape(sys.argv[1])+r"\n",text),text
PY
test "$(cat SHA256SUMS)" = "$(printf '%s  %s' "$isohash" "$filename")"
sha256sum -c SHA256SUMS
echo RC7_CONSOLIDATED_ARTIFACT_ISO_SHA256=pass
cat SHA256SUMS
