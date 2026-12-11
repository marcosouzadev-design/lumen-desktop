#!/usr/bin/env python3
"""Host-only validation of UI click requests from the disposable QA VM."""
import json

def click_point(request,sequence,now,dimensions,report,next_count):
    assert set(request)=={"sequence","label","role","bounds","created"}
    assert type(request["sequence"]) is int and request["sequence"]==sequence
    assert type(request["created"]) is int and -5<=now-request["created"]<=35,"Stale GUI input request"
    assert dimensions==(1280,800),"Unreviewed framebuffer geometry"
    label,role=request["label"],request["role"]
    buttons={"button","push button"}
    checks={"check box","checkbox"}
    lines=report.splitlines()
    if label=="next":
        assert role in buttons and next_count<3
        required=("GUI_FULL_PAGE=welcome","GUI_FULL_METHOD_DISPOSABLE_TARGET=pass","GUI_FULL_ENCRYPTION_OPTION=visible-unselected")[next_count]
        assert required in lines,required
    elif label=="use entire disk":
        assert role=="radio button" and next_count==1 and "GUI_FULL_PAGE=method" in lines
    elif label in ("i understand that all existing data will be erased","i understand that all existing data will be erased from the selected disks"):
        assert role in checks and next_count==3 and "GUI_FULL_PAGE=review" in lines
    elif label=="erase data and install":
        assert role in buttons and next_count==3
        for marker in ("GUI_FULL_METHOD_DISPOSABLE_TARGET=pass","GUI_FULL_ENCRYPTION_OPTION=visible-unselected","GUI_FULL_REVIEW_DISPOSABLE_TARGET=pass"):
            assert marker in lines,marker
    else:
        raise AssertionError("Unrecognized GUI action: "+str(label))
    b=request["bounds"]
    assert isinstance(b,list) and len(b)==4 and all(type(v) is int for v in b)
    x,y,w,h=b
    assert x>=0 and y>=0 and w>=4 and h>=4 and x+w<=dimensions[0] and y+h<=dimensions[1],b
    return x+w//2,y+h//2
