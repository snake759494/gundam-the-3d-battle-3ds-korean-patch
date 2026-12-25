"""전투 자동 승리: python scripts/win.py 초 ; 우리 체력 유지, 적은 체력 1로 우리 옆에 끌어와 X 격투. 화면이 결과로 바뀌면 끝"""
import sys,time,struct,math;sys.path.insert(0,'scripts')
from rpc import R
r=R(); N=56
def units():
    p=me()
    if not p: return []
    u0=struct.unpack('<I',r.read_memory(p,4))[0]; o=[]; vis=set()
    for off in (0,4):
        u=u0
        for i in range(70):
            if not 0x8000000<u<0xa000000: break
            s=r.read_memory(u,0x1a8)
            if u not in vis:
                vis.add(u); own=struct.unpack_from('<I',s,0xd8)[0]; hp,mx=struct.unpack_from('<2i',s,0xe0); vt=struct.unpack_from('<I',s,0xcc)[0]
                if 0<mx<200000 and 0x100000<vt<0x200000: o.append((u,own if own else u,hp,mx,struct.unpack_from('<3f',s,0x34),struct.unpack_from('<I',s,0xc)[0],s))
            u=struct.unpack_from('<I',s,off)[0]
    return o
def me():
    v=struct.unpack('<I',r.read_memory(0x394cf4,4))[0]; return v if 0x8000000<v<0xa000000 else 0
def run(T,verbose=1):
    T+=time.time(); seen=set(); idle=0; n=0
    while time.time()<T:
        p=me(); U=units(); m=[u for u in U if u[1]==p]
        if not m:
            idle+=1
            if idle>4: print('전투 끝'); return 1
            time.sleep(.4); continue
        idle=0; m=m[0]; r.write_memory(m[0]+0xe0,struct.pack('<i',m[3]))
        for a,own,hp,mx,pos,team,s in U:
            if own==p: continue
            if (a,own) not in seen:
                seen.add((a,own)); 
                if verbose: print(hex(a),hp,mx,'편',hex(team),[round(v) for v in pos],flush=True)
            if s[0x0f]!=m[6][0x0f] or 1:
                if hp>1: r.write_memory(a+0xe0,struct.pack('<i',1))
                y=struct.unpack_from('<f',m[6],0x44)[0]
                r.write_memory(a+0x34,struct.pack('<3f',m[4][0]+25*math.sin(y),m[4][1],m[4][2]+25*math.cos(y))); n+=1
        r.set_input(buttons=('X',));time.sleep(.1);r.set_input();time.sleep(.25)
    return 0
if __name__=='__main__': run(float(sys.argv[1]))
