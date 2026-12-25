"""임무 하나 자동 진행: python scripts/play.py 이름 [R수] [아래수] ; 임무 선택 화면에서 시작 → 결과 화면까지. 3초마다 화면을 모은다"""
import sys;sys.path.insert(0,'scripts')
import time,threading
from win import *
import win
from g import shot,press
from PIL import Image
def sheet(I,n,col=6,sc=1):
    w,h=I[0].size; row=-(-len(I)//col); s=Image.new('RGB',(col*(w+4),row*(h+4)),(90,0,90))
    for i,m in enumerate(I): s.paste(m,((i%col)*(w+4),(i//col)*(h+4)))
    s.save(f'_view/{n}.png')
def battle(T=50,I=None):
    I=[] if I is None else I; t0=time.time(); last=0; idle=0; seen=set()
    while time.time()-t0<T:
        if time.time()-last>2.5: I.append(shot()); last=time.time()
        p=me(); U=units(); m=[u for u in U if u[1]==p]
        if not m:
            idle+=1
            if idle>5: return I,1
            time.sleep(.3); continue
        idle=0; m=m[0]; r.write_memory(m[0]+0xe0,struct.pack('<i',m[3])); y=struct.unpack_from('<f',m[6],0x44)[0]; k=0
        for a,own,hp,mx,pos,team,s in U:
            if own==p: continue
            seen.add((a,own))
            if hp>1: r.write_memory(a+0xe0,struct.pack('<i',1))
            if k<4: r.write_memory(a+0x34,struct.pack('<3f',m[4][0]+(25+k*6)*math.sin(y),m[4][1],m[4][2]+(25+k*6)*math.cos(y)))
            k+=1
        press('X',.1,.2)
    print('시간 끝, 적',len(seen)); return I,0
if __name__=='__main__':
    n=sys.argv[1]; R_=int(sys.argv[2]) if len(sys.argv)>2 else 0; D=int(sys.argv[3]) if len(sys.argv)>3 else 0; I=[]
    if R_>=0:
        for _ in range(R_): press('R',.1,1.2)
        for _ in range(D): press('DOWN',.08,.3)
        time.sleep(.5); I.append(shot()); press('A'); time.sleep(3); I.append(shot()); press('Y'); time.sleep(1.2); press('A'); time.sleep(3); I.append(shot())
        for _ in range(40):
            if me(): break
            time.sleep(.5)
    I,ok=battle(45,I); print('승리' if ok else '미완')
    press('B'); time.sleep(1.5); I.append(shot()); sheet(I,n)
