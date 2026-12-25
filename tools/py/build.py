"""전체 빌드 -> _rb/romfs(바뀐 파일만), _rb/exefs"""
import sys,os,re,json,struct,shutil,bisect
sys.path.insert(0,'scripts')
import trs,fes,fontadd,apkw
from pk import P
from trs import rd
JP=trs.JP; OUT='_rb'; shutil.rmtree(OUT,ignore_errors=True); os.makedirs(OUT+'/romfs/data/font'); os.makedirs(OUT+'/exefs')
B=0x100000; used=set(); SRC=open('exefs/code.bin','rb').read(); code=bytearray(SRC)
CH={'all':{},'script':{}}
def note(t): used.update(t); return t
# 1) code.bin ------------------------------------------------------------
S,K,miss=trs.code_ko(); N=trs.names(); import refit; refit.refit(S,K)
INST=lambda o:0x1e7440<=o<0x1ef000   # 구조체 안에 든 이름(고정 칸)
refs={}
for i in range(0,len(SRC)&~3,4):
    v=struct.unpack_from('<I',SRC,i)[0]-B
    if 0x7d000<=v<0x28b000: refs.setdefault(v,[]).append(i)
KB=(0x23c50c,0x23c50c+4*180)
# 진짜 꼬리 참조가 있는 자료 구역(글자 자료가 우연히 주소처럼 보이는 곳은 뺀다)
real=lambda l:any(a<=l<b for a,b in((0x1de000,0x1e5000),(0x257000,0x25d000),(0x20c7f8,0x20c800),(0x23c500,0x23cb34),(0x23ef34,0x23ef38),(0x26e800,0x26e900)))
free=[]; items=[]; tails=[]; cnt=0
for o,k in sorted(K.items()):
    raw=S[o].encode(); note(k); x=k.encode()
    if INST(o):
        e=o+len(raw)
        while SRC[e]==0 and e-o<48: e+=1
        assert len(x)<e-o,(hex(o),k,e-o); code[o:e]=x+bytes(e-o-len(x)); continue
    if o not in refs: assert len(x)<=len(raw); code[o:o+len(raw)]=x+bytes(len(raw)-len(x)); continue  # adr로 읽는 글
    items.append((x+b'\0',refs[o])); free.append([o,o+len(raw)+1])
    for q in range(o+1,o+len(raw)):
        if q in refs and (SRC[q]&0xc0)!=0x80:
            L=[l for l in refs[q] if real(l) and not KB[0]<=l<KB[1]]
            if not L: continue
            t=S[o].encode()[q-o:].decode()
            if t[:3]=='ミーバ' or t[0]=='ュ': continue  # 우연히 주소처럼 보이는 값
            if t in N: kt=N[t]
            elif t in ('BWS') or len(t)==1: kt=t
            else: kt=TAIL[t] if t in (TAIL:={'地球連邦軍':'지구연방군','ネオ・ジオン':'네오 지온','エゥーゴ':'에우고','ティターンズ':'티탄즈','アクシズ':'액시즈','ビット':'비트','ムサイ':'무사이','ソロモン':'솔로몬','コロニー':'콜로니','ア・バオア・クー':'아 바오아 쿠','スキウレ':'스키우레','シャクルズ':'셔클즈','バストライナー':'버스트 라이너','ベースジャバー':'베이스 자바','ゲター':'게터','時間':'시간','砲台':'포대','敵機を殲滅せよ':'적기를 섬멸하라','地雷':'지뢰','宙域':'우주 공역','月面':'달 표면','ジオン':'지온'}) else None
            if kt is None: print('꼬리 번역 없음',repr(t),hex(q),[hex(l) for l in L]); 1/0
            note(kt); items.append((kt.encode()+b'\0',L)); tails.append((t,kt))
