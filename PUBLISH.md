# PUBLISH / 交付记录 — SC55 Pocket（原生 SC-55 引擎 + MIDI 播放器）

## 基本信息

| 字段 | 值 |
|---|---|
| 应用名 | `SC55 Pocket`（slug / 包名 `sc55-pocket`） |
| 版本 | **3.4.9** |
| 包 | `dist/sc55-pocket_3.4.9_arm64.deb`（929 KB，Installed-Size 2040 KB，sha256 `c1a07d94…b9324`） |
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
  --deb dist/sc55-pocket_3.4.9_arm64.deb --app-dir .
# -> Prepublish check passed.
```

主机自测 `./build/host/sc55-pocket --rom roms --no-audio --accept`：除 A03（主机无 ES8389）外全部 PASS。

## 实机验证（192.168.2.52，CardputerZero）

- `dpkg -l sc55-pocket` → `ii 3.4.9 arm64`
- 播放：ALSA `32000 Hz / 24 bit`，DAC 页帧数递增，欠载 0
- 4 张 Store 截图均取自实机 `/dev/fb0` 帧缓冲（英文界面 `SC55_LANG=en`、琥珀配色 `SC55_THEME=0`），非主机渲染
- 3.4.8 曲库替换为本地 Roland/SGM-Pro 集（7 个目录 / 248 首，66 MB），旧 358 首目录保留为 `midi.old-358` 备份
- 新增自测 A27「dir browse」：建临时树 → 进目录 → 验 `..` → 退到根，实机 `--accept` 29 项 PASS
- 3.4.9 按键唯一身份：实机 `SC55_KEYMON=1` + uinput 虚拟键盘，`KEY_MUTE(113)→46(A)`、`KEY_VOLUMEDOWN(114)→24(S)`、
  `KEY_VOLUMEUP(115)→47(D)`、`KEY_PREVIOUSSONG(165)→45(W)`、`KEY_HOME(102)/KEY_I(23)/KEY_L(38)→0`、`KEY_SLASH(53)→36(静音)`
- 3.4.9 `H` 键位浮层：实机抓到帧（`docs/screenshots/05-help.png`），底部 `上一键 code=35 -> 53`
- 3.4.9 fn 不再改含义的实证：`fn+S`(114) 在 PANEL 页把选行从 声部 移到 电平，音量仍 100、无 OSD；`fn+A`(113) 把 LEVEL 100→96，音量未变、未静音

## 已发布 / 提交记录

| 项目 | 链接 / 结果 |
|---|---|
| GitHub 仓库 | https://github.com/sipjjeo/sc55-pocket |
| Release v3.4.8 | https://github.com/sipjjeo/sc55-pocket/releases/tag/v3.4.8 （deb 949,126 B / sha256 `0ce8c0fb…5d2c`；附 `SC55-CZ.mp4`） |
| Release v3.4.9 | https://github.com/sipjjeo/sc55-pocket/releases/tag/v3.4.9 （deb 951,226 B / sha256 `c1a07d94…b9324`；附 `SC55-CZ.mp4`；按键重构 + `H` 键位浮层，**未提商店 PR**） |
| 实机演示视频 | `docs/demo/SC55-CZ.mp4`（仓库内可在线播放） |
| Store 提交 | PR https://github.com/CardputerZero/packages/pull/1984 （head `sipjjeo:publish/sc55-pocket-3.4.8-1798299058`） |
| CI 校验 | `validate` → **success**（Package Validation Passed） |
| 人工审核 | 首次上架需维护者合并；实机视频已作为 PR 评论发布 |

说明：`czdev publish` 的 PR 创建步骤因细粒度 PAT 无权在 `CardputerZero/packages` 建 PR 而失败，
分支与元数据已由 czdev 推送，PR 改用 GitHub 连接器创建，内容与 czdev 生成的一致。

## 待办 / 后续

- [ ] ROM 版权：不随包分发，`share/sc55-rom/README.txt` 已说明
- [ ] 维护者合并后确认 APT 索引更新、设备端 `apt install sc55-pocket` 可见