#!/bin/bash
# 打包 CardputerZero 的 .deb（APPLaunch 布局）
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
VER=${VER:-3.0.0}
PKG=sc55-pocket
STAGE=build/deb/${PKG}_${VER}_arm64
APPDIR=$STAGE/usr/share/APPLaunch

rm -rf "$STAGE"
mkdir -p "$APPDIR"/{applications,bin,share/images,share/sc55-rom,share/sc55-pocket,share/midi}

# 二进制（动态优先 + 静态兜底）
install -m 0755 build/arm64/sc55-pocket "$APPDIR/bin/sc55-pocket"
if [ -f build/arm64/sc55-pocket-static ]; then
    install -m 0755 build/arm64/sc55-pocket-static "$APPDIR/bin/sc55-pocket-static"
fi
install -m 0755 app/run-sc55-pocket "$APPDIR/bin/run-sc55-pocket"
install -m 0644 app/sc55-pocket.desktop "$APPDIR/applications/sc55-pocket.desktop"
install -m 0644 app/sc55-pocket.png "$APPDIR/share/images/sc55-pocket.png"

# LCD 底图 + 演示 MIDI + ROM 说明

install -m 0644 assets/demo-gs.mid "$APPDIR/share/midi/demo-gs.mid"
cat > "$APPDIR/share/sc55-rom/README.txt" <<'EOF'
把 SC-55 系列 ROM 放到本目录即可出声（版权文件，需自备）：
  rom1.bin        主 MCU 固件 ROM1
  rom2.bin        主 MCU 固件 ROM2
  waverom1.bin    波形 ROM 1
  waverom2.bin    波形 ROM 2
  rom_sm.bin      (可选) 副 MCU ROM
注：不同机型要求不同（SC-55mkII 用 rom1/rom2/waverom1/waverom2）。
缺失时应用仍可启动，界面显示 NO ROM，播放器与菜单可正常浏览。
EOF

install -m 0644 README.md "$APPDIR/share/sc55-pocket/README.md"
[ -f LICENSE ] && install -m 0644 LICENSE "$APPDIR/share/sc55-pocket/LICENSE"

mkdir -p "$STAGE/DEBIAN"
SIZE=$(du -sk "$STAGE" | cut -f1)
cat > "$STAGE/DEBIAN/control" <<EOF
Package: ${PKG}
Version: ${VER}
Section: sound
Priority: optional
Architecture: arm64
Depends: libc6 (>= 2.34), libasound2
Maintainer: sipjjeo <154585853+sipjjeo@users.noreply.github.com>
Installed-Size: ${SIZE}
Description: SC-55 Sound Canvas emulator + GS MIDI player for CardputerZero
 GS-55 native engine (masanaohayashi/Nuked-SC55) with a 320x170 panel UI:
 authentic SC-55 front panel, engine-driven LCD, SMF player, 10-band EQ
 and a 24-bit DAC chain (dither / limiter / de-emphasis / oversampling).
 Requires user-supplied SC-55 ROM files in /usr/share/APPLaunch/share/sc55-rom.
EOF

cat > "$STAGE/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if command -v systemctl >/dev/null 2>&1; then
    systemctl daemon-reload || true
    systemctl restart APPLaunch.service || true
fi
chmod 0755 /usr/share/APPLaunch/bin/run-sc55-pocket || true
exit 0
EOF
chmod 0755 "$STAGE/DEBIAN/postinst"

mkdir -p dist
dpkg-deb --root-owner-group -b "$STAGE" "dist/${PKG}_${VER}_arm64.deb" >/dev/null
dpkg-deb -I "dist/${PKG}_${VER}_arm64.deb" | sed -n '1,12p'
echo "OK -> dist/${PKG}_${VER}_arm64.deb ($(du -h dist/${PKG}_${VER}_arm64.deb | cut -f1))"