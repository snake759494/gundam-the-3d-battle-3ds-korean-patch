"""줄 폭 검사: 12px 글꼴 실제 폭으로 메뉴/갤러리/FES/코드 글의 가장 긴 줄을 잰다. 원문 폭과 견준다"""
import sys,json,re;sys.path.insert(0,'scripts')
import bcfnt,trs
def width(fp):
    f=bcfnt.parse(open(fp,'rb').read()); cm,wd=f['cmap_d'],next(v for k,v in f.items() if isinstance(v,dict) and v is not f['cmap_d'])
    return lambda s:sum((wd[cm.get(ord(c),0)][2] if cm.get(ord(c),0) in wd else 12) for c in s)+2*len(s)
K=width('_rb/romfs/data/font/font_m_12x12.bcfnt'); J=width('romfs/data/font/font_m_12x12.bcfnt')
if __name__=='__main__':
    ML=dict(l.split('|',1) for l in trs.rd('tr/menu_list.txt')); MK=dict(l.split('|',1) for l in trs.rd('tr/menu_ko.txt')); mj={ML[i]:k for i,k in MK.items()}; G={}
    for e in json.load(open('tr/menu_jp.json',encoding='utf8')):
        if e['jp'] in mj: G.setdefault(e['id'].split(':')[0]+':'+e['id'].split(':')[2],[]).append((e['id'],e['jp'],mj[e['jp']]))
    gj={e['id']:e['jp'] for e in json.load(open('tr/gal_jp.json',encoding='utf8'))}
    for l in trs.rd('tr/gal_ko.txt'):
        i,k=l.split('|',1); G.setdefault(i.split(':')[0]+':'+i.split(':')[2],[]).append((i,gj[i],k))
    S,C,_=trs.code_ko(); G['code']=[(hex(o),S[o].replace('\n','\\n'),C[o].replace('\n','\\n')) for o in C]
    mx=lambda W,t:max(W(x) for x in t.split('\\n'))
    for g,L in G.items():
        a=max(mx(J,j) for _,j,k in L); b=max(L,key=lambda e:mx(K,e[2])); n=max(e[1].count('\\n') for e in L); over=[(e[0],mx(K,e[2]),e[2][:40]) for e in L if mx(K,e[2])>a or e[2].count('\\n')>n]
        print(g,len(L),'원문최대',a,'한글최대',mx(K,b[2]),'원문줄',n+1,'넘침',len(over),over[:6] if g!='code' else '')
    if 'code' in sys.argv:
        for o,j,k in G['code']:
            if mx(K,k)>max(60,mx(J,j)*1.12): print(o,mx(J,j),mx(K,k),j[:30],'|',k[:40])
