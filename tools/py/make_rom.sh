set -e
cd "$(dirname "$0")/.."; T=tools/3dstool/3dstool.exe
O="Gundam - The 3D Battle (Korean)"
rm -rf _m; mkdir _m; cp -rl romfs _m/romfs; cp -rl --remove-destination _rb/romfs/. _m/romfs/; cp -r exefs _m/exefs; cp _rb/exefs/* _m/exefs/
$T -cvtf exefs _m/e.bin --exefs-dir _m/exefs --header exefsheader.bin >/dev/null
$T -cvtf romfs _m/r.bin --romfs-dir _m/romfs >/dev/null
$T -cvtf cxi _m/p0.cxi --not-encrypt --header ncchheader.bin --exh exh.bin --plain plain.bin --exefs _m/e.bin --romfs _m/r.bin >/dev/null
rm _m/r.bin
$T -cvt07f cci _m/p0.cxi p7.cfa _m/o.3ds --header ncsdheader.bin >/dev/null
mv -f _m/o.3ds "../$O.3ds"; ls -la "../$O.3ds"; rm -rf _m; echo 롬완료
