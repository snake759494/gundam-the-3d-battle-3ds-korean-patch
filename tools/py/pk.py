import sys;sys.path.insert(0,'scripts')
from unpack import *
class P:
    def __init__(s,k):
        s.k=k;s.p=f'romfs/data/pack/{k}.apk'; b,st,E=load(s.p); s.w=walk(E,st); s.f=open(s.p,'rb')
    def __getitem__(s,n):
        e=s.w[n]; s.f.seek(e[5]); d=s.f.read(e[7] or e[6]); return zlib.decompress(d) if e[7] else d
    def names(s,sub='',ext=''): return [n for n in s.w if sub in n and n.endswith(ext)]
