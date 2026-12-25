"""HOME 배너 부제 한글화 → _rb/exefs/banner.bnr"""
import sys,struct,os;sys.path.insert(0,'scripts')
import numpy as np;from PIL import Image
from scipy import ndimage as nd
import cgfx,etcenc,tex
from arc import lz11_dec,lz11_enc
from pics import tm,dn,Z
b=open('exefs/banner.bnr','rb').read(); wo,=struct.unpack_from('<I',b,0x84); c=bytearray(lz11_dec(b[0x88:wo]))
t=[t for t in cgfx.textures(c) if t['name']=='COMMON4'][0]; o=cgfx.decode(c,t); n=o.astype(float).copy()
n[190:206,258:400]=(16,99,165,0)
C=tm('건담 더 3D 배틀',512,256,330,192.2,11,font='B',shear=.2,gap=1)
d=nd.distance_transform_edt(C<128)/Z; ol=dn((np.clip(1.5-d,0,1)*255)); tx=dn(C)
a=np.maximum(ol,tx); m=a>0
rgb=np.array((16,99,165.))*(1-tx[...,None])+np.array((225,245,255.))*tx[...,None]
R=np.zeros_like(m); R[190:206,258:400]=1; m&=R.astype(bool); n[m]=np.dstack([rgb,a*255])[m]
n=n.round().clip(0,255).astype(np.uint8)
u=np.frombuffer(bytes(c[t['off']:t['off']+t['size']]),np.uint8); nb=etcenc.enc(u,np.ascontiguousarray(n),np.ascontiguousarray(o),512,256,True,etcenc.MOD).tobytes(); assert len(nb)==t['size']
c[t['off']:t['off']+t['size']]=nb; v=cgfx.decode(c,t); z=Image.new('RGB',(1360,512),(200,200,200))
for i,q in enumerate((n,v)): q=Image.fromarray(q[180:212,250:420]).resize((1360,256),0); z.paste(q,(0,256*i),q)
if os.path.isdir('_view'): z.save('_view/banner.png')
z=lz11_enc(bytes(c)); assert lz11_dec(z)==bytes(c); z+=bytes(-(0x88+len(z))%32); h=bytearray(b[:0x88]); struct.pack_into('<I',h,0x84,0x88+len(z))
open('_rb/exefs/banner.bnr','wb').write(bytes(h)+z+b[wo:]); print(len(b),'->',len(h)+len(z)+len(b)-wo)
