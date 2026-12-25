"""팩 바꾸기: 바뀐 파일은 제자리(들어가면) 또는 팩 끝에 붙이고, 팩 TOC와 pack.idx TOC를 함께 고친다"""
import sys,os,shutil;sys.path.insert(0,'scripts')
from pk import *
D='romfs/data/pack/'
def write(changes,outdir):
    """changes: {'all':{경로:bytes},..}"""
    os.makedirs(outdir,exist_ok=True)
    idx=bytearray(open(D+'pack.idx','rb').read()); b,st,E=load(D+'pack.idx'); wi=walk(E,st)
    for k,ch in changes.items():
        src=D+k+'.apk'; dst=f'{outdir}/{k}.apk'
        p=P(k); w=p.w; offs=sorted(e[5] for e in w.values())+[os.path.getsize(src)]; nx=dict(zip(offs,offs[1:]))
        shutil.copyfile(src,dst); f=open(dst,'r+b'); end=offs[-1]; na=0
        for n,x in ch.items():
            e=w[n]; q=wi[n]; assert e[5:]==q[5:]
            z=zlib.compress(x,9) if e[7] else x
            if len(z)<=nx[e[5]]-e[5]:
                o=e[5]; f.seek(o); f.write(z+bytes(nx[o]-o-len(z)))
            else:
                o=(end+15)&~15; f.seek(end); f.write(bytes(o-end)+z); end=o+len(z); na+=1
            v=struct.pack('<QQQ',o,len(x),len(z) if e[7] else 0)
            f.seek(e[0]+16); f.write(v); idx[q[0]+16:q[0]+40]=v
        f.close(); print(' 팩',k,'바뀐 파일',len(ch),'끝에 붙임',na,'크기',offs[-1],'->',end)
    open(outdir+'/pack.idx','wb').write(idx)
