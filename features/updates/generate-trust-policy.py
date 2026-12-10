#!/usr/bin/env python3
"""Generate a strict scoped OCI trust policy. No production key is generated here."""
import argparse, json, pathlib, re

def policy(repository, public_key):
    # Require a canonical registry/repository (no tag, digest, wildcard or URL).
    assert re.fullmatch(r"[a-z0-9.-]+(?::[0-9]+)?/[a-z0-9]+(?:[._/-][a-z0-9]+)*", repository), repository
    key=pathlib.Path(public_key)
    assert key.is_absolute() and key.is_file()
    assert key.read_text().startswith("-----BEGIN PUBLIC KEY-----\n")
    return {"default":[{"type":"reject"}],"transports":{"docker":{
        repository:[{"type":"sigstoreSigned","keyPath":str(key),
                     "signedIdentity":{"type":"matchRepoDigestOrExact"}}]
    }}}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("repository")
    p.add_argument("public_key")
    args=p.parse_args()
    print(json.dumps(policy(args.repository,args.public_key),indent=2))
