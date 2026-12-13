#!/usr/bin/env python3
"""Test real keymaps with libxkbcommon from the pinned Fedora base."""
import ctypes as C
import ctypes.util
import datetime
import pathlib
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
lib=C.CDLL("libxkbcommon.so.0")
P=C.c_void_p
U=C.c_uint32
class Names(C.Structure):
    _fields_=[(k,C.c_char_p) for k in ("rules","model","layout","variant","options")]
def bind(name,restype,*args):
    f=getattr(lib,name);f.restype=restype;f.argtypes=args;return f
context_new=bind("xkb_context_new",P,C.c_int)
context_unref=bind("xkb_context_unref",None,P)
keymap_new=bind("xkb_keymap_new_from_names",P,P,C.POINTER(Names),C.c_int)
keymap_unref=bind("xkb_keymap_unref",None,P)
state_new=bind("xkb_state_new",P,P)
state_unref=bind("xkb_state_unref",None,P)
key_by_name=bind("xkb_keymap_key_by_name",U,P,C.c_char_p)
get_sym=bind("xkb_state_key_get_one_sym",U,P,U)
to_utf32=bind("xkb_keysym_to_utf32",U,U)
update_key=bind("xkb_state_update_key",C.c_int,P,U,C.c_int)
ctx=context_new(0)
assert ctx
try:
    for model,layout,variant in [(b"abnt2",b"br",b""),(b"pc105",b"br",b""),(b"pc105",b"us",b""),(b"pc105",b"us",b"intl")]:
        names=Names(b"evdev",model,layout,variant,b"")
        km=keymap_new(ctx,C.byref(names),0)
        assert km,(model,layout,variant)
        state=state_new(km)
        assert state
        try:
            key=key_by_name(km,b"AC10")
            assert key!=0xffffffff
            lower=to_utf32(get_sym(state,key))
            shift=key_by_name(km,b"LFSH")
            assert shift!=0xffffffff
            update_key(state,shift,1)
            upper=to_utf32(get_sym(state,key))
            update_key(state,shift,0)
            expected=(ord("ç"),ord("Ç")) if layout==b"br" else (ord(";"),ord(":"))
            assert (lower,upper)==expected,(model,layout,variant,lower,upper)
            print("FUSION2_XKB_KEYMAP=pass",model.decode(),layout.decode(),variant.decode() or "default",chr(lower),chr(upper))
        finally:
            state_unref(state);keymap_unref(km)
finally:
    context_unref(ctx)
zone=ZoneInfo("America/Sao_Paulo")
dt=datetime.datetime(2026,12,13,2,3,tzinfo=datetime.timezone.utc).astimezone(zone)
assert (dt.day,dt.hour,dt.minute)==(12,23,3)
print("FUSION2_TIMEZONE_DATA=pass")
print("FUSION2_NATIVE_DATA=pass; desktop, physical keys, compose, console and LUKS2 pending")
