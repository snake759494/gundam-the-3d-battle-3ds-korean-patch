import sys,os,struct,zlib,collections;sys.path.insert(0,'scripts')
from apk import *
def load(p):
    b=open(p,'rb').read(0x200000 if not p.endswith('idx') else -1); c={m:(o,n) for m,o,n in chunks(b)}
    s=c[b'GENESTRT'][0]+16; n,a,ln,_=struct.unpack_from('<4I',b,s)
    st=[]
    for i in range(n):
        q=s+ln+u32(b,s+16+4*i); st.append(b[q:b.index(b'\0',q)].decode('utf8'))
    t=c[b'PACKTOC '][0]+16; es,cnt=struct.unpack_from('<II',b,t)
    E=[(t+16+i*es,)+struct.unpack_from('<IIIIQQQ',b,t+16+i*es) for i in range(cnt)]
    return b,st,E
def walk(E,st):
    out={}
    def rec(i,path):
        o,ty,nm,x,y,a,sz,z=E[i]
        if ty&0xff==1:
            f,c=a&0xffffffff,a>>32
            for k in range(f,f+c): rec(k,path+[st[nm]] if st[nm] else path)
        else: out['/'.join(path+[st[nm]])]=E[i]
    rec(0,[]); return out
if __name__=='__main__':
    for k in ['script','map','ms','effect','all']:
        p=f'romfs/data/pack/{k}.apk'; b,st,E=load(p); w=walk(E,st); f=open(p,'rb'); ext=collections.Counter(); ty=collections.Counter()
        for n,e in w.items():
            f.seek(e[5]); z=e[7]; d=f.read(z or e[6])
            if z: d=zlib.decompress(d)
            assert len(d)==e[6]
            q=f'apk/{k}/{n}'; os.makedirs(os.path.dirname(q),exist_ok=True); open(q,'wb').write(d); ext[n.rsplit('.',1)[-1]]+=1; ty[(e[1],e[3],e[4],bool(z))]+=1
        print(k,len(w),dict(ext),dict(ty))