# 글자표가 쓰는 꼬리(원문 구간 안)도 새로 채운다
kb=open('tr/keyboard.txt',encoding='utf8').read().split()  # 두 쪽, 쪽마다 5글자 묶음 18개(블록1 여섯 줄, 블록2, 블록3)
SP='　'
for pg in range(2):
    G=kb[pg*18:pg*18+18]; assert len(G)==18 and all(len(g)==5 for g in G),(pg,G)
    for b in range(3):
        for r in range(6):
            for c in range(5):
                l=KB[0]+4*(pg*90+r*15+b*5+c); g=G[b*6+r][c]; g=SP if g=='_' else g
                note(g); items.append((g.encode()+b'\0',[l]))
free.sort(); m=[free[0]]
for a,e in free[1:]:
    if a<=m[-1][1]: m[-1][1]=max(m[-1][1],e)
    else: m.append([a,e])
for a,e in m: code[a:e]=bytes(e-a)
fr=m; pool={}
items.sort(key=lambda x:-len(x[0]))
def alloc(x):
    if x in pool: return pool[x]
    best=None
    for f in fr:
        r=f[1]-f[0]
        if r>=len(x) and (best is None or r<best[1]-best[0]): best=f
        if r==len(x): break
    assert best,('자리 부족',x.decode())
    a=best[0]; code[a:a+len(x)]=x; best[0]+=len(x); pool[x]=a; return a
for x,L in items:
    a=alloc(x)
    for l in L: struct.pack_into('<I',code,l,a+B)
print('코드 글',len(K),'꼬리',tails,'남은 자리',sum(e-a for a,e in fr),'빠짐',miss)
open(OUT+'/exefs/code.bin','wb').write(code)
# 2) FES ----------------------------------------------------------------
J=list(json.load(open('fes_jp.json',encoding='utf8'))); F={J[int(l.split('|',1)[0])]:l.split('|',1)[1].replace('\\n','\n') for l in rd('tr/fes_ko.txt')}
s=P('script'); nf=0
for n in s.names('','.fes'):
    d=s[n]; o=bytearray(d); p,=struct.unpack_from('<H',d,18)
    for q,t in fes.strs(d):
        if not JP.search(t): continue
        k=note(F[t]).encode(); L=len(t.encode())
        if len(k)<=L: o[q:q+L]=k+bytes(L-len(k))
        else:
            r=[i for i in range(0,p-1,2) if struct.unpack_from('<H',d,i)[0]==q-p]; assert len(r)==1
            if o[-1]: o.append(0)
            struct.pack_into('<H',o,r[0],len(o)-p); o+=k+b'\0'; o[q:q+L]=bytes(L)
    if bytes(o)!=d: CH['script'][n]=bytes(o); nf+=1
print('FES',nf)
# 3) CSV ----------------------------------------------------------------
csvfix=lambda t:note(re.sub('"([^"]*)"','“\\1”',t).replace(',','‚'))
ML=dict(l.split('|',1) for l in rd('tr/menu_list.txt')); MK=dict(l.split('|',1) for l in rd('tr/menu_ko.txt'))
mj={ML[i]:k for i,k in MK.items()}; T={}
for e in json.load(open('tr/menu_jp.json',encoding='utf8')):
    if e['jp'] in mj: T[e['id']]=(e['jp'],mj[e['jp']])
gj={e['id']:e['jp'] for e in json.load(open('tr/gal_jp.json',encoding='utf8'))}
for l in rd('tr/gal_ko.txt'):
    i,k=l.split('|',1); T[i]=(gj[i],k)
