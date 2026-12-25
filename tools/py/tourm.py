"""여러 임무 자동 순회: python scripts/tourm.py R:D R:D ... ; 상태 5(임무 선택)에서 시작"""
import sys;sys.path.insert(0,'scripts')
import play
from play import *
for a in sys.argv[1:]:
    R_,D=map(int,a.split(':')); r.load_state(5); time.sleep(2.5); I=[]; t=time.time()
    try:
        for _ in range(R_): press('R',.1,1.3)
        for _ in range(D): press('DOWN',.08,.3)
        time.sleep(.5); I.append(shot()); press('A'); time.sleep(3); I.append(shot()); press('Y'); time.sleep(1.2); press('A'); time.sleep(4); I.append(shot())
        for _ in range(40):
            if me(): break
            time.sleep(.5)
        time.sleep(1); I.append(shot())
        I,ok=battle(60,I); press('B'); time.sleep(1.5); I.append(shot()); time.sleep(.5); press('A'); time.sleep(3); I.append(shot())
    except Exception as e: ok=repr(e)
    if I: sheet(I,f'm_{R_}_{D:02}')
    print(a,ok,len(I),round(time.time()-t),flush=True)
