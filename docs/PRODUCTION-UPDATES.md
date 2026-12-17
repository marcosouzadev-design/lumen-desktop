# Production update channel — release gate

Status: private QA approved on frozen RC7 R2 (50156268648); production publication NOT authorized or configured.

## Required before activation

1. Choose a permanent, project-controlled registry repository (GHCR is a candidate, not a configured channel). Restrict who can publish and protect the release branch/environment.
2. Establish signing-key custody outside source control and CI logs. Generate and store the private key in a controlled offline or managed signing environment. Only the public key and verified fingerprint belong in the image. Document recovery and rotation, including compromised-key revocation and offline backup.
3. Review the actual registry's TLS, attachment support and immutable digest publication. Use an exact repository identity, not a broad namespace. The existing generate-trust-policy.py provides a strict reject-by-default policy template; review its interaction with other image workflows before installing system-wide.
4. Publish the exact candidate payload by digest, sign with the authorized key, verify from a fresh independent client, and promote the stable tag only after verification. Do not use the disposable QA key or fixture images as release assets.
5. Build an engineering ISO that ships the reviewed public trust configuration and verified channel reference. Keep the channel inactive until the configuration is complete. Never fall back to unsigned updates.
6. Validate initial switch, unsigned/wrong-key/wrong-repository rejection, signed upgrade, exact digest rollback and persistent user data. Repeat on encrypted installation; test rotation/revocation and interrupted updates.
7. Preserve the last verified working version and publish checksums, release notes and recovery instructions. Physical and interactive install gates remain separate.

No credentials, public key fingerprint, permanent registry URL or production signature are asserted by this document. No change to installed RC1 trust configuration is made.

RC5 private fixture evidence: https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48910321141/artifacts/16590840727 . Four boots, unsigned rejection, signed upgrade and exact rollback verified. Production registry and signing-key custody still require owner approval; do not reuse QA credentials.

RC6 private evidence: https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48977744682/artifacts/16620350358 . Proposed registry for owner review: `ghcr.io/marcosouzadev-design/lumen-desktop` (proposal only; availability, access, exact repository identity, attachment support and publication rights not verified). Prefer protected, controlled signing with private key outside repository and chat; public key fingerprint reviewed independently. Do not create a production channel or promote any digest until authorized. The frozen engineering ISO is not a production signed release and cannot imply approved update trust.

RC7 R2 private evidence: [50156268648](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/50156268648), job 154666917155. Actual TLS private fixture, unsigned switch and upgrade rejected, signed A/B and rollback to A digest across four boots; SELinux enforcing, firewalld active, root read-only. Same R2 ISO SHA256 5ce4d96f36426881e5479ecea93fc197e1adddb31b122756410b25a52fc6c7fa. This does not authorize production activation or prove combined LUKS + signed update, wrong-key/repository production policy, rotation or interrupted updates. Do not reuse private QA keys. Permanent registry and controlled signing require owner approval and independent verification. No production publication performed.
