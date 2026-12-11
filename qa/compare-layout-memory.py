#!/usr/bin/env python3
"""Summarize paired measurements; a completed comparison is not a target pass."""
import pathlib,re,statistics,sys
report=pathlib.Path(sys.argv[1]).read_text()
def block(label):
    begin="QA_LAYOUT_PROFILE_"+label+"_BEGIN"
    end="QA_LAYOUT_PROFILE_"+label+"_END"
    assert report.splitlines().count(begin)==report.splitlines().count(end)==1
    section=report.split(begin+"\n",1)[1].split(end+"\n",1)[0]
    samples=re.findall(r"^QA_IDLE_SAMPLE_[123]_KIB=(\d+)$",section,re.M)
    med=re.findall(r"^QA_IDLE_MEDIAN_KIB=(\d+)$",section,re.M)
    assert len(samples)==3 and len(med)==1
    median=int(med[0])
    assert median==statistics.median(map(int,samples))
    assert "QA_IDLE_PROFILE=pass; diagnostic not a RAM target pass" in section
    for name in ("plasmashell","kwin_wayland","plasma-keyboard"):
        values=[int(v) for v in re.findall(r"^QA_PSS_KIB "+name+r" (\d+)$",section,re.M)]
        if values:
            print(f"QA_LAYOUT_{label}_{name}_PSS_MEDIAN_KIB={int(statistics.median(values))}")
    print(f"QA_LAYOUT_{label}_MEDIAN_KIB={median}")
    return median
before=block("BEFORE")
after=block("AFTER")
print(f"QA_LAYOUT_DELTA_KIB={after-before}")
print(f"QA_LAYOUT_DELTA_PCT={(after-before)/before*100:.2f}")
print("QA_LAYOUT_RAM_TARGET="+("pass" if after*1024<1000000000 else "not-met"))
if "--require-restart" in sys.argv[2:]:
    assert report.splitlines().count("QA_LAYOUT_SHELL_RESTART=pass")==1
    assert report.splitlines().count("QA_LAYOUT_RESTART_READBACK=pass")==1
    restarted=block("RESTART")
    print(f"QA_LAYOUT_RESTART_DELTA_FROM_BEFORE_KIB={restarted-before}")
    print(f"QA_LAYOUT_RESTART_DELTA_FROM_AFTER_KIB={restarted-after}")
    print("QA_LAYOUT_RESTART_RAM_TARGET="+("pass" if restarted*1024<1000000000 else "not-met"))
print("QA_LAYOUT_MEMORY_COMPARISON=pass")
