"""전장 경계의 전투 구역 표시(effect 팩 ebkabe.bcmdl, ETC1 128x64 밉 3단)"""
import sys;sys.path.insert(0,'scripts')
import numpy as np;from scipy import ndimage as nd;from PIL import Image
import cgfx,etcenc
from pk import P
N='data/effect/cockpit/ebkabe.bcmdl'
def make():
    from pics import tm,dn,Z
    d=bytearray(P('effect')[N]); t=[t for t in cgfx.textures(d) if t['name']=='tex_ef_loc06'][0]; o=cgfx.decode(d,t)
    n=o.astype(float).copy(); n[2:32,14:112,:3]=0
    C=tm('전투구역밖',128,64,65,4.6,24.5,font='H',gap=-.4,maxw=86); dist=nd.distance_transform_edt(C<128)/Z
    ol=dn(np.clip(2.2-dist,0,1)*255); tx=dn(C)
    n[...,:3]=np.where((ol>0)[...,None],np.array((92,12,0.))*ol[...,None]*(1-tx[...,None])+np.array((250,48,14.))*tx[...,None],n[...,:3])
    n=n.round().clip(0,255).astype(np.uint8); off=t['off']; w,h=128,64; A=n;B=o
    while w>=32:
        s=w*h//2; u=np.frombuffer(bytes(d[off:off+s]),np.uint8)
        e=etcenc.enc(u,np.ascontiguousarray(A),np.ascontiguousarray(B),w,h,False,etcenc.MOD); d[off:off+s]=e.tobytes()
        off+=s; w//=2; h//=2; q=lambda a:np.asarray(Image.fromarray(a).resize((w,h),Image.BOX)); A=q(A); B=q(B)
    assert off==t['off']+t['size']; assert len(d)==len(P('effect')[N]); return bytes(d)
if __name__=='__main__':
    d=make(); a=cgfx.decode(d,cgfx.textures(d)[0]); o=P('effect')[N]; b=cgfx.decode(o,cgfx.textures(o)[0])
    Image.fromarray(np.hstack([b,a])[...,:3]).resize((1280,320),0).save('_view/z.png')
