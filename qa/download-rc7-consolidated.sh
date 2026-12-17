#!/bin/bash
# QA-only: retrieve a same-run RC7 consolidated artifact.
# Never substitute another artifact or bypass either digest gate.
set -euo pipefail
[[ "${GITHUB_REPOSITORY:?}" == "marcosouzadev-design/lumen-desktop" ]]
: "${GH_TOKEN:?missing Actions read token}"
# Bind to the current run and commit, never an older engineering image.
[[ $# == 2 ]]
filename=$1
dest=$2
case "$filename:$dest" in
    Lumen-RC7-CONSOLIDATED-RAW-x86_64.iso:original|Lumen-RC7-CONSOLIDATED-ENGINEERING-x86_64.iso:iso) ;;
    *) exit 2 ;;
esac
name=${filename%.iso}
metadata=$(gh api --paginate "repos/$GITHUB_REPOSITORY/actions/runs/${GITHUB_RUN_ID:?}/artifacts?per_page=100" | jq -s --arg name "$name" '[.[].artifacts[] | select(.name==$name and .expired==false)] | if length==1 then .[0] else error("artifact missing or ambiguous") end')
artifact_id=$(jq -er '.id | select(type=="number")' <<< "$metadata")
expected_bytes=$(jq -er '.size_in_bytes | select(type=="number" and .>0)' <<< "$metadata")
ziphash=$(jq -er '.digest | select(test("^sha256:[a-f0-9]{64}$")) | sub("^sha256:";"")' <<< "$metadata")
[[ $(jq -er '.workflow_run.id' <<< "$metadata") == "$GITHUB_RUN_ID" ]]
[[ $(jq -er '.workflow_run.head_sha' <<< "$metadata") == "${GITHUB_SHA:?}" ]]
jq '{id,name,size_in_bytes,digest,workflow_run}' <<< "$metadata" > "artifact-origin-$dest.json"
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
sha256sum -c SHA256SUMS
echo RC7_CONSOLIDATED_ARTIFACT_ISO_SHA256=pass
cat SHA256SUMS
