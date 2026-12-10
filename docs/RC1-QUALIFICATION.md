# RC1 qualification ledger — 2026-12-10

## Signed update gate — private QA passed

- Source commit: 863e81c6d34d8f22da95d9a01a4a21927e3ae6ac.
- OCI signature/TLS policy: [48607568118](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48607568118), seven cases passed.
- Installed bootc: [48610457704](https://github.com/marcosouzadev-design/lumen-desktop/actions/runs/48610457704), four cold boots passed.
- Initial unsigned switch and unsigned upgrade rejected; signed switch and upgrade succeeded; rollback restored the exact A digest; /var data persisted.
- Original Beta 6 ISO unchanged; Secure Boot, enforcing SELinux, firewall and immutable root checks retained.
- Scope: disposable private registry, temporary trust keys and test-only modifications to installed VM. No production registry, production signing keys, shipped trust policy, or encrypted signed-update combination qualified yet.

## Open release gates

| Gate | Scope |
|---|---|
| Graphical installer | Normal launch, cancellation, authorization, visual review, then interactive partitioning and installed login; protect existing disks |
| Performance | Measure installed Beta 6 idle RAM and boot time; target below 1 GB and at most 15 s remains a target |
| Production updates | Key custody, trusted channel integration, verified RC payload and signed release/rollback on installed product |
| UX | Lumen Signature/Fusion, Center, Windows compatibility, optional antivirus setup |
| Final | Integrated RC ISO, complete regression and physical hardware tests |

The new GUI launch workflow uses the unchanged ISO and a disposable blank disk, with no debug shell and no installation click. It does not qualify the full interactive install. The Beta 6 idle workflow reuses the existing PSS profiler and does not equate diagnostic completion with a target pass.
