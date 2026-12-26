# PUBLISH / 交付记录 — SC55 Pocket v3（GS-55 原生引擎）

## 基本信息

| 字段 | 值 |
|---|---|
| 应用名 | `SC55 Pocket`（slug: `sc55-pocket`） |
| 版本 | 3.0.4 |
| 包 | `dist/sc55-pocket_3.0.4_arm64.deb`（660 KB，Installed-Size 1616 KB） |
| 目标设备 | M5Stack CardputerZero（Debian 13 trixie，aarch64，A53×4，352 MB RAM） |
| 架构 | `arm64`，`zig c++ -target aarch64-linux-gnu.2.28 -mcpu=cortex_a53`，strip 后 1.4 MB |
| 上游 | https://github.com/masanaohayashi/Nuked-SC55（HEAD `31eb2fa0`，2026-10-25，原生引擎分支） |
| 许可 | GPLv2+（含上游 fork 的原生引擎） |

## 设备安装布局

```
/usr/share/APPLaunch/applications/sc55-pocket.desktop
/usr/share/APPLaunch/bin/sc55-pocket
/usr/share/APPLaunch/share/images/sc55-pocket.png
/usr/share/APPLaunch/share/sc55-rom/            # ROM 由用户自备（v1.21 套件）
/usr/share/APPLaunch/share/midi/demo-gs.mid
```

## 已验证（实机 192.168.2.52）

- `dpkg -l sc55-pocket` → `ii 3.0.4 arm64`
- ALSA：`[audio] dev=pulse rate=32000 bits=24`，DAC 页帧数递增、`欠载 0`
- `--bench` 772k frames/s；播放单核 ~50%，RSS ~22 MB
- `--sweep` demo-gs：`peak=2286 frames=64000`（非静音）
- `--shot lcd`：引擎 LcdFrame 点阵渲染正确（含 1–16 电平表编号）
- 主机 `--accept`：仅 A03（主机无 ES8389）FAIL，其余全 PASS

## 待办 / 后续

- [ ] ROM 版权限制：分发时不带 ROM，README 已注明
- [ ] 3 字符域右对齐（`%3d`）与真机 `01` 显示差异，待用户确认是否改
- [ ] 原生引擎电平约 -20 dBFS，是否在 DAC 链加补偿增益待用户确认
- [ ] Application Store 发布（dev.cardputer.cc / `czdev publish`）尚未执行，需用户明确同意