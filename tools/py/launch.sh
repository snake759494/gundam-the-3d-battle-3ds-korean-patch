cd "$(dirname "$0")/.."; export PYTHONUTF8=1
ROM="$(cygpath -w "$(realpath "${1:-../Gundam - The 3D Battle (Korean).3ds}")")"
powershell -NoProfile -Command "Start-Process -WindowStyle Minimized -FilePath 'tools\azahar\azahar-windows-msvc-2127.0.1\azahar.exe' -ArgumentList '\"$ROM\"'"
python - <<'P'
import ctypes,sys,time;sys.path.insert(0,'scripts');import emu
from rpc import R
u=ctypes.windll.user32
for _ in range(40):
    h=emu.find_main()
    if h: break
    time.sleep(.5)
u.ShowWindow(h,4); u.SetWindowPos(h,1,0,0,0,0,0x13)
for _ in range(20):
    try: R().perf_stats(); break
    except Exception: time.sleep(.5)
print('ready',h)
P
