"""그림 한글화. ko(이름)->RGBA(uint8) 또는 None, apply(CH,out)"""
import sys,os,hashlib,pickle,re;sys.path.insert(0,'scripts')
import numpy as np,cv2
from scipy import ndimage as nd
from PIL import Image,ImageDraw,ImageFont
import bctex,etcenc
from pk import P
A_=P('all'); S_=P('script'); Z=8
FT={k:f'../NanumSquareNeo-{v}.ttf' for k,v in dict(R='bRg',B='cBd',E='dEb',H='eHv').items()}; FT['M']='../SeoulHangangEB.ttf'; FT['Mb']='../SeoulHangangB.ttf'
_f={}
def F(k,s):
    if (k,s) not in _f:_f[k,s]=ImageFont.truetype(FT[k],s)
    return _f[k,s]
W=(255,255,255)
def path(n): return (S_,'data/script/'+n[2:]+'.bctex') if n.startswith('S:') else (A_,'data/menu/'+n+'.bctex')
def raw(n): p,q=path(n); return p[q]
_d={}
def src(n):
    if n not in _d:_d[n]=bctex.decode(raw(n))
    return _d[n].copy()
def tm(text,W_,H_,cx,y0,ih,font='E',maxw=None,shear=0,gap=0,align='c',rot=0,sp=None,minc=.5):
    """글자 마스크(0..1). 한글 먹 높이=ih, 먹 위=y0, 가운데(또는 왼/오른쪽)=cx"""
    s=int(ih*Z*1.35)
    for _ in range(8):
        b=F(font,s).getbbox('한'); h=b[3]-b[1]; n=max(8,round(s*ih*Z/h))
        if n==s: break
        s=n
    f=F(font,s); b=f.getbbox('한'); x=0; L=Image.new('L',(int(f.getlength(text)+gap*Z*len(text)+8*Z+abs(shear)*h*2),int(h*2)),0); D=ImageDraw.Draw(L); pad=h//2
    for i,c in enumerate(text):
        D.text((4*Z+x,pad-b[1]),c,font=f,fill=255); x+=(f.getlength(c) if c!=' ' or sp is None else sp*Z)+gap*Z
    if shear: L=L.transform(L.size,Image.AFFINE,(1,shear,-shear*(pad+h),0,1,0),Image.BICUBIC)
    a=np.asarray(L); xs=np.where(a.any(0))[0]; a=a[:,xs[0]:xs[-1]+1]; w=a.shape[1]
    if maxw and w>maxw*Z:
        assert maxw*Z/w>minc,(text,'너무 좁음',maxw*Z/w); a=cv2.resize(a,(int(maxw*Z),a.shape[0]),interpolation=cv2.INTER_AREA); w=a.shape[1]
    if rot:
        pass
    C=np.zeros((H_*Z,W_*Z),np.uint8); ox=int(round({'c':cx*Z-w/2,'l':cx*Z,'r':cx*Z-w}[align]/Z)*Z) if align!='c' else int(round(cx*Z-w/2)); oy=int(round(y0*Z-pad))
    X0,X1=max(0,ox),min(W_*Z,ox+w); Y0,Y1=max(0,oy),min(H_*Z,oy+a.shape[0])
    C[Y0:Y1,X0:X1]=a[Y0-oy:Y1-oy,X0-ox:X1-ox]; return C
