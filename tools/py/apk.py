import struct,zlib,sys
u32=lambda b,o:struct.unpack_from('<I',b,o)[0]
u64=lambda b,o:struct.unpack_from('<Q',b,o)[0]
def chunks(b,o=0,end=None):
    end=end or len(b)
    while o+16<=end:
        m=b[o:o+8]; n=u64(b,o+8)
        yield m,o,n
        if m not in(b'ENDILTLE',b'PACKHEDR',b'PACKTOC ',b'PACKFSLS',b'GENESTRT',b'GENEEOF '): return
        if m==b'GENEEOF ': return
        o+=16+n
if __name__=='__main__':
    for p in sys.argv[1:]:
        b=open(p,'rb').read(0x200000); print(p)
        for m,o,n in chunks(b): print(m,hex(o),hex(n),b[o+16:o+16+48].hex(' ',4))