import bcfnt
_f=bcfnt.parse(open('romfs/data/font/font_m_12x12.bcfnt','rb').read()); _w=next(v for v in _f.values() if isinstance(v,dict) and v is not _f['cmap_d'])
def wd(t): return sum(13 if '가'<=c<='힣' else 6 if c==' ' else _w[_f['cmap_d'].get(ord(c),0)][2]+2 for c in t)
LIM={'gallery_ms.csv:7':(236,9),'gallery_arms.csv:7':(232,10),'gallery_pilot.csv:11':(376,4)}
def fit(k,t):
    """원문 글상자 폭을 넘는 줄은 끝 낱말을 다음 줄로 넘긴다"""
    if k not in LIM: return t
    m,n=LIM[k]; L=t.split('\\n'); i=0
    while i<len(L):
        mv=[]
        while wd(L[i])>m: a,_,z=L[i].rpartition(' '); L[i]=a; mv.insert(0,z)
        if mv:
            if L[i].endswith('.') or i+1>=len(L) or mv[-1].endswith('.'): L.insert(i+1,' '.join(mv))
            else: L[i+1]=' '.join(mv)+' '+L[i+1]
        i+=1
    if len(L)>n:   # 처음부터 다시 채운다
        L=['']
        for w in t.replace('\\n',' ').split():
            if wd((L[-1]+' '+w).strip())<=m: L[-1]=(L[-1]+' '+w).strip()
            else: L.append(w)
    if len(L)>n: print('줄 넘침',k,len(L),n,t)
    return '\\n'.join(L)
a=P('all'); done=0
for n in a.names('data/menu/text/','.csv'):
    d=a[n]; bom=d[:3]==b'\xef\xbb\xbf'; L=d.decode('utf-8-sig').split('\r\n'); f=n.rsplit('/',1)[1]
    for i,l in enumerate(L):
        c=l.split(',')
        for j in range(len(c)):
            w=T.get(f'{f}:{i}:{j}')
            if w: assert w[0]==c[j],(f,i,j); c[j]=csvfix(fit(f'{f}:{j}',w[1])); done+=1; assert 'chrono' not in f or len(c[j].replace('\\n','\n').encode())<160,(c[j],)
        L[i]=','.join(c)
    x=(b'\xef\xbb\xbf' if bom else b'')+'\r\n'.join(L).encode()
    if x!=d: CH['all'][n]=x
print('CSV',done,'/',len(T))
nl=0; un=set()
for n in s.names('','.csv')+a.names('data/locate','.csv'):
    q=s if n in s.w else a; d=q[n]
    try: t=d.decode('utf8')
    except UnicodeDecodeError: continue
    L=t.split('\n')
    for i,l in enumerate(L):
        c=l.split(',')
        for j,v in enumerate(c):
            r=v.strip('\r')
            if JP.search(r):
                if r in N: c[j]=v.replace(r,csvfix(N[r])); nl+=1
                else: un.add(r)
        L[i]=','.join(c)
    x='\n'.join(L).encode()
    if x!=d: CH['script' if q is s else 'all'][n]=x
print('배치 CSV',nl,'번역 없음',un)
# 4) 그림 ----------------------------------------------------------------
if os.path.exists('scripts/pics.py'):
    import pics; pics.apply(CH,OUT+'/romfs')
import kabe; CH['effect']={kabe.N:kabe.make()}
# 5) 글꼴 ----------------------------------------------------------------
need={c for c in used if ord(c)>0x20}
keep=set(open('codejp.txt',encoding='utf8').read()+open('csvs.txt',encoding='utf8').read()+open('fes_jp.json',encoding='utf8').read())
for k in fontadd.CFG:
    x,c=fontadd.add(k,need,keep); open(f'{OUT}/romfs/data/font/font_m_{k}.bcfnt','wb').write(x); print('글꼴',k,len(x),'새 글자',len(c),'한글 아닌 것',[z for z in c if not '가'<=z<='힣'])
# 6) 팩 -----------------------------------------------------------------
apkw.write({k:v for k,v in CH.items() if v},OUT+'/romfs/data/pack')
# 7) 홈 메뉴 제목 ---------------------------------------------------------
d=bytearray(open('exefs/icon.icn','rb').read())
for i in range(2):
    o=8+512*i
    for off,n in((0,128),(128,256)): e='건담 더 3D 배틀'.encode('utf-16le'); d[o+off:o+off+n]=e+bytes(n-len(e))
open(OUT+'/exefs/icon.icn','wb').write(d)
# 8) HOME 배너 ------------------------------------------------------------
import subprocess; subprocess.run([sys.executable,'scripts/banner.py'],check=True)
