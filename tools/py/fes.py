import sys,re;sys.path.insert(0,'scripts')
from pk import *
JP=re.compile('[\u3040-\u30ff\u3400-\u9fff\uff00-\uffef]')
def strs(d):
    """문자열 풀: (오프셋,문자열)"""
    p=struct.unpack_from('<H',d,18)[0]; out=[]
    while p<len(d):
        e=d.find(b'\0',p); e=len(d) if e<0 else e
        out.append((p,d[p:e].decode('utf8'))); p=e+1
    return out
if __name__=='__main__':
    import collections,json
    s=P('script'); U=collections.OrderedDict()
    for n in s.names('','.fes'):
        for o,t in strs(s[n]):
            if JP.search(t): U.setdefault(t,[]).append(n[12:-4])
    json.dump(U,open('fes_jp.json','w',encoding='utf8'),ensure_ascii=False,indent=0)
    print(len(U),sum(map(len,U)))