dn=lambda C:cv2.resize(C.astype(np.float32),(C.shape[1]//Z,C.shape[0]//Z),interpolation=cv2.INTER_AREA)/255
def over(b,col,a):
    """b: float RGBA(0..255,알파0..1) 위에 색을 알파 a 로"""
    col=np.asarray(col,np.float32); al=b[...,3]; o=a+al*(1-a); k=np.maximum(o,1e-6)[...,None]
    b[...,:3]=(col*a[...,None]+b[...,:3]*(al*(1-a))[...,None])/k; b[...,3]=o; return b
def fl(o): x=o.astype(np.float32); x[...,3]/=255; return x
def un(b): x=b.copy(); x[...,3]*=255; return np.clip(x+.5,0,255).astype(np.uint8)
def lay(b,C,fill=W,out=None,shadow=None,glow=None,clip=None,op=1):
    """clip: 칠할 수 있는 사각형"""
    K=np.ones(b.shape[:2],np.float32)
    if clip: K[:]=0; x,y,w,h=clip; K[y:y+h,x:x+w]=1
    m=dn(C)
    if glow:
        for col,r,g in glow: over(b,col,np.clip(nd.gaussian_filter(m,r)*g,0,1)*K)
    if shadow:
        dx,dy,col,al,bl=shadow; s=nd.shift(m,(dy,dx),order=1)
        if out: s=nd.shift(dn(dil(C,out[1])),(dy,dx),order=1)
        over(b,col,(nd.gaussian_filter(s,bl) if bl else s)*al*K)
    if out: over(b,out[0],dn(dil(C,out[1]))*K*(out[2] if len(out)>2 else 1))
    f=np.asarray(fill,np.float32)
    if f.ndim==2: f=f[:,None,:]*np.ones((1,b.shape[1],1),np.float32)
    return over(b,f,m*op*K)
def dil(C,w):
    d=nd.distance_transform_edt(C<128)/Z; return (np.clip(w-d+.5/Z,0,1/Z)*Z*255).astype(np.uint8)
MN=[0]
def bright(o,box,thr=.6):
    x,y,w,h=box; r=o[y:y+h,x:x+w].astype(np.float32); l=(r[...,:3].min(-1) if MN[0] else r[...,:3].max(-1))*r[...,3]/255; m=l>=thr*l.max(); ys=np.where(m.any(1))[0]; xs=np.where(m.any(0))[0]
    return m,(x+xs[0],y+ys[0],x+xs[-1]+1,y+ys[-1]+1)
def grad(o,box,thr=.8):
    """줄별 글자 색"""
    x,y,w,h=box; m,_=bright(o,box,thr); H=o.shape[0]; G=np.full((H,3),np.nan,np.float32)
    for r in range(h):
        if m[r].sum()>=2: G[y+r]=np.median(o[y+r,x:x+w][m[r]][:,:3],0)
    k=np.where(~np.isnan(G[:,0]))[0]
    for c in range(3): G[:,c]=np.interp(np.arange(H),k,G[k,c])
    return G
def clear(o,box): x,y,w,h=box; o[y:y+h,x:x+w]=0
def RT(o,box,text,font='E',thr=.6,al='c',ih=None,dy=0,maxw=None,shear=0,gap=0,fill='auto',base='clear',keep=None,cx=None,**st):
    """원본 글자의 위치·높이·색을 재서 같은 자리에 한글을 그린다"""
    m,(x0,y0,x1,y1)=bright(o,box,thr); g=grad(o,box) if isinstance(fill,str) else fill; H,Wd=o.shape[:2]; b=o.copy()
    if base=='clear': clear(b,box)
    elif base=='inp': b=inp(b,box,m if keep is None else keep)
    elif isinstance(base,tuple):   # ('col',x): 줄마다 그 열의 색
        x,y,w,h=box; b[y:y+h,x:x+w]=o[y:y+h,base[1]:base[1]+1]
    ih=ih or (y1-y0); c={'c':(x0+x1)/2,'l':x0,'r':x1}[al] if cx is None else cx; mw=maxw or box[2]-2
    C=tm(text,Wd,H,c,y0+(y1-y0-ih)/2+dy,ih,font,mw,shear,gap,al); return un(lay(fl(b),C,g,clip=box,**st))
def inp(b,box,m,grow=2,r=3):
    x,y,w,h=box; M=np.zeros(b.shape[:2],np.uint8); M[y:y+h,x:x+w]=nd.binary_dilation(m,iterations=grow)*255
    c=cv2.inpaint(b[...,:3].copy(),M,r,cv2.INPAINT_TELEA); b=b.copy(); b[...,:3]=c; return b
SH=dict(shadow=(1,1,(0,0,0),.75,.4))
def minch(f):
    def g():
        MN[0]=1
        try: return f()
        finally: MN[0]=0
    return g
def multi(n,L,**d):
    def f():
        o=src(n)
        for box,t,*k in L: o=RT(o,box,t,**{**d,**(k[0] if k else {})})
        return o
    G[n]=f
G={}
# 글 -------------------------------------------------------------------------
multi('campaign/2d_cam_00',[((0,64,28,16),'지상'),((28,64,28,16),'우주'),((56,64,28,16),'수중'),((0,96,56,16),'제한 시간'),((0,112,56,16),'지형 제한')],shear=.2,font='E',**SH)
G05=['트레이닝','U.C.0079  연방','U.C.0079  지온','U.C.0087  에우고','U.C.0087  티탄즈','U.C.0093  연방','U.C.0093  네오 지온','엑스트라','엇갈림 통신 대전']
multi('campaign/2d_cam_05',[((8,4+24*i,160,17),t) for i,t in enumerate(G05)],shear=.2,font='H',base=('col',7),ih=11,**SH)
KB=['트레이닝','연방','지온','에우고','티탄즈','네오 지온','엑스트라','미션']
multi('campaign/2d_cam_kubun',[((0,1+16*i,80,14),t,dict(gap={'에우고':3,'티탄즈':6,'트레이닝':3,'지온':3,'엑스트라':1,'미션':8}.get(t,0))) for i,t in enumerate(KB)]+[((82,1,42,14),'엇갈림'),((82,17,42,14),'통신'),((82,33,42,14),'대전')],shear=.2,ih=11,shadow=(1,1,(0,0,0),.6,.5))
multi('campaign/2d_cam_year',[((52,17,74,14),'트레이닝',dict(gap=2)),((1,33,61,14),'엑스트라'),((42,49,85,14),'엇갈림 통신 대전')],shear=.2,shadow=(1,1,(0,0,0),.6,.5))
multi('campaign/2d_cam_mis00',[((0,0,128,30),'우주요새 아 바',dict(font='H')),((0,32,128,32),'오아 쿠',dict(font='H',al='l'))],shear=.2,out=((20,20,24),1),shadow=(1,1,(0,0,0),.7,.8))
def dialog():
    o=src('common/2d_dialog_0'); s=dict(font='B',shadow=(1,1,(0,0,0),.6,.6))
    for b,t in(((102,0,24,13),'예'),((94,20,32,13),'확인'),((27,38,36,13),'아니요')): o=RT(o,b,t,ih=11,gap=3 if t=='확인' else 0,**s)
    return o
G['common/2d_dialog_0']=dialog
ST=['체','사','격','방','반','감']
def stats(n,x0,y,w=18,h=11,font='B',ih=9,base='clear',col=None,L=ST,thr=.6,**s):
    def f():
        o=(G0.get(n) or (lambda:src(n)))()
        for i,t in enumerate(L):
            b=(x0+int(round(i*w)),y,int(w),h); o=RT(o,b,t,font=font,ih=ih,base=base if col is None else ('col',b[0] if col=='self' else col),thr=thr,**s)
        return o
    G[n]=f
G0={}
stats('common/charmake_slot',128,97,h=11,col=129,thr=.85)
stats('charmake/charmake_sure',0,97,h=11,font='E'); stats('main/mainmenu_up00',115,79,h=11,font='E')
stats('charmake/charmake_pilot',69,27,w=24,h=11,col=None,L=['체력','사격','격투','방어','반응','감지'],base=('col',216),thr=.85,maxw=22)
def pil():
    o=_pil0(); b=(55,93,167,17); return RT(o,b,'파일럿의 모습을 선택합니다.',font='B',ih=11)
G['common/charmake_slot']=minch(G['common/charmake_slot']); _pil0=minch(G['charmake/charmake_pilot']); G['charmake/charmake_pilot']=pil
multi('charmake/charmake_skill03',[((0,17,128,15),'스킬을 선택합니다.')],font='B',ih=11)
multi('charmake/charmake_type',[((0,112,256,16),'뉴타입인지 노멀 타입인지 선택합니다.')],font='B',ih=11)
def split(n,a,b,text,ih=11):
    def f():
        o=src(n); x,y,w,h=a; u,v,p,q=b; c=np.zeros((h,w+p,4),np.uint8); c[:,:w]=o[y:y+h,x:x+w]; c[:q,w:]=o[v:v+q,u:u+p]
        r=RT(c,(0,0,w+p,h),text,font='B',ih=ih,cx=(w+p)/2); o[y:y+h,x:x+w]=r[:,:w]; o[v:v+q,u:u+p]=r[:q,w:]; o[v:v+q,u+p:min(o.shape[1],u+p+4)]=0; return o
    G[n]=f
split('common/menu_ope',(0,39,128,12),(0,51,16,12),'오퍼레이터를 선택합니다.',10.5); split('common/menu_unit',(33,17,95,17),(33,34,49,17),'소속 세력을 선택합니다.')
multi('common/data_slot01',[((4,10,64,14),'모드 해금')],font='B',base=('col',68),maxw=60,al='l')
def mark(n,t):
    def f():
        o=src(n)
        for i,x in enumerate(t): o=RT(o,(i*128,113,128,15),x,font='M',ih=12,shadow=(1,1,(0,0,0),.4,.5))
        return o
    G[n]=f
mark('common/mark_unit00',['지구연방군','지온군']); mark('common/mark_unit01',['에우고','티탄즈']); mark('common/mark_unit02',['지구연방군','네오 지온군'])
OPE=[('노엘','앤더슨'),('호아','블랑셰'),('미유','타키자와'),('엘렌','로슈필'),('유우키','나카사토'),('안','프리베리'),None]
def nmope(n):
    def f():
        o=src(n)
        for i,p in enumerate(OPE):
            y=24*i
            if p is None: b=[((0,y+4,60,16),'여성 병사')]
            else: b=[((0,y,60,12),p[0]),((0,y+12,60,12),p[1])]
            for q,t in b: o=RT(o,q,t,font='E',ih=9,out=((0,0,0),1.2,.9))
        return o
    G[n]=f
nmope('common/name_ope'); nmope('charmake/name_ope')
def navi():
    o=src('charmake/charmake_navi'); T=[((0,0,63,21),(63,0,63,21),'이름 입력'),((0,21,63,21),(63,21,63,21),'소속 세력'),((0,42,76,21),(76,42,76,21),'파일럿'),((0,63,49,21),(49,63,49,21),'타입'),((0,84,49,21),(49,84,49,21),'스킬'),((98,63,63,21),(98,84,63,21),'작성 완료'),((0,105,90,21),(90,105,90,21),'오퍼레이터')]
    for a,b,t in T:
        g=3 if t in('타입','스킬') else 1 if t in('파일럿',) else 0
        o=RT(o,a,t,font='E',ih=12.5,gap=g,thr=.75,glow=[((0,70,160),2.2,1.6),((0,90,190),1,1)]); o=RT(o,b,t,font='E',ih=12.5,gap=g,thr=.75,shadow=(0,0,(40,40,40),.5,.8))
    return o
G['charmake/charmake_navi']=navi
CF=dict(shear=.2,font='E',**SH)
def cfg0():
    o=src('config/w2d_config_00')
    for b,t in(((86,17,90,20),'BGM 레벨'),((86,38,90,20),'음성 레벨'),((86,59,90,20),'SE 레벨')):
        m,(x0,y0,x1,y1)=bright(o,b,.6); clear(o,b); C=tm(t,256,256,(x0+x1)/2,y0+2,10.5,'E',72,.2); o=un(lay(fl(o),C,W,glow=[(W,1.6,3)],clip=b))
    for b,t in(((178,48,34,14),'가드'),((178,64,55,14),'록온'),((74,80,40,14),'주무장'),((116,80,40,14),'부무장'),((158,80,26,14),'격투'),((186,79,56,14),'스러스터'),((1,107,81,14),'차지 사격'),((1,123,81,14),'무장 전환'),((1,139,81,14),'차지 격투'),((1,155,81,14),'차지 부스트'),((1,171,81,14),'스페셜 어택'),((1,187,81,14),'하이퍼 모드'),((1,203,27,14),'변형'),((29,203,53,14),'메뉴'),((61,233,49,13),'수동 설정')):
        o=RT(o,b,t,ih=11,al='l' if b[0]<30 and b[2]>60 or t in('메뉴','스러스터') else 'c',**CF)
    return o
G['config/w2d_config_00']=cfg0
def cfg1():
    o=src('config/w2d_config_01')
    for b,t in(((6,15,80,21),'BGM 레벨'),((6,49,84,21),'음성 레벨'),((6,83,80,21),'SE 레벨'),((150,8,40,16),'이동'),((146,40,66,16),'록 전환')):
        x,y,w,h=b; r=o[y:y+h,x:x+w].astype(int); m=(r[...,0]>150)&(r[...,1]>135)&(abs(r[...,0]-r[...,1])<90)
        q=o.copy(); q[y:y+h,x:x+w,3][~m]=0; ys,xs=np.where(m); g=grad(q,b,.5); base=inp(o,b,m,2,4); 
        C=tm(t,256,256,x+(xs.min()+xs.max()+1)/2,y+ys.min()+(ys.max()+1-ys.min()-12)/2,12,'E',w-4,.2); o=un(lay(fl(base),C,g,out=((40,20,0),.9,.55),shadow=(1,1,(0,0,0),.7,.5)))
    return o
G['config/w2d_config_01']=cfg1
def cam():
    o=src('common/option_camera')
    for b,t in(((14,60,46,20),'좌우'),((14,92,46,20),'상하')):
        x,y,w,h=b; r=o[y:y+h,x:x+w].astype(int); m=(r[...,0]>170)&(r[...,1]>150); q=o.copy(); q[y:y+h,x:x+w,3][~m]=0; ys,xs=np.where(m); g=grad(q,b,.5); base=inp(o,b,m,2,4)
        C=tm(t,128,128,x+(xs.min()+xs.max()+1)/2,y+ys.min(),12,'E',40,.15,gap=2); o=un(lay(fl(base),C,g,out=((40,20,0),.9,.55),shadow=(1,1,(0,0,0),.7,.5)))
    return o
G['common/option_camera']=cam
def gset():
    o=src('setting/gset01'); b=(16,16,72,15); x,y,w,h=b; bar=o.copy(); r=o[y:y+h,x:x+w].astype(int); m=r[...,:3].min(-1)>115
    # 초록 띠: 글자 없는 오른쪽 끝 색을 쓴다
    g=np.array([[24,120,40]]); P2=o.copy(); ys,xs=np.where(m); mm=nd.binary_dilation(m,iterations=3); fillc=np.median(o[y+4:y+11,82:88].reshape(-1,4),0)
    im=Image.new('L',(256*4,64*4),0); ImageDraw.Draw(im).polygon([(25*4,20*4),(91*4,20*4),(88*4,30*4),(22*4,30*4)],fill=255); a=np.asarray(im.resize((256,64),Image.BOX),np.float32)/255
    clear(P2,b); f=fl(P2); over(f,fillc[:3],a*(fillc[3]/255)*np.pad(np.ones((h,w),np.float32),((y,64-y-h),(x,256-x-w))))
    C=tm('강화인간',256,64,x+(xs.min()+xs.max()+1)/2,18,9.5,'E',50,.2); o=un(lay(f,C,W,glow=[((40,230,60),1.2,1.4)]))
    return RT(o,(106,0,105,30),'출격 불가',font='B',ih=21,thr=.8,**SH)
G['setting/gset01']=gset
multi('setting/gset02',[((2,107,74,20),'탑승 불가')],font='B',ih=15,thr=.8,**SH)
def tune1():
    o=src('tune/tune_01'); o=RT(o,(40,3,70,13),'출격',font='E',ih=10.5,gap=12,base=('col',20),out=((90,0,10),1,.5)); return RT(o,(148,23,105,30),'출격 불가',font='B',ih=21,thr=.8,**SH)
G['tune/tune_01']=tune1
def tune2():
    o=src('tune/tune_02'); o=RT(o,(7,49,78,9),'엑스트라 포인트',font='E',ih=8.5,base=('col',100),al='l',shadow=(1,1,(80,0,0),.6,.4))
    for b,t,c in(((50,61,72,10),'튠 포인트',None),((40,82,24,12),'잔여',None)):
        x,y,w,h=b; r=o[y:y+h,x:x+w]; m=r[...,:3].min(-1)>105; o=RT(o,b,t,font='E',ih=9 if y<70 else 10.5,base='inp',keep=m,thr=.7,shadow=(1,1,(0,0,0),.6,.4))
    return o
G['tune/tune_02']=tune2
def tune3():
    o=src('tune/tune_03'); o=RT(o,(185,71,64,14),'포인트 교환',font='E',ih=11,base=('col',249),shadow=(1,1,(90,0,20),.6,.4),thr=.85); return RT(o,(122,107,26,13),'계급',font='E',ih=11,base=('col',110),thr=.85)
G['tune/tune_03']=tune3
multi('result/result00',[((4,4,58,14),'종합 점수')],font='E',ih=11,shear=.2,base=('col',70),**SH)
multi('result/result01',[((0,0,84,11),'타임 보너스'),((0,11,66,11),'HP 보너스'),((0,22,72,11),'추가 보너스'),((0,33,50,11),'방위 성공'),((0,44,62,11),'에이스 격파'),((0,55,50,11),'보너스'),((0,66,36,11),'격추 수'),((52,66,56,14),'스코어 상한',dict(al='c')),((0,88,115,12),'MS 튠 포인트'),((0,100,107,12),'엑스트라 포인트')],font='B',al='l',ih=10)
G0['result/result01']=G['result/result01']; stats('result/result01',2,112,w=17.8,h=10,font='B',ih=8.5)
multi('myroom/2d_myr_01',[((0,0,45,14),'종합 전적'),((45,0,59,14),'총 플레이 시간'),((0,14,94,14),'미션 클리어 총수'),((94,14,31,14),'잠금',dict(al='c')),((0,28,52,14),'입수 기체 수'),((52,28,76,14),'총 MS/MA 격파 수'),((0,42,103,14),'엑스트라 포인트 잔액'),((103,42,25,14),'송신',dict(al='c')),((0,56,84,14),'풀 튠 기체 수'),((0,70,66,14),'엇갈림 우주'),((67,70,25,14),'삭제',dict(al='c')),((0,84,71,14),'MA 기체 사용률'),((71,84,57,14),'수신 거부 설정',dict(al='c')),((36,98,53,14),'내 캐릭터'),((36,112,53,14),'엇갈림')],font='E',ih=9.5,al='l',shear=.2,shadow=(1,1,(0,0,0),.75,.4))
LM=dict(extra='EXTRA 전용',land='지상 전용',land_cold='지상·한랭지 사양',land_desert='지상·사막전 사양',land_newtype='지상·NT/강화 전용',land_oldtype='지상용·NT/강화 불가',newtype='NT/강화 전용',oldtype='NT/강화 불가',sea='수중 전용',sea_land='수륙 양용',space='우주 전용',space_newtype='우주·NT/강화 전용')
for k,t in LM.items(): multi('tune/limit/limit_'+k,[((0,0,128,16),t)],font='E',ih=9.5,al='r',thr=.45,out=((0,30,10),1.2,.85))
PM=dict(ms=[None,'실탄 방어','빔 방어','기동성','선회 속도','스러스터 출력','스러스터 속도','레이더 성능','밸런서'],pilot=['체력','사격','격투','방어','반응','감지',None],weapon=['위력','명중률','연사 횟수','탄속','재장전 성능','탄 수','실드 내구력','돌진 공격력'])
def par(n,t,pl):
    def f():
        o=src(n); r=o[2:14 if not pl else 16]; dark=o[7,:,:3].astype(int).sum(-1); e=55 if pl else 90; lim=int(np.where(dark[:e]>=135)[0][-1])-1
        ref=src('tune/param/param_ms_2' if not pl else n); b=(3,1,lim-3,13 if not pl else 15); m,(x0,y0,x1,y1)=bright(o,b,.9); q=o.copy(); x,y,w,h=b
        if pl: col=o[y:y+h,1].copy(); col[10:]=col[9]
        else: col=ref[y:y+h,12]
        q[y:y+h,x:x+w]=col[:,None]
        C=tm(t,128,32,x1,y0,10,'E',lim-7,0,3 if len(t)==2 else 0,'r'); return un(lay(fl(q),C,W,shadow=(1,1,(0,20,30),.8,.6),glow=[((0,30,40),1.2,.7)],clip=b))
    G[n]=f
for k,L in PM.items():
    for i,t in enumerate(L,1):
        if t: par(f'tune/param/param_{k}_{i}',t,k=='pilot')
def mainm():
    o=src('main/mainmenu_btm00'); c=np.zeros((256,272,4),np.uint8); c[:,:256]=o; c[64:128,256:]=o[192:256,16:32]
    for b,t,al in(((8,17,102,19),'캠페인','l'),((180,78,88,19),'마이룸','r'),((8,145,86,19),'갤러리','l')):
        x,y,w,h=b; r=c[y:y+h,x:x+w]; m=r[...,:3].min(-1)>70
        if al=='l': sel=m
        ys,xs=np.where(r[...,:3].min(-1)>190); base=inp(c,b,m,2,4); C=tm(t,272,256,x+(xs.min() if al=='l' else xs.max()+1),y+ys.min(),14.5,'H',None,0,1,al); c=un(lay(fl(base),C,W,glow=[(W,2,.55)],clip=(x-4,y-3,w+6,h+6)))
    o=c[:,:256].copy(); o[192:256,16:32]=c[64:128,256:]; return o
G['main/mainmenu_btm00']=mainm
def times():
    o=src('common/times')
    # 제타
    x,y,w,h=(120,7,36,11); r=o[y:y+h,x:x+w].astype(int); m=(r[...,3]>40)&(r[...,0]>r[...,2]*.75); q=o.copy(); idx=nd.distance_transform_edt(np.pad(nd.binary_dilation(m,iterations=1),((y,128-y-h),(x,256-x-w))),return_distances=False,return_indices=True); q=o[idx[0],idx[1]]; 
    C=tm('기동전사',256,128,137.5,8.5,8.5,'E',33); o=un(lay(fl(q),C,W,out=((40,40,40),.6,.6)))
    b=(158,9,68,33); x,y,w,h=b; r=o[y:y+h,x:x+w].astype(int); m=(r[...,3]>8)&(r[...,1]<150); M=np.pad(nd.binary_dilation(m,iterations=2),((y,128-y-h),(x,256-x-w))); idx=nd.distance_transform_edt(M,return_distances=False,return_indices=True); q=o[idx[0],idx[1]]
    C=tm('건담',256,128,193,12.5,20,'H',62,.3,gap=6); o=un(lay(fl(q),C,(255,0,0),out=((60,0,0),1.2,.9),shadow=(1,1,(0,0,0),.6,.6)))
    # 역습의 샤아
    b=(150,50,48,9); m,(x0,y0,x1,y1)=bright(o,b,.5); r=o[50:59,150:198].astype(int); bl=(r[...,2]>r[...,0]+15); M=np.pad(nd.binary_dilation(bl,iterations=1),((50,69),(150,58))); q=o.copy(); idx=nd.distance_transform_edt(M,return_distances=False,return_indices=True); q=o[idx[0],idx[1]]; C=tm('기동전사 건담',256,128,174,50.5,7.5,'E',46,.15); o=un(lay(fl(q),C,(130,190,230)))
    b=(170,83,60,12); x,y,w,h=b; r=o[y:y+h,x:x+w].astype(int); m=(r[...,3]>10)&(r[...,:3].min(-1)>60); M=np.pad(nd.binary_dilation(m,iterations=1),((y,128-y-h),(x,256-x-w))); idx=nd.distance_transform_edt(M,return_distances=False,return_indices=True); q=o[idx[0],idx[1]]; C=tm('역습의 샤아',256,128,200,83.5,10,'E',57); o=un(lay(fl(q),C,W,out=((60,0,0),1,.8)))
    # 첫 건담: 세 조각을 세로로 이어 한 장으로
    c=np.concatenate([o[96:128,i*85:i*85+85] for i in range(3)],0)
    r=c.astype(int); teal=(r[...,3]>30)&(r[...,0]<110)&(r[...,1]>60)&(r[...,2]>80); yel=(r[...,3]>60)&(((r[...,0]>150)&(r[...,2]<130)));
    q=c.copy(); tm_=nd.binary_dilation(teal,iterations=1); ym=nd.binary_dilation(yel,iterations=2); ym[:16]=0
    ys,xs=np.where(teal); yy,yx=np.where(yel); wh=(r[...,3]>200)&(r[...,:3].min(-1)>225); idx=nd.distance_transform_edt(tm_|ym,return_distances=False,return_indices=True); q=c[idx[0],idx[1]]
    C=tm('기동전사',85,96,(xs.min()+xs.max())/2,ys.min(),6.5,'E',36,.15); q=un(lay(fl(q),C,(0,150,170)))
    C=tm('건담',85,96,(yx.min()+yx.max())/2+1,yy.min()+1,yy.max()-yy.min()-2,'H',yx.max()-yx.min()-2,.25,gap=3); q=un(lay(fl(q),C,(255,205,50),out=((200,30,20),1.3)))
    for i in range(3): o[96:128,i*85:i*85+85]=q[i*32:i*32+32]
    return o
G['common/times']=times
def ttl(n):
    def f():
        o=src(n); a=(98,153,125,16); b=(98,170,125,16); t='건담  더 3D 배틀'
        m,(x0,y0,x1,y1)=bright(o,b,.5); clear(o,a); C=tm(t,256,256,(x0+x1)/2,y0-.5-17,8.5,'E',116,.25,gap=1.4); o=un(lay(fl(o),C,W,glow=[(W,1.3,2.6)],clip=a))
        o=RT(o,b,t,font='E',ih=8.5,dy=0,shear=.25,gap=1.4,maxw=116,thr=.5)
        o=RT(o,(1,198,108,16),'©소츠·선라이즈',font='B',ih=11,al='l',out=((0,0,0),1.2,.8)); return RT(o,(110,198,62,16),'·MBS',font='B',ih=11,al='l',out=((0,0,0),1.2,.8))
    G[n]=f
ttl('title/title_01'); ttl('title/demo_bottom_01')
multi('opening/2d_op_00',[((323,244,186,32),'어디 한번'),((323,280,80,32),'볼까'),((413,280,96,32),'새로운'),((323,316,156,32),'건담의'),((323,352,186,32),'성능이란 것을')],font='M',ih=26,al='l')
multi('staffroll/staff_01',[((6,142,353,18),'Produced by  주식회사 반다이 남코 게임스')],font='B',ih=13,glow=[((90,150,220),1.5,1.2)])
# 임무 제목 --------------------------------------------------------------------
def titles():
    import trs; S,K,_=trs.code_ko(); b=open('exefs/code.bin','rb').read(); T={}
    for n in A_.names('data/menu/load/ti/m','.bctex'):
        k=n.split('/')[-1][:-6]
        for m in re.finditer(b'\0'+k.encode()+b'\0',b):
            v=(m.start()+1+0x100000).to_bytes(4,'little'); p=b.find(v)
            while p>=0 and k not in T:
                if p%4==0:
                    q=int.from_bytes(b[p-8:p-4],'little')-0x100000
                    if q in K: T[k]=re.sub('\u3000',' ',K[q])
                p=b.find(v,p+1)
    T['mu_061']='(임시) 특별 교습2'; return T
TI=titles()
def lt(k,t):
    n='load/ti/'+k
    def f():
        o=src(n); bg=o[60,480,:3].astype(int); d=np.abs(o[20:,:,:3].astype(int)-bg).max(-1); ys,xs=np.where(d>90); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min()+20,ys.max()+21
        red=k[:2] in('ms','mr'); col=np.median(o[20:][d>.9*d.max()][:,:3],0); b=o.copy(); b[20:,:]=(*bg,255); ih=min(33,y1-y0-2)
        C=tm(t,512,64,(x0+x1)/2,y0+(y1-y0-ih)/2,ih,'M' if red else 'B',378,0,2 if len(t)<9 else 0); return un(lay(fl(b),C,col,clip=(0,20,400,44)))
    G[n]=f
def ct(k,t):
    n='campaign/ti/cam_'+k
    def f():
        o=src(n); x0=bright(o,(0,0,256,32),.6)[1]; C=tm(t,256,32,(x0[0]+x0[2])/2 if x0[2]-x0[0]<240 else 128,x0[1]+(x0[3]-x0[1]-17)/2,17,'H',246,.2,1 if len(t)<12 else 0)
        b=np.zeros((32,256,4),np.float32); return un(lay(b,C,W,out=((20,22,30),1.1),shadow=(1.5,1.5,(0,0,0),.7,.9)))
    G[n]=f
for k,t in TI.items(): lt(k,t); ct(k,t)
# 작전 알림 -----------------------------------------------------------------------
C38={30:'공격목표확인',32:'적기확인',33:'적에이스출현',34:'적에이스확인',35:'방위실패',36:'이탈',37:'진입',38:'작전시간초과',39:'출현',40:'방위목표확인',41:'우군기도착',42:'우군기확인',44:'도달목표지점',45:'성공',46:'탈출',47:'파괴',48:'적섬멸',49:'회수완료',50:'목표지점도달',51:'전선이탈'}
def c38(n,t):
    def f():
        o=src(n); H,Wd=o.shape[:2]; m,(x0,y0,x1,y1)=bright(o,(0,0,Wd,H),.6); b=np.zeros((H,Wd,4),np.float32)
        for i,c in enumerate(t): b=lay(b,tm(c,Wd,H,i*38+18.5,y0+(y1-y0-24)/2,24,'H',30,.2),W,shadow=(1.2,1.2,(0,0,0),.6,.8),clip=(i*38,0,38,H))
        return un(b)
    G[n]=f
for k,t in C38.items(): c38(f'S:fesark/mm_ope{k}_j',t)
IW=dict(ope73='승리 조건 변경',ope_i301='도착',ope_i305='공격 목표 파괴 임박',ope_i306='방위 목표 이동 중',ope_i307='방위 목표 이탈 임박',ope_i308='우군기 대파',ope_i310='목표 지점',ope_i311='적 에이스기 대파',ope_i312='공격 목표 파괴',ope_i313='방위 목표 탈출',ope_w200='적기 출현',ope_w201='적 에이스 출현',ope_w202='목표 중파',ope_w203='방위 목표 피해 심각',ope_w204='공격 목표 이동 중',ope_w205='공격 목표 이탈 주의',ope_w206='목표 출현',ope_w208='경계경보 발령',ope_w209='목표 이탈',ope_w210='목표 파괴')
def iw(n,t,parts=None):
    def f():
        o=src(n); H,Wd=o.shape[:2]; b=np.zeros((H,Wd,4),np.float32); m,(x0,y0,x1,y1)=bright(o,(0,0,Wd,H),.5)
        if parts:
            cols=np.where((o[...,3]>100).any(0))[0]; g=np.diff(cols); i=int(np.argmax(g)); a,c=cols[i]+1,cols[i+1]
            return un(lay(lay(b,tm(parts[0],Wd,H,a,y0+(y1-y0-24)/2,24,'E',a-2,0,0,'r'),W),tm(parts[1],Wd,H,c,y0+(y1-y0-24)/2,24,'E',Wd-c-1,0,0,'l'),W))
        al='c' if x0>8 else 'l'; return un(lay(b,tm(t,Wd,H,(x0+x1)/2 if al=='c' else x0,y0+(y1-y0-24)/2,24,'E',Wd-x0-2 if al=='l' else 250,0,0,al),W))
    G[n]=f
for k,t in IW.items(): iw(f'S:fesark/mm_{k}_j',t)
iw('S:fesark/mm_ope_p_boei','방위'); iw('S:fesark/mm_ope_p_kogeki','공격')
iw('S:fesark/mm_ope_i302_j','',('앞으로','개')); iw('S:fesark/mm_ope_i309_j','',('앞으로','초')); iw('S:fesark/mm_ope_w207_j','',('앞으로','분'))
def two(n,t):
    """위: 또렷한 글자, 아래: 번진 글자. 칸 60px"""
    def f():
        o=src(n); H,Wd=o.shape[:2]; big=o[2:62]; m,(x0,y0,x1,y1)=bright(o,(0,2,Wd,60),.5); m,(a0,b0,a1,b1)=bright(o,(0,64,Wd,63),.5); ox=8 if len(t)==4 else 0; b=np.zeros((H,Wd,4),np.float32)
        q=o[64:127]; al=(o[2:62,:,3]).max()
        for i,c in enumerate(t):
            cx=ox+60*i+30; ih=48; y=(y0+y1-ih)/2
            b=lay(b,tm(c,Wd,H,cx,y,ih,'E',56),W,clip=(ox+60*i,2,60,60)); dy=(b0+b1)/2-(y0+y1)/2; dx=(a0+a1)/2-(x0+x1)/2
            C=tm(c,Wd,H,cx+dx,y+dy,ih,'E',56); b=lay(b,dil(C,1.5),W,glow=[(W,2,1.8)],clip=(0,64,Wd,63))
        return un(b)
    G[n]=f
two('S:fesark/mm_ope00_j','작전개시'); two('S:fesark/mm_ope09_j','작전성공'); two('S:fesark/mm_ope16_j','작전실패'); two('S:fesark/mm_ope84_j','작전속행'); two('S:fesark/mm_ope78_j','재개')
two('S:fesark_tu/mm_ope00_j','작전개시'); two('S:fesark_tu/mm_ope09_j','작전성공'); two('S:fesark_tu/mm_ope16_j','작전실패'); two('S:fesark_tu/mm_ope26_j','완료')
def one(n,c,gl):
    def f():
        o=src(n); H,Wd=o.shape[:2]; m,(x0,y0,x1,y1)=bright(o,(0,0,Wd,H),.5); b=np.zeros((H,Wd,4),np.float32); C=tm(c,Wd,H,(x0+x1)/2,(y0+y1)/2-21,42,'E',44); 
        return un(lay(b,dil(C,2) if gl else C,W,glow=[(W,3,1.8)] if gl else None))
    G[n]=f
for k,c in(('76_j_0','합'),('76_j_1','격'),('77_j_0','불')): one(f'S:fesark_tu/mm_ope{k}',c,0)
for k,c in(('76_jf_0','합'),('76_jf_1','격'),('77_jf_0','불')): one(f'S:fesark_tu/mm_ope{k}',c,1)
# 이름 입력판 ------------------------------------------------------------------------
def nameb():
    o=src('charmake/charmake_name'); kb=[l.split() for l in open('tr/keyboard.txt',encoding='utf8').read().splitlines() if l.strip()]
    blank=o[16:32,102:118].copy()
    for bx,L in((256,kb[0]),(0,kb[1])):
        for g,w in enumerate(L):
            for k,c in enumerate(w):
                x=bx+86*(g//6)+16*k; x=min(x,496); y=16*(g%6); o[y:y+16,x:x+16]=blank
    b=fl(o)
    for bx,L in((256,kb[0]),(0,kb[1])):
        for g,w in enumerate(L):
            for k,c in enumerate(w):
                if c=='_': continue
                x=bx+86*(g//6)+16*k; y=16*(g%6); b=lay(b,tm(c,512,256,x+7.7,y+2,11,'B'),(235,240,245))
    o=un(b)
    for x,w,t in((0,51,'가~시'),(67,51,'신~희'),(134,51,'영문'),(201,51,'기타'),(256,48,'결정')):
        bx=(x+4,202,w-8,11); y=202
        o[y:y+11,x+4:x+w-4]=o[y:y+11,x+2:x+3]; o=un(lay(fl(o),tm(t,512,256,x+w/2-.3,202.3,10.5,'E',42,0,3 if t in('영문','기타','결정') else 0),W,out=((0,0,0),1.1,.8)))
    return o
G['charmake/charmake_name']=nameb
# 로딩 인물 --------------------------------------------------------------------------
PN=dict(am1='아무로 레이',ema='에마 신',fay='화 유이리',kmi='카미유 비단',qtr='크와트로 바지나',ra0='레코아 론드',amr='아무로 레이',hyt='하야토 코바야시',kai='카이 시덴',am2='아무로 레이',has='하사웨이 노아',kra='케라 수',ch1='샤아 아즈나블',gyu='규네이 거스',que='퀘스 에어',btk='브란 블루타크',jld='제리드 메사',ra1='레코아 론드',rma='로자미아 바탐',sra='사라 자비아로프',src='팝티머스 시로코',yzn='야잔 게이블',hmn='하만 칸',bng='버나지 링크스',fft='풀 프론탈',chr='샤아 아즈나블',dzl='도즐 자비',gia='가이아',lra='라라아 슨',mqv='마 쿠베',rnb='란바 랄')
PN['for']='포우 무라사메'
ON=dict(vann='앤 프리베리',veln='엘렌 로슈필',vhoa='호아 블랑셰',vkgk='여성 병사',vmiu='미유 타키자와',vner='노엘 앤더슨',vyki='유우키 나카사토')
VP=[n.split('/')[-1][:-6] for n in A_.names('data/menu/load/ch_vp','.bctex')]
_bg={}
def vpbg():
    if 'p' not in _bg:
        a=np.stack([src('load/'+n)[:240,:400,:3] for n in VP]).astype(int); bad=(a[...,2]<140)|(a[...,2]-a[...,0]<50); a[bad]=999; m=a.sum(-1).argmin(0)
        _bg['p']=np.take_along_axis(a,m[None,...,None],0)[0]
    return _bg['p']
AN=np.deg2rad(31.2)
def vp(n):
    def f():
        o=src('load/'+n); r=o[:240,:400].astype(int); yy,xx=np.mgrid[:240,:400]; u=xx*np.cos(AN)-yy*np.sin(AN); v=yy*np.cos(AN)+xx*np.sin(AN)
        bg=vpbg(); ok=bg[...,0]<900; band=(v>116.5)&(v<140.5)&(xx<190)&ok; m=band&(r[...,0]>120)&(r[...,2]>195)&(r[...,0]-bg[...,0]>35); u0=np.percentile(u[m&(v>120)],.7)
        M=nd.binary_dilation(m,iterations=2)&band; o[:240,:400,:3][M]=bg[M]
        # 기울인 글자
        t=PN[n[-3:]]; Q=tm(t,420,60,60,20,17,'E',None,.12,1.6,'l'); c,s_=np.cos(AN),np.sin(AN)
        # 글자판 (px,py) -> 화면: u=u0+(px-60), v=vc+(py-27.75)
        A=np.array([[c,s_],[-s_,c]]); vc=(VB[0]+VB[1])/2-.3; off=A@np.array([u0-60,vc-28.5]); MM=np.hstack([A,(off*Z).reshape(2,1)])
        C=cv2.warpAffine(Q,MM,(512*Z,256*Z),flags=cv2.INTER_AREA); return un(lay(fl(o),C,(214,228,246),clip=(0,0,400,240)))
    G['load/'+n]=f
VB=(119,139)
for n in VP: vp(n)
def opbg():
    if 'o' not in _bg:
        k=src('load/ch_vkgk')[...,:3].copy(); best=min(range(77,100),key=lambda d:np.abs(k[156:161,322:398].astype(int)-k[156:161,322-d:398-d]).sum()); k[158:184,320:400]=k[158:184,320-best:400-best]; _bg['o']=k
    return _bg['o']
def chop(n):
    def f():
        o=src('load/ch_'+n); r=o[...,:3].astype(int); bg=opbg(); m=np.zeros(r.shape[:2],bool); m[158:184,222:400]=(r[158:184,222:400,1]<195)&(r[158:184,222:400,0]>225); x0=np.where(m.any(0))[0][0]-3
        o[158:184,max(x0,226):400,:3]=bg[158:184,max(x0,226):400]
        C=tm(ON[n],512,256,394,164,13.5,'B',None,0,.8,'r'); P=(255,120,226); return un(lay(fl(o),C,W,out=(P,1.5,.95),glow=[(P,1.6,1.1)],clip=(0,0,400,240)))
    G['load/ch_'+n]=f
OA=dict(vann=(1.015,133.735,-12.259),veln=(1.072,126.81,-23.457),vhoa=(.992,137.008,-9.934),vkgk=(1.029,132.582,-15.952),vmiu=(1.038,131.739,-17.35),vner=(1.006,136.434,-13.53),vyki=(1.024,133.787,-15.425))
def gpop(n):
    def f():
        o=src('gallery/pilot/'+n); b=(130,192,265,31); x,y,w,h=b; r=o[y:y+h,x:x+w].astype(int); gr=n in('vann','vkgk','vyki'); mn=r[...,:3].min(-1); m=mn>205; ys,xs=np.where(m); cx=x+(np.percentile(xs,.5)+np.percentile(xs,99.5))/2
        d=(r[...,1]-r[...,2]>25)&(r[...,1]>150) if gr else (r[...,0]>200)&(r[...,1]>90)&(r[...,0]-r[...,1]>12)
        d&=nd.binary_dilation(m,iterations=4); M=np.zeros((256,512),bool); M[y:y+h,x:x+w]=nd.binary_dilation(m,iterations=5); q=o.copy(); k,tx,ty=OA[n]; a=cv2.warpAffine(src('load/ch_'+n)[:240,:400,:3].copy(),np.float32([[k,0,tx],[0,k,ty]]),(512,256),borderValue=(255,255,255)).astype(int)
        body=~((a[...,0]>232)&(a[...,2]>170)); body[240:]=0; body[int(238*k+ty):]=0; o[...,:3][M&body]=a[M&body]; rest=M&~body; o=inp(o,b,rest[y:y+h,x:x+w],0,4) if 0 else o
        c_=np.median(q[186:236,372:396].reshape(-1,4),0)[:3]; c2=np.median(q[196:200,60:66].reshape(-1,4),0)[:3]
        if rest.any():
            RM=(rest*255).astype(np.uint8); o=o.copy(); o[...,:3]=cv2.inpaint(o[...,:3].copy(),RM,4,cv2.INPAINT_TELEA)
        P=(150,215,70) if gr else (240,110,120); wd=np.percentile(xs,99.5)-np.percentile(xs,.5); t=ON[n]; f_=F('M',800); em=f_.getlength(t)/ (f_.getbbox('한')[3]-f_.getbbox('한')[1])*19.5; C=tm(t,512,256,cx,197.5,19.5,'M',None,.25,min(4,max(0,(wd*.86-em)/(len(t)-1)))); return un(lay(fl(o),C,W,out=(P,1.3,.9),glow=[(P,2,1.6)],clip=(0,0,400,240)))
    G['gallery/pilot/'+n]=f
for n in ON: chop(n); gpop(n)
# 전술 지침서 -------------------------------------------------------------------------
DT={'01':[(10,12,'신병들에게 바친다'),(80,13,'·먼저 적을 발견하면 「R 버튼」으로 록온하자!'),(102,13,'  그다음 「A 버튼」으로 사격 공격, 이것이 전투의 기본이다.'),(140,13,'·미션을 클리어하면 획득한 튠 포인트로 기체를 강화하자.'),(161,13,'  처음엔 약한 기체라도 강화해 나가면 몰라볼 만큼 강해진다!!'),(228,12,'이상, 제군의 건투를 빈다!')],
'02':[(10,12,'베테랑 병사들에게 바친다'),(81,13,'·SP 게이지가 1개분 모이면 「X 버튼 + A 버튼」을 함께 눌러'),(102,13,'  각 기체 고유의 강력한 「SP 어택」을 발동할 수 있다!'),(140,13,'·메뉴에서 「EASY, NORMAL, HARD」의 3종류'),(161,13,'  난이도를 고를 수 있으니, 실력에 맞는 난이도를 고르면 좋다.'),(228,12,'이상, 제군의 더 큰 전과를 기대한다!')],
'03':[(10,12,'에이스 파일럿들에게 바친다'),(81,13,'·격투 연속 공격을 익혀서 더욱 화려한 전투를 펼쳐 보자!'),(102,13,'  「전진 스텝 격투」→「격투 2단」→「차지 격투」→「SP 어택」'),(140,13,'·「스텝」→「점프」→「스텝」으로 더욱 빠르게 이동할 수 있다!'),(180,13,'·「★ACE」가 붙은 적은 「SP 어택」을 쓰므로 주의하라!'),(228,12,'이상, 제군이 뉴타입으로 각성할 날은 머지않았다')]}
BL=(0,96,255)
def guide(k):
    def f():
        o=src('load/d_'+k); b=None
        L=[((0,max(0,c-11),400,22 if c>11 else 18),t,h) for c,h,t in DT[k]]+[((258,18,90,26),'전술 지침서',19)]; todo=[]
        for bx,t,h in L:
            x,y,w,hh=bx; r=o[y:y+hh,x:x+w].astype(int); m=(r[...,:3].min(-1)>150)&(r[...,2]>215); near=nd.gaussian_filter(((r[...,2]-r[...,0])>90).astype(float),3)>.18; m&=near; ys,xs=np.where(m); lab,q=nd.label(m,np.ones((3,3)))
            todo.append((bx,t,h,0,0)); o=inp(o,bx,m,2,3)
        B=fl(o)
        for (x,y,w,hh),t,h in [(a[0],a[1],a[2]) for a in todo]: pass
        for bx,t,h,x0,x1 in todo:
            c=bx[1]+11 if bx[1] else 10; right=bx[1]>210; ind=t.startswith('  '); t2=t.strip(); ih=h-1.5
            if h==19: C=tm(t2,512,256,(260+348)/2,31-9.5,19,'H',87,minc=.4)
            elif right: C=tm(t2,512,256,394,c-ih/2,ih,'B',330,0,0,'r')
            elif bx[1]<5: C=tm(t2,512,256,17,c-ih/2,ih,'B',330,0,0,'l')
            else: C=tm(t2,512,256,13 if ind else 6,c-ih/2,ih,'B',378 if ind else 386,0,0,'l')
            B=lay(B,C,W,out=((60,150,255),.9,.8),glow=[(BL,2.6,2.2)],clip=(0,0,400,240))
        return un(B)
    G['load/d_'+k]=f
for k in DT: guide(k)
# 갤러리 축소 그림 ---------------------------------------------------------------------
def small(k):
    n='gallery/loading/v_'+k; big='load/'+k
    def f():
        o=src(n); a=G[big](); q=src(big); w,h=SW,SH_; t=cv2.resize(a[:240,:400,:3].copy(),(w,h),interpolation=cv2.INTER_AREA).astype(int); u=cv2.resize(q[:240,:400,:3].copy(),(w,h),interpolation=cv2.INTER_AREA).astype(int)
        d=np.abs(t-u).max(-1)>6; r=o[:h,:w,:3]; r[d]=np.clip(r[d]+(t-u)[d],0,255); return o
    G[n]=f
SW,SH_=73,44
for n in VP+['ch_'+k for k in ON]+['d_'+k for k in DT]: small(n)
def ko(n):
    f=G.get(n); return Image.fromarray(f(),'RGBA') if f else None
def _enc(a):
    n,old=a; r=G[n](); h=hashlib.md5(r.tobytes()).digest()
    return n,h,(old[1] if old and old[0]==h else etcenc.encode(raw(n),r))
def _init():
    import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
C_='_pics.bin'
def key(): return hashlib.md5(b''.join(open(p,'rb').read() for p in(os.path.abspath(__file__),'tr/keyboard.txt'))+repr(sorted(TI.items())).encode()).hexdigest()
def make():
    """그려서 저장. 화소가 그대로인 그림은 다시 압축하지 않는다"""
    old=pickle.load(open(C_,'rb'))[1] if os.path.exists(C_) else {}
    from concurrent.futures import ProcessPoolExecutor as E
    with E(6,initializer=_init) as p: R={n:(h,e) for n,h,e in p.map(_enc,[(n,old.get(n)) for n in G],chunksize=8)}
    pickle.dump((key(),R),open(C_,'wb')); print('새로 압축',sum(old.get(n,(0,))[0]!=R[n][0] for n in R))
def apply(CH,out):
    if not os.path.exists(C_) or pickle.load(open(C_,'rb'))[0]!=key():
        import subprocess; subprocess.run([sys.executable,'scripts/pics.py'],check=True)
    R=pickle.load(open(C_,'rb'))[1]
    for n,(h,e) in R.items():
        q=path(n)[1]; assert len(e)==len(raw(n)),n; CH['script' if n[:2]=='S:' else 'all'][q]=e
    print('그림',len(R),'장')
if __name__=='__main__': make()
