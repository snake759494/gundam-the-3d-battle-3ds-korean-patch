"""font_m_*.bcfnt: 게임에 나오지 않는 한자 칸을 한글로 바꾼다(시트 수 그대로). 갈무리체를 원래 픽셀 크기로만 사용"""
import sys,struct,json,os;sys.path.insert(0,'scripts')
import bcfnt,tex,numpy as np
from PIL import Image,ImageDraw,ImageFont
CFG={'08x08':('Galmuri7',8),'10x10':('Galmuri9',10),'12x12':('Galmuri11-Bold',12)}
SP={'08x08':4,'10x10':4,'12x12':4}  # 띄어쓰기 폭
def add(k,chars,keep):
    d=open(f'romfs/data/font/font_m_{k}.bcfnt','rb').read(); f=bcfnt.parse(d); fn,sz=CFG[k]
    F=ImageFont.truetype(f'tools/galmuri/{fn}.ttf',sz); cw,ch,bl=f['cellw'],f['cellh'],f['baseline']
    cols,rows,sw,sh=f['cols'],f['rows'],f['sw'],f['sh']; per=cols*rows
    chars=[c for c in sorted(chars) if ord(c) not in f['cmap_d']]
    cm=f['cmap_d']; cnt={}
    for g in cm.values(): cnt[g]=cnt.get(g,0)+1
    slots=sorted(g for c,g in cm.items() if 0x4e00<=c<=0x9fff and chr(c) not in keep and cnt[g]==1)
    slots=slots[-len(chars):]; assert len(slots)==len(chars),(len(slots),len(chars))
    o=bytearray(d); t=f['tglp']-8; sdo,=struct.unpack_from('<I',d,t+8+0x14); ssz=f['sheetsize']
    cur={}
    def wset(g,w):
        p=f['cwdh']
        while p:
            a,b,n=struct.unpack_from('<HHI',d,p)
            if a<=g<=b: struct.pack_into('<bBB',o,p+8+3*(g-a),*w); return
            p=n
        assert 0
    for c,gi in zip(chars,slots):
        s,i=divmod(gi,per); r,q=divmod(i,cols); x=q*(cw+1)+1; y=r*(ch+1)+1
        if s not in cur: cur[s]=tex.decode(f['sheets'][s],sw,sh,11).copy()
        g=Image.new('L',(cw+6,ch+6)); D=ImageDraw.Draw(g); D.fontmode='1'; D.text((3,bl),c,font=F,fill=255,anchor='ls')
        bb=g.getbbox(); assert bb,c
        l=bb[0]; a=np.array(g)[:ch,l:l+cw]; assert bb[2]-l<=cw and bb[3]<=ch,(k,c,bb)
        im=cur[s]; im[y:y+ch,x:x+cw,3]=0; im[y:y+ch,x:x+a.shape[1],3]=a
        wset(gi,(l-3,bb[2]-l,round(F.getlength(c))-(k!='08x08')))
    for s,im in cur.items(): o[sdo+s*ssz:sdo+(s+1)*ssz]=tex.encode(im,11)
    wset(cm[32],(0,1,SP[k]))
    p=f['cmap']
    while 1:
        n,=struct.unpack_from('<I',d,p+8)
        if struct.unpack_from('<HH',d,n)==(0,0xffff): break   # 마지막 전체 범위 표보다 앞에 끼운다
        p=n
    o+=bytes(-len(o)%4); a=len(o); body=struct.pack('<HHHHI',ord(chars[0]),ord(chars[-1]),2,0,n)+struct.pack('<H',len(chars))+b''.join(struct.pack('<HH',ord(c),g) for c,g in zip(chars,slots)); body+=bytes(-len(body)%4)
    o+=b'CMAP'+struct.pack('<I',8+len(body))+body; struct.pack_into('<I',o,p+8,a+8)
    nb,=struct.unpack_from('<I',d,0x10); struct.pack_into('<II',o,0xc,len(o),nb+1)
    g=bcfnt.parse(bytes(o)); assert all(ord(c) in g['cmap_d'] for c in chars)
    return bytes(o),chars
