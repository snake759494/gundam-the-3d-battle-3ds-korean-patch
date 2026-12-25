"""원본에서 일본어 대조표를 되살린다: python scripts/restore.py ../저장소/text"""
import sys,json,hashlib,shutil,os,subprocess;sys.path.insert(0,'scripts')
from pk import P
D=sys.argv[1].rstrip('/')+'/'; os.makedirs('tr',exist_ok=True)
H=lambda t:hashlib.sha1(t.encode()).hexdigest()[:12]
rd=lambda n:[l.rstrip('\n') for l in open(D+n,encoding='utf8') if l.strip('\n')]
for f in('code_ko','fes_ko','gal_ko','menu_ko','keyboard','pilots'): shutil.copy(D+f+'.txt','tr/')
b=open('exefs/code.bin','rb').read(); C=set(); L=[]
for l in rd('code_offsets.txt'):
    o=int(l,16); t=b[o:b.index(b'\0',o)].decode('utf8'); L.append(f'0x{o:x} {t!r}'); C|={t,t.strip()}
open('codejp.txt','w',encoding='utf8').write('\n'.join(L)+'\n')
A=P('all'); S=P('script'); cell={}; allcsv=''
for p in(A,S):
    for n in p.names('','.csv'):
        try: t=p[n].decode('utf-8-sig')
        except UnicodeDecodeError: continue
        allcsv+=t; f=n.rsplit('/',1)[1]
        for i,l in enumerate(t.split('\n')):
            for j,c in enumerate(l.rstrip('\r').split(',')):
                C.add(c)
                if p is A and '/menu/text/' in n: cell[f'{f}:{i}:{j}']=c
open('csvs.txt','w',encoding='utf8').write(allcsv)
for k in('menu','gal'): json.dump([{'id':i,'jp':cell[i]} for i in rd(k+'_ids.txt')],open(f'tr/{k}_jp.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
subprocess.run([sys.executable,'scripts/fes.py'],check=True)
C|=set(json.load(open('fes_jp.json',encoding='utf8'))); 
for t in list(C):
    for s in('/','・',' '): C|=set(t.split(s))
K={H(t):t for t in C}; out=[]; miss=[]
for l in rd('names.txt'):
    a,k=l.split('=',1)
    if len(a)==12 and all(c in '0123456789abcdef' for c in a):
        if a not in K: miss.append(l); continue
        a=K[a]
    out.append(a+'='+k)
open('tr/names.txt','w',encoding='utf8').write('\n'.join(out)+'\n')
open('tr/menu_list.txt','w',encoding='utf8').write('\n'.join(i+'|'+(cell[v] if not v.startswith('H') else K[v[1:]]) for i,v in (l.split('|',1) for l in rd('menu_list.txt')))+'\n')
print('이름',len(out),'못 찾음',miss)
