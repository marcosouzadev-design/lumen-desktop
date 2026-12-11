#!/usr/bin/env python3
"""Extract bounded QA window image; no user desktop capture or file path from guest."""
import base64, hashlib, pathlib, re, struct, sys
report=pathlib.Path(sys.argv[1]).read_text()
parts=re.findall(r"^QA_CENTER_PNG_PART=([A-Za-z0-9+/=]{1,120})$",report,re.M)
digests=re.findall(r"^QA_CENTER_PNG_SHA256=([0-9a-f]{64})$",report,re.M)
assert len(digests)==1 and 1<=len(parts)<=2913
data=base64.b64decode("".join(parts),validate=True)
assert 24<len(data)<=262144 and hashlib.sha256(data).hexdigest()==digests[0]
assert data[:8]==b"\x89PNG\r\n\x1a\n" and data[12:16]==b"IHDR"
width,height=struct.unpack(">II",data[16:24])
assert 680<=width<=4096 and 450<=height<=4096
pathlib.Path(sys.argv[2]).write_bytes(data)
print(f"QA_CENTER_PREVIEW_EXTRACTED=pass ({width}x{height})")
