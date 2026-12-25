"""기체 설명(0x22f000~0x2337ff): 264px 를 넘는 줄 끝 낱말을 다음 줄로"""
import bcfnt
f=bcfnt.parse(open('romfs/data/font/font_m_12x12.bcfnt','rb').read()); w=next(v for v in f.values() if isinstance(v,dict) and v is not f['cmap_d'])
wd=lambda t:sum(13 if '가'<=c<='힣' else 6 if c==' ' else w.get(f['cmap_d'].get(ord(c),0),(0,0,12))[2]+2 for c in t)
def refit(S,K,M=264):
    for k in S:
        if not(0x22f000<=k<0x233800 and '\n' in S[k]) or k not in K: continue
        L=K[k].split('\n')
        if max(map(wd,L))<=M: continue
        n=max(4,S[k].count('\n')+1); i=0
        while i<len(L):
            mv=[]
            while wd(L[i])>M: a,_,z=L[i].rpartition(' '); L[i]=a; mv.insert(0,z)
            if mv:
                if i+1<len(L): L[i+1]=' '.join(mv)+' '+L[i+1]
                else: L.append(' '.join(mv))
            i+=1
        if len(L)>n:
            q=' '.join(K[k].split()).split(); L=['']
            for x in q:
                if wd((L[-1]+' '+x).strip())<=M: L[-1]=(L[-1]+' '+x).strip()
                else: L.append(x)
        if len(L)>n: print('기체 설명 줄 넘침',hex(k),L)
        K[k]='\n'.join(L)
if __name__=='__main__':
    import sys;sys.path.insert(0,'scripts'); import trs
    S,K,_=trs.code_ko(); O=dict(K); refit(S,K)
    for k in K:
        if K[k]!=O[k]: print(hex(k),K[k].replace('\n',' / '))
