"""조작: python scripts/g.py 이름 명령... ; 명령: A B X Y UP.. START / A*5 / t120,200(터치) / w2(초) / s(화면) / A+0.5(누름시간) / save1 load1
화면은 _view/이름_n.png 를 모아 _view/이름.png 한 장"""
import sys,time,os;sys.path.insert(0,'scripts')
from rpc import R
from PIL import Image
os.makedirs('_view',exist_ok=True)
r=R()
def shot(p='_view/_t.png'): 
    r.save_screenshot(os.path.abspath(p)); return Image.open(p).convert('RGB').copy()
def press(b,t=.1,w=.45): r.set_input(buttons=tuple(b.split('&')));time.sleep(t);r.set_input();time.sleep(w)
def touch(x,y,t=.12,w=.5): r.set_input(touch=(x,y));time.sleep(t);r.set_input();time.sleep(w)
if __name__=='__main__':
    n=sys.argv[1]; I=[]
    for c in sys.argv[2:]:
        if c=='s': I.append(shot())
        elif c[0]=='t' and c[1].isdigit(): touch(*map(int,c[1:].split(',')))
        elif c[0]=='w' : time.sleep(float(c[1:]))
        elif c.startswith('save'): print(r.save_state(int(c[4:])))
        elif c.startswith('load'): print(r.load_state(int(c[4:])))
        else:
            c,_,k=c.partition('*'); c,_,h=c.partition('+')
            for _ in range(int(k or 1)): press(c,float(h or .1))
    if I:
        w,h=I[0].size; col=min(3,len(I)); row=-(-len(I)//col); s=Image.new('RGB',(col*(w+6),row*(h+6)),(90,0,90))
        for i,m in enumerate(I): s.paste(m,((i%col)*(w+6),(i//col)*(h+6)))
        s.save(f'_view/{n}.png'); print(s.size)
