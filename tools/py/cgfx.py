"""CGFX(bcmdl) 내장 텍스처(TXOB) 목록/디코드/교체"""
import struct, bclim
from tex import decode as tdec
def rel(d, o): return o + struct.unpack_from('<i', d, o)[0]
def cstr(d, o): return d[o:d.index(b'\0', o)].decode('ascii', 'ignore')
def textures(d):
    out = []; i = 0
    while True:
        i = d.find(b'TXOB', i)
        if i < 0: break
        try:
            if struct.unpack_from('<I', d, i - 4)[0] != 0x20000011: i += 4; continue
            name = cstr(d, rel(d, i + 8))
            h, w = struct.unpack_from('<II', d, i + 0x14)
            fmt = struct.unpack_from('<I', d, i + 0x30)[0]
            img = rel(d, i + 0x34)
            ih, iw, sz = struct.unpack_from('<III', d, img)
            dat = rel(d, img + 0xc)
            if dat + sz <= len(d) and sz > 0: out.append(dict(name=name, w=w, h=h, fmt=fmt, off=dat, size=sz))
        except Exception as e: pass
        i += 4
    return out
def decode(d, t):
    x = d[t['off']:t['off'] + t['size']]
    if t['fmt'] in (12, 13): return bclim._etc_decode(x, t['w'], t['h'], t['fmt'] == 13)
    return tdec(x, t['w'], t['h'], t['fmt'])
