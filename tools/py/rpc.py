import sys,struct,time;sys.path.insert(0,'tools/azahar/azahar-windows-msvc-2127.0.1/scripting')
from AzaharRPC import AzaharRPC
class RR(AzaharRPC):
    """끊기면 몇 번 다시 보낸다"""
    def _request(self,*a,**k):
        for i in range(12):
            try: return super()._request(*a,**k)
            except (ConnectionResetError,TimeoutError,OSError):
                if i==11: raise
                time.sleep(.3)
def R(): return RR(timeout=2)
def dump(r,start,size,chunk=16000):
    out=bytearray()
    for a in range(start,start+size,chunk):
        try: out+=r.read_memory(a,min(chunk,start+size-a))
        except Exception: out+=b'\0'*min(chunk,start+size-a)
    return bytes(out)
