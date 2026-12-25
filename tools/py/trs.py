"""번역 자료 읽기. JP->KO 공통 사전과 오프셋별 번역"""
import re,json
JP=re.compile('[\u3040-\u30ff\u3400-\u9fff\uff00-\uffef]')
rd=lambda p:[l.rstrip('\n') for l in open(p,encoding='utf8') if l.strip('\n')]
def names():
    N={}
    for l in rd('tr/names.txt'):
        a,b=l.split('=',1); N[a]=b
    return N
def code_strings():
    S={}
    for l in rd('codejp.txt'):
        o,t=l.split(' ',1); S[int(o,16)]=eval(t)
    return S
GEN=[('連邦','연방'),('ネオジオン','네오지온'),('ジオン','지온'),('エゥーゴ','에우고'),('ティターンズ','티탄즈'),('アクシズ','액시즈'),('ロンドベル','론드벨'),('男','남'),('女','여'),('新型','신형'),('旧型','구형')]
def code_ko():
    S=code_strings(); N=names(); K={}
    P=rd('tr/pilots.txt'); 
    for i,p in enumerate(P):
        o=0x1ea4f0+i*0x4c; K[o]=p; N.setdefault(S[o].strip(),p)
    C={int(l.split('|',1)[0],16):l.split('|',1)[1].replace('\\n','\n') for l in rd('tr/code_ko.txt')}
    bad=[hex(o) for o in C if o not in S]; assert not bad,bad
    miss=[]
    for o,t in S.items():
        if o<0x1de000 and o not in C: continue
        if o in C: K[o]=C[o]
        elif o in K: pass
        elif t.strip() in N: K[o]=N[t.strip()]
        elif re.fullmatch(r'\d\d.+[男女][A-D][新旧]型',t):
            for a,b in GEN: t=t.replace(a,b)
            K[o]=t
        elif len(t)>1: miss.append((hex(o),t))
    return S,K,miss
if __name__=='__main__':
    S,K,miss=code_ko(); print(len(K),'빠짐',len(miss)); print(miss[:80])
    for o,k in K.items():
        a,b=len(S[o].encode()),len(k.encode())
        if b>a: print('김',hex(o),a,b,repr(k)[:70])
        if S[o].count('\n')!=k.count('\n'): print('줄수',hex(o),repr(k)[:60])
        if re.findall('%[sdu]',S[o])!=re.findall('%[sdu]',k): print('서식',hex(o))
