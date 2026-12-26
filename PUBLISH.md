# PUBLISH / 交付记录 — SC55 Pocket（原生 SC-55 引擎 + MIDI 播放器）

## 基本信息

| 字段 | 值 |
|---|---|
| 应用名 | `SC55 Pocket`（slug / 包名 `sc55-pocket`） |
| 版本 | **3.4.6** |
| 包 | `dist/sc55-pocket_3.4.6_arm64.deb`（916 KB，Installed-Size 2012 KB） |
| 目标设备 | M5Stack CardputerZero（Debian 13 trixie，aarch64，A53×4，352 MB RAM，320×170 fb0，ES8389 codec） |
| 架构 | `arm64`，`zig c++ -target aarch64-linux-gnu.2.28 -mcpu=cortex_a53`，strip 后 1.8 MB |
| 上游 | <https://github.com/masanaohayashi/Nuked-SC55>（native engine 分支） |
| 许可 | GPLv2+ |
| Maintainer | `sipjjeo <154585853+sipjjeo@users.noreply.github.com>`（与 GitHub 账号一致，门户不留真邮箱） |
| 源仓库 | <https://github.com/sipjjeo/sc55-pocket> |

## 设备安装布局

```
/usr/share/APPLaunch/applications/sc55-pocket.desktop
/usr/share/APPLaunch/bin/sc55-pocket
/usr/share/APPLaunch/bin/run-sc55-pocket
/usr/share/APPLaunch/share/images/sc55-pocket.png
/usr/share/APPLaunch/share/midi/demo-gs.mid
/usr/share/APPLaunch/share/sc55-pocket/{README.md,LICENSE}
/usr/share/APPLaunch/share/sc55-rom/README.txt      # ROM 由用户自备（v1.21 套件）
```

## Application Store listing

| 门户字段 | 值 |
|---|---|
| title | `SC55 Pocket`（取自 `.desktop` Name） |
| summary | SC-55 Sound Canvas emulator + GS MIDI player, 1:1 dot-matrix panel（62 字符 ≤ 80） |
| categories | Audio, Music, Emulator, Retro |
| icon | `artwork/sc55-pocket-icon-512.png`（512×512 方形 PNG） |
| screenshots | `store/screenshots/store_{panel,lcd,play,eq}.png` — 恰好 4 张，精确 320×170，纯屏内内容 |
| hide_email | `true` |
| source_repo | `https://github.com/sipjjeo/sc55-pocket`（含 `app-builder.json` 的 `store` 段，门户可导入） |

截图覆盖场景：主视图（PANEL）/ 详情视图（LCD 全屏）/ 列表与播放（PLAY）/ 设置（EQ）。

## 发布前校验

```bash
python3 ~/.doubao/agent_mode/workspace/.user_skills/cardputer-zero-app/scripts/prepublish_check.py \
  --deb dist/sc55-pocket_3.4.6_arm64.deb --app-dir .
# -> Prepublish check passed.
```

主机自测 `./build/host/sc55-pocket --rom roms --no-audio --accept`：除 A03（主机无 ES8389）外全部 PASS。

## 实机验证（192.168.2.52，CardputerZero）

- `dpkg -l sc55-pocket` → `ii 3.4.6 arm64`
- 播放：ALSA `32000 Hz / 24 bit`，DAC 页帧数递增，欠载 0
- 4 张 Store 截图均取自实机 `/dev/fb0` 帧缓冲（英文界面 `lang=1`），非主机渲染

## 待办 / 后续

- [ ] ROM 版权：不随包分发，`share/sc55-rom/README.txt` 已说明
- [ ] Application Store 提交结果（PR / Actions 链接）回填本节