# 🎹 SC-55 POCKET · v3.4.9

### A real Roland SC-55 Sound Canvas, living inside a CardputerZero.

<p align="center">
  <img src="docs/cover.png" alt="SC-55 Pocket cover" width="820">
</p>

<p align="center">
  <img alt="version" src="https://img.shields.io/badge/version-3.4.9-ff9e20?style=flat-square">
  <img alt="platform" src="https://img.shields.io/badge/platform-CardputerZero-1f2328?style=flat-square">
  <img alt="arch" src="https://img.shields.io/badge/arch-aarch64-blue?style=flat-square">
  <img alt="engine" src="https://img.shields.io/badge/engine-Nuked--SC55_native-9b5de5?style=flat-square">
  <img alt="audio" src="https://img.shields.io/badge/audio-32000_Hz_%C2%B7_24bit_%C2%B7_0_xrun-2ea043?style=flat-square">
  <img alt="license" src="https://img.shields.io/badge/license-GPLv2%2B-red?style=flat-square">
</p>

<p align="center">
  <b>English</b> · <a href="#-中文说明">中文</a> ·
  <a href="https://github.com/sipjjeo/sc55-pocket/releases/latest">Download .deb</a>
</p>

---

## 🎬 Watch it run

Recorded on the real CardputerZero (no emulator, no desktop capture):
**[SC55-CZ.mp4 →](https://github.com/sipjjeo/sc55-pocket/blob/main/docs/demo/SC55-CZ.mp4)** —
cold start from APPLaunch, PANEL with the engine-driven amber LCD and live meters, MIDI playback with
real song titles, `F` full-screen dot-matrix, then PLAY / EQ / DAC.

[<img src="docs/screenshots/01-panel.png" width="360" alt="play the demo video">](https://github.com/sipjjeo/sc55-pocket/blob/main/docs/demo/SC55-CZ.mp4)

---

## 🧠 What this actually is

Not a soundfont player. Not a "SC-55 style" skin. This is **the real GS/GM synthesis engine**
— [masanaohayashi/Nuked-SC55](https://github.com/masanaohayashi/Nuked-SC55)'s native engine
branch, header-only C++ — cross-compiled to **aarch64** and wired to a 320×170 framebuffer,
a 30-key keyboard, a 24-bit codec and a real MIDI sequencer.

The pitch: **the SC-55 panel and its LCD are reproduced pixel-for-pixel**, while the audio path is
**byte-exact at 32000 Hz with zero resampling**. A 352 MB handheld plays DOS-era game soundtracks
through the same sample ROMs and the same resonant filter model as the 1991 rack unit.

| | Old v2 (H8 emulation) | **v3.4.9 (native engine)** |
|---|---|---|
| Core | `nukeykt/Nuked-SC55`: 68k MCU + PCM cycle-accurate emulation | Header-only **`sc55::NativeSynth`** from the fork (upstream dropped the H8 emulation) |
| Sample rate | 66207 Hz → downsample to 44100/48000 | **Fixed 32000 Hz**, straight out, no resampler in the path |
| Audio model | Kernel thread produces frames into a ring buffer | Engine renders **on pull**; `port/core_api.cpp` re-adds a 16 k-frame ring so the old semantics still hold |
| Panel LCD | Emulated MCU writes RAM → grab 741×268 BGRA | Engine hands out a `LcdFrame` (text fields + 16 level meters) → `port/lcd_raster.cpp` redraws it with the **real HD44780 A00 glyphs** |
| Performance | One core basically saturated | **772 k frames/s idle (≈24× realtime)**, ~50 % of one core while playing, RSS 22 MB |
| ROM | Any SC-55 family romset | **v1.21 (SC-55 mk1) only**, verified by content hash |

---

## ⚡ The "black tech", explained

**1 · The whole 741×268 LCD is scaled, not re-laid-out.**
The obvious way to put a 741×268 dot-matrix LCD on a 320×170 screen is to redraw a "similar looking"
text page. That is a lie: the glyph pitch, the 1 px inter-dot seam, the meter cell grid, the label
positions all drift. Here the engine's raw dot-matrix canvas is rendered first at **native 741×268**,
then **box-filtered as one whole image** into a 320×115 band centred on the panel. Every dot, every
seam and every meter segment lands where the original hardware puts it. The dot pitch survives the
0.43× horizontal squeeze — that is why the LCD still reads as *hard-edged dots* instead of grey mush.

**2 · Dot-matrix is ternary, not antialiased.**
Each destination pixel is decided by a 3×3 majority vote over its source block and quantised into
**lit / unlit-dot / paper**. Characters keep 5×8 strokes, the seam between dots stays visible, and
level meters stay square. Antialiasing this would have destroyed exactly the thing people recognise.

**3 · The audio clock is the engine's clock.**
The SC-55's native rate is 32000 Hz. Most ports resample 32000 → 44100/48000 "because the codec likes
it". This one asks ALSA for 32000 Hz / S24_3LE first and only negotiates downwards
(`S32_LE → S24_3LE → S16_LE`, `32000 → 48000 → 44100`, `hw:` → `plughw:` → `default` → `pulse`).
Measured on device: `dev=pulse rate=32000 bits=24`, DAC page frame counter climbing, **xruns 0**.

**4 · Push vs pull — the ring buffer is on our side of the fence.**
The upstream native engine renders when asked. A real DAC wants a thread that blocks. `port/core_api.cpp`
sits between them with a 16 k-frame ring, a lock-free MIDI FIFO and an atomic state snapshot, so the
player can poke CC/RPN from the UI thread without ever taking a lock on the audio path.

**5 · No SDL, no ALSA headers, no GUI toolkit.**
The device build is plain **fbdev + tty**, ALSA loaded with `dlopen("libasound.so.2")`, so the only
runtime dependency is `libc6` + `libasound2`. `zig c++ -target aarch64-linux-gnu.2.28 -mcpu=cortex_a53`
produces a **1.8 MB stripped static-ish binary**; the whole `.deb` is 916 KB, installed size 2.0 MB.

**6 · The panel is not a picture of a panel.**
Silk-screen labels, the knob with its 12 amber detents, PHONES / MIDI IN / MIDI OUT jacks, the
PART / LEVEL / PAN / REVERB / CHORUS / KEY / MUTE key column, ALL + MUTE lamps, L/R meters — all drawn
per frame, and the knob genuinely sends `CC7`. `GS RESET` is the real
`F0 41 10 42 12 40 00 7F 00 41 F7` + `GM ON` into the engine's MIDI FIFO.

**7 · Song titles come from the SMF, in the right encoding.**
Playlist entries show the **meta 0x03 name inside the .mid**, not the filename — Shift-JIS and GBK
converted to UTF-8, with a bundled glyph set covering kana + GB2312 level-1 + JIS level-1 (~5 000
glyphs) so Japanese and Chinese titles actually render on a 320 px wide screen.

**8 · It defends its own backlight.**
CardputerZero's launcher has an idle screensaver that writes `0` into
`/sys/class/backlight/backlight/brightness`; `cz-battery-saver` then parks launcher audio after 5 s of
darkness. The visible symptom was *"the screen goes black by itself while it keeps playing"*. The player
now polls brightness once a second and writes the remembered value back (the node is `root:video
rw-rw-r--` and the desktop user is in `video`, so no privilege escalation is needed), plus `fn+U` /
`fn+I` for manual 15–100 %.

**9 · The LCD window can no longer go blank.**
3.4.5: the ink-calibration heuristic (6 px grid sampling) could return "no ink" on a frame that happened
to be all paper — the main panel's LCD window then rendered as an empty block while the full-screen page
(which uses another path) was fine. The amber theme now bypasses calibration entirely, other themes fall
back to source colours, an unpopulated buffer draws a "standby glass", and the panel LCD window is
**always** the real machine panel.

**10 · The playlist is a file browser, not a flat dump.**
Folders and tracks live in the same list: directories first (drawn in amber with a trailing `/`),
then files. `Enter` walks into a folder, the `..` entry walks back out, and the footer always shows
`DIR <path>` relative to `~/sc55-midi` (`DIR ~` at the root). Esc pops one level before it leaves the
page — so a 6-deep Roland tree (Cakewalk / GS_SONGS / SC-8820 / SC-8850 / demos …) is navigable with
three keys and no config file. Rows past the 7th scroll with the cursor; only files are playable, so
`Enter` on a folder never tries to "load" a directory.

**11 · Track names still come from inside the file.**
Directory browsing did not degrade titles to filenames: entering `Cakewalk/` shows
`BASSOMANIA`, `Boston Rain`, `Downtown`, `I'm Walking, Cake…` — the SMF `meta 0x03` names,
Shift-JIS/GBK → UTF-8, with the bundled 5 000-glyph set. Long names marquee the same way they always did.

**12 · Rescan rescans *where you are*.**
`R` used to re-walk only the library root, so dropping new files into a shared folder did nothing until
a restart — and, once the root was empty, pressing `R` also flushed the 358-track fallback list out of
memory. 3.4.8 rebuilds the list from the directory you are actually standing in, keeps the cursor
sane, and only falls back to `/usr/share/APPLaunch/share/midi` when the library root is genuinely empty.

**13 · The screen is only touched where it actually changed.**
The panel is single-buffered (`virtual_size` is exactly 320×170 — there is no second page to flip to),
so a 50 fps full-frame `memcpy` tears on every frame, and any other process drawing on the same fb
(launcher status widget, desktop clock) shows up as a flash. 3.4.8 keeps a shadow copy of what is on the
glass, pushes only the rows that differ — measured on the device: **0 rows/s when idle, ~33 rows/s while
playing, 8 500 before** — and a 120 ms watchdog compares a few points against that shadow: if anything
foreign appears, the frame is re-pushed immediately. `SC55_FBSTATS=1` prints the counters.

**14 · A key has exactly one identity.**
The CardputerZero keyboard controller (TCA8418) does not send `fn` — it *translates* it. `fn+A` leaves
the controller as `KEY_MUTE`, `fn+S` as `KEY_VOLUMEDOWN`, `fn+W` as `KEY_PREVIOUSSONG`. So the moment the
code put the directions on `W A S D`, every one of those keys had two meanings and the firmware silently
picked one for you. The fix is a rule, not another mapping table: whichever code arrives from the same
physical position **must** resolve to the same action, so `KEY_MUTE → A`, `KEY_VOLUMEDOWN → S`,
`KEY_VOLUMEUP → D`, `KEY_PREVIOUSSONG → W`; and the genuinely ambiguous ones (`HOME` / `END`, sitting on
top of `N`, which would hijack "next page") are dropped outright. Volume / mute / backlight moved to
positions with no letters on them, and `H` prints the live map plus the last raw keycode, so a wrong guess
can be diagnosed on the device instead of by reading code. `SC55_KEYMON=1` echoes every code the keyboard
emits; `SC55_FNLEGACY=1` restores the old media behaviour.

---

## 🖼 Gallery

**PANEL — the front panel.** Amber dot-matrix LCD driven by the engine, live L/R meters, `GS OUT`
lamp, transport inside the window, parameter keys on the right. `32000/24b` in the status bar is the
actual ALSA negotiation.

<img src="docs/screenshots/01-panel.png" alt="Panel view" width="800">

**LCD (full screen, `F`).** The same 741×268 dot-matrix canvas scaled 1:1 as a whole, top and bottom
bars carrying title / timecode / key hints. Note the channel numbers 1–16 under the meter grid — at
0.43× they are 5–8 px wide, the honest cost of the pixel density.

<img src="docs/screenshots/02-lcd.png" alt="LCD full screen" width="800">

**PLAY — folder browsing + real titles.** Here the library root is a 248-track Roland set spread over 7
folders; the list shows directories first (`Cakewalk/`, `GS_SONGS/`, `Hyperg/` …), the footer says
`DIR ~`, and walking into `Cakewalk/` lands on `BASSOMANIA`, `Boston Rain`, `Downtown` — the names from
inside the `.mid`, not the filenames. Sequential or shuffle, auto-advance, favourites (`favorites/`
symlink folder), speed 50–200 %, transpose, loop, per-channel mute grid.

<img src="docs/screenshots/03-play.png" alt="Play view" width="800">

**EQ — 10 band graphic.** ±12 dB, live curve, presets, bypass, preamp with a −1 dB limiter. Runs on the
same audio thread as the engine, no extra latency stage.

<img src="docs/screenshots/04-eq.png" alt="EQ view" width="800">

**`H` — the keymap, on the device.** Press `H` anywhere: the overlay lists what is actually live on the
page you are standing on, states the rule in one line (*holding `fn` no longer changes any key*), and
prints the last raw keycode (`code=35 -> 53`) so a keycap mismatch can be diagnosed without a PC.

<img src="docs/screenshots/05-help.png" alt="Key help overlay" width="800">

Plus **DAC** (rate / depth / dither / limiter / DC / de-emphasis / width / oversampling + signal chain)
and **DIAG** (engine throughput, buffer occupancy, xrun counter, FPS) — press `TAB`.

---

## 📦 Install

```bash
curl -LO https://github.com/sipjjeo/sc55-pocket/releases/latest/download/sc55-pocket_3.4.9_arm64.deb
scp sc55-pocket_3.4.9_arm64.deb daxiong@cardputerzero:/tmp/
ssh daxiong@cardputerzero 'sudo dpkg -i /tmp/sc55-pocket_3.4.9_arm64.deb'
```

`SC55 Pocket` then shows up in APPLaunch. Entry:
`/usr/share/APPLaunch/applications/sc55-pocket.desktop`, binary `…/bin/sc55-pocket`.

> APPLaunch on the stock image is a **user-space process**
> (`/usr/share/APPLaunch/bin/M5CardputerZero-APPLaunch`), not a systemd unit, so the postinst line
> `systemctl restart APPLaunch.service` prints `Unit not found` — harmless. A new binary takes effect on
> next launch, no launcher restart needed.

### 🔑 ROM (copyright — bring your own)

```
/usr/share/APPLaunch/share/sc55-rom/
├── sc55_rom1.bin
├── sc55_rom2.bin
├── sc55_waverom1.bin
├── sc55_waverom2.bin
└── sc55_waverom3.bin
```

The native engine accepts the **SC-55 v1.21 set only** (`sc55::LoadRomSet` hashes the content); mkII /
CM-300 sets are rejected. Without ROMs the app still starts and browses, status bar shows a red `NO-ROM`.
The decoded ROM cache (`sc55-native.sdata`) lives in `/tmp/sc55-native-cache` (`SC55_CACHE_DIR` to move it)
and makes the next launch instant.

### 🎵 Managing the MIDI library

**Where it lives.** The library root is **`~/sc55-midi`** (created on first start; `--midi-dir DIR`
overrides it). Every sub-folder becomes a folder entry in the PLAY list, so a collection
keeps its original tree instead of being flattened:

```
~/sc55-midi/
├── Cakewalk/          ← enter it, you get its .mid files
│   ├── BASSOMANIA.mid
│   └── Downtown.mid
├── GS_SONGS/
├── SC-8850/
└── favorites/         ← reserved: the favourites list lives here
```

**Add a few files** (no restart, no config edit):

```bash
scp my-song.mid daxiong@cardputerzero:~/sc55-midi/
#   then in PLAY: R (rescan the folder you are in) — the file appears
```

**Add or replace a whole collection, folders preserved:**

```bash
# on your PC — pack the folder you want as the new library
tar -czf roland.tgz -C "/path/to/Roland" .
scp roland.tgz daxiong@cardputerzero:/tmp/
# on the device — park the old library, unpack the new one
ssh daxiong@cardputerzero \
  'mv ~/sc55-midi ~/sc55-midi.old && mkdir -p ~/sc55-midi && tar -xzf /tmp/roland.tgz -C ~/sc55-midi'
```

Then press `R` in the PLAY page. `mv` instead of `rm` keeps a one-command rollback
(`mv ~/sc55-midi.old ~/sc55-midi`). The bundled 358-track fallback that used to live in
`/usr/share/APPLaunch/share/midi` is untouched by all of this: it is only scanned when `~/sc55-midi` is
empty.

**Delete**: just remove the file/folder (`rm`), press `R`. Folders are never played, so a stale folder
cannot break playback.

**What gets listed**

| Rule | Detail |
|---|---|
| Recognised files | `.mid` and `.kar`. Everything else in the tree is ignored (no covers, no lyrics, no junk) |
| Depth | One folder level at a time — `Enter` walks in, `..` / `Esc` walks out. No limit on nesting |
| Order | Folders first (amber, trailing `/`), then files, both alphabetical |
| Cap | 512 entries per folder view (folders + `..` included) |
| Titles | Read **from inside the file** — SMF `meta 0x03`, Shift-JIS / GBK → UTF-8. `000_01a.MID` still displays as *"Piano Sonata No.14"*. A file without a meta title falls back to its filename |
| Favourites | `favorites` directly under the root is reserved. `B` adds/removes the highlighted track, `V` filters the list down to favourites |
| Long names | Marquee-scroll in the row, never truncated mid-glyph |

> Long file names are fine, long *folder* names are shortened in the header, but the footer always shows
> the real path (`DIR ~/SC88pro demo`).

---

## ⌨️ Keys — one key, one job

3.4.8 put the direction keys on `W A S D`, but the CardputerZero keyboard firmware already turns
`fn+A/S/D/W` into mute / vol− / vol+ / prev-track. So one physical key had **two identities**:
hold `fn` by habit to change the volume and the cursor jumped, try to move the cursor and the volume
changed. 3.4.9 kills that class of bug with one rule:

> **Holding `fn` no longer changes what any key means. Every key does exactly one thing.**

Volume, mute and backlight moved to their own keys, the language toggle left `I` (that position is
`fn+I` = brightness), the loop / LCD-page key moved from `L` (that position is `fn+L` = page up) to
`O`, and `fn+K` / `fn+N` (home / end, sitting on top of `N`) are ignored on purpose.

### Anywhere (global)

| Key | Action |
|---|---|
| `W` `A` `S` `D` | Up / left / down / right — every page, **no `fn`** |
| `Q` | Play / pause |
| `Z` / `E` | Previous / next track (folders skipped) |
| `N` / `M` / `TAB` | Previous / next page: PANEL → PLAY → EQ → DAC → DIAG |
| `,` / `.` | Volume − / + (5 % steps, OSD) |
| `/` | Mute / unmute the output |
| `F` | Full-screen real panel (press again to go back) |
| `C` | Cycle LCD colour themes (AMBER → … → NEON PINK) |
| `Y` | Toggle UI language (中 / EN) |
| `G` | GM Reset — back to the GM1 baseline |
| `H` | **Key help overlay**: what is live on this page + the last keycode, so you never guess |
| `fn+U` / `fn+I` | Backlight +10 / −10 % (15–100 %, persisted) |
| `Esc` | Leave the page; on PANEL **long press (0.8 s) quits** |

`fn` combinations still exist in the firmware and the app simply agrees with them:
`fn+A` = left, `fn+S` = down, `fn+D` = right, `fn+W` = up, `fn+Q` = play/pause, `fn+E` = next,
`fn+L` = previous page, `fn+M` = next page. If you really want the old media behaviour back
(volume / mute on `fn+S` `fn+D` `fn+A`), run with `SC55_FNLEGACY=1`.

### PLAY (the browser)

| Key | Action |
|---|---|
| `W` `S` / `↑` `↓` | Move the selection (auto-scrolls past the 7th row) |
| `Enter` | On a folder: enter it · on a track: load and play |
| `..` entry | Go up one level (first row of any sub-folder) |
| `Esc` | Short: up one level · at the root: back to PANEL |
| `Space` / `Q` | Play / pause |
| `A` `D` / `←` `→` | Seek −3 s / +3 s |
| `1` … `9` | Mute / unmute channel 1–9 of the playing file |
| `O` | Loop `LOOP` ⇄ `ONCE` |
| `P` | Sequential `SEQ` ⇄ shuffle `SHUF` |
| `X` | Auto-advance `AUTO` ⇄ stop-at-end `HOLD` |
| `B` | Add / remove the highlighted track from favourites |
| `V` | Whole list ⇄ favourites only |
| `R` | **Rescan the folder you are standing in** (no restart) |
| `+` / `−` | Speed 50–200 % in 5 % steps |

### PANEL / LCD

| Key | Action |
|---|---|
| `W` `S` / `↑` `↓` | Select one of the 6 parameter rows (PART/LEVEL/PAN/REV/CHO/KEY) |
| `A` `D` / `←` `→` | Edit the selected parameter (sends the GS SysEx live) |
| `Enter` | Same as `→` |
| `Space` | GS Reset |
| `+` / `−` | Volume ±5 % |
| `O` | Cycle the 8 LCD pages |
| arrows on LCD | Pan the 741×268 picture (1:1 mode) |

### EQ / DAC / DIAG

| Key | Action |
|---|---|
| EQ `A` `D` / `←` `→` | Pick the band (31 Hz … 16 kHz) |
| EQ `W` `S` / `↑` `↓` | ±0.5 dB (range ±12 dB) |
| EQ `P` | Next preset |
| EQ `Enter` | EQ on ⇄ bypass |
| DAC `W` `S` | Pick the parameter row |
| DAC `A` `D` / `Enter` | Change it (depth, dither, limiter, DC, de-emphasis, width, mono, gain, mute, volume) |
| DAC `+` / `−` | Volume ±5 % |

Press `H` on any page to see the same map, filtered to the page you are on. `PUBLISH.md` keeps the
release-by-release record; `--help` lists the command-line flags.

## 🔧 Build from source

```bash
# host build (x86_64) — for the UI and preview frames
make -j4
./build/host/sc55-pocket --rom roms --no-audio --shot panel /tmp/panel.ppm

# aarch64 cross build (zig — no arm64 toolchain, no SDL/ALSA headers needed)
make TARGET=zig -j4                        # -> build/arm64/sc55-pocket (~1.8 MB stripped)
VER=3.4.9 bash scripts/package-deb.sh      # -> dist/sc55-pocket_3.4.9_arm64.deb

# self-test / sweep
./build/host/sc55-pocket --rom roms --no-audio --accept
SC55_SWEEP_GREP=demo ./build/host/sc55-pocket --rom roms --no-audio --sweep
```

Debug switches that are actually useful: `SC55_THEME=0..6`, `SC55_LCDMODE=0..3`, `SC55_LCDDUMP=x.ppm`,
`SC55_NOINK=1` (pretend ink calibration failed — used to reproduce the 3.4.5 blank-LCD bug),
`SC55_RATE=…`, `--view panel|lcd|play|eq|dac|diag`.

---

## 🧱 Layout

```
vendor/gs55/         forked src/backend/*.h|*.cpp + sha/  (native engine, untouched)
port/GS55Engine.*    upstream Plugins/Source audio/state/LCD wrapper, JUCE removed
port/Native*.h       lock-free FIFO, synth-state snapshot, meter ballistics
port/lcd_raster.*    LcdFrame -> 741x268 BGRA dot matrix (layout constants copied from GS55Lcd.h)
port/hd44780_font.h  HD44780 A00 5x8 glyph ROM
port/core_api.cpp    C ABI: boot / read / avail / midi / lcd / stats + 16 k-frame ring
src/                 panel UI, SMF player, EQ, ALSA output, entry point
scripts/             packaging, cover generation, demo MIDI
```

---

## ✅ Verified on device

| Item | Result |
|---|---|
| Install | `dpkg -l` → `ii sc55-pocket 3.4.9 arm64` |
| Engine boot | romset `AUTO` → v1.21 recognised, cache generated, instant next launch |
| Throughput | `--bench` 772 k frames/s (≈24× realtime), idle CPU < 5 % |
| Playback | ~50 % of one core, RSS 22 MB, ALSA `pulse` 32000 Hz / 24 bit, **0 xruns** |
| Audio check | `--sweep` (2 s window) demo: `peak=2286 frames=64000` → not silent |
| LCD | matches the physical SC-55 panel: PART / INSTRUMENT / LEVEL / PAN / REVERB / CHORUS / K SHIFT / MIDI CH + 1–16 meters |
| Folder browse | 7-folder / 248-track Roland library listed with directories first, `DIR ~` footer, `Enter`/`Esc` round-trip, `..` entry |
| Flicker / fb traffic | `SC55_FBSTATS=1` on the device: idle **0 rows/s**, playback **~33 rows/s** (was 8 500), view switch one burst then 0, `foreign=0` |
| No-`fn` keys | on-device virtual-keyboard test: `W`/`S` move the list, `M`/`N` switch pages, mapping pinned by **A28** |
| One key = one job | `SC55_KEYMON=1` on the device: `code 113 → 46 (A)` `114 → 24 (S)` `115 → 47 (D)` `165 → 45 (W)` `102/23/38 → 0` `53 → mute`; `fn+S` now moves the panel row instead of touching volume |
| `H` help overlay | real hardware frame captured while the overlay was open (`docs/screenshots/05-help.png`), last-key line shows `code=35 -> 53` |
| Host accept | `--accept` 30 PASS, only A03 FAIL (host has no ES8389 codec) — incl. **A27 dir browse** and **A28 keys without fn** |

---

## 📝 Changelog

- **3.4.9** — **keys no longer collide**: `fn` no longer changes what a key means, so the direction keys
  (`W A S D`) and the media keys the keyboard firmware emits no longer fight over the same physical key.
  Concretely: `fn+A/S/D/W` = left/down/right/up (was mute/vol−/vol+/prev), volume moved to `,` `.` `−` `=`,
  mute to `/`, language to `Y`, loop / LCD page to `O`, `fn+K` `fn+N` (home/end sitting on `N`) ignored.
  New **`H` key-help overlay** — a per-page keymap plus the last raw keycode, on the device.
  `SC55_KEYMON=1` prints every keycode the keyboard emits. Self-test **A28** now pins the whole rule
  (media-code ↔ letter equivalence, dead keys, new keys, help overlay); `--accept` 30 PASS.
- **3.4.8** — **no more flicker**: the screen is no longer rewritten 50 times a second; only the rows
  that actually changed are pushed (idle = zero writes, playback ≈ 33 rows/s instead of 8 500), and a
  120 ms watchdog repaints the frame if anything else (launcher widget, desktop clock) draws over it.
  **Direction keys no longer need `fn`**: `W A S D` = up/left/down/right everywhere, `N` / `M` = previous /
  next page, `Q` = play/pause, `Z` / `E` = previous / next track. `SC55_AUTOPLAY=1` now dives into the
  first folder that actually contains tracks. New self-test **A28** pins the whole no-fn layer.
- **3.4.7** — **folder browsing**: playlist shows directories first, `Enter` descends, `..` / `Esc`
  goes back up, footer shows the current directory; `R` rescans the folder you are in; library root is
  `~/sc55-midi` with the old search path as fallback only; self-test **A27** covers the whole navigation.
  `fn+W` / `fn+E` now **skip folders** instead of stalling on them; README gained a full
  *Managing the MIDI library* chapter and a per-page keymap.
- **3.4.6** — LCD page footer follows the UI language (no more mixed Chinese in English mode).
- **3.4.5** — panel LCD window can never blank out (calibration no longer gates rendering), standby glass,
  panel window pinned to the real machine panel, `SC55_NOINK` debug switch.
- **3.4.4** — backlight guard (no more "screen goes black while music continues"), `fn+U/fn+I` brightness.
- **3.4.3** — 1:1 dot-matrix LCD: whole-frame box filter, ternary quantisation, amber default theme.
- **3.4.0** — panel rework: LCD window inside the front panel, button hints, theme name on the key.
- **3.3.x** — sequential playback by default, shuffle, favourites, SMF titles, `fn`-combined keys.

---

## ⚠️ Known limits

- ROMs are not shipped (copyright).
- The 1–16 channel numbers under the meter grid are 5–8 px wide at this scale; two digits touch. Physics, not blur.
- Engine levels are conservative by design (single note ≈ 0.037 FS, chord ≈ 0.09 FS ≈ −20 dBFS). Use the DAC preamp or `CC7`.
- 3-char text fields (PART etc.) keep upstream's `%3d` right alignment, so part 1 shows `1`, not the hardware's `01`.

## 📜 License & credits

- `vendor/gs55` — [masanaohayashi/Nuked-SC55](https://github.com/masanaohayashi/Nuked-SC55) fork, **GPLv2+**.
- HD44780 A00 glyph data — from R2JUCE's `R2Hd44780A00Font.h`.
- Everything else in this repo — **GPLv2+**.
- SC-55, Sound Canvas and GS are trademarks of Roland Corporation. This project is unaffiliated.

---

# 🀄 中文说明

把 **1991 年的 Roland SC-55 Sound Canvas** 塞进 M5Stack CardputerZero：真机 GS/GM 音源引擎
（[masanaohayashi/Nuked-SC55](https://github.com/masanaohayashi/Nuked-SC55) 的 native engine 分支）
交叉编译到 aarch64，接 320×170 帧缓冲、30 键键盘、24-bit 解码器，加一套 SMF 播放器。

<p align="center">
  <img src="docs/cover.png" alt="封面" width="800">
</p>

## 它到底做了什么

- **面板是画出来的真机面板**：丝印、带 12 个琥珀档位的音量旋钮、PHONES / MIDI IN / MIDI OUT、
  PART / LEVEL / PAN / REVERB / CHORUS / KEY / MUTE 八组键、ALL / MUTE 灯、L/R 电平表；
  旋钮真的发 `CC7`，`GS RESET` 是标准的 `F0 41 10 42 12 40 00 7F 00 41 F7` + `GM ON`。
- **液晶整幅等比缩，不重排**：引擎先画 741×268 原生点阵，再整幅 box-filter 到 320×115 居中一条。
  点距、点缝、电平格、丝印标签全部落在真机的位置上——不是"看起来像"的文字页。
- **点阵做三值化，不做抗锯齿**：每个目标像素对 3×3 源块做多数表决，量化成"点亮 / 未点亮格 / 底色"，
  笔画与点缝保持硬边。
- **采样率不将就**：固定 32000 Hz，`S32_LE → S24_3LE → S16_LE`、`32000 → 48000 → 44100`、
  `hw: → plughw: → default → pulse` 逐级回退，实机落在 `pulse / 32000 / 24bit`，**欠载 0**。
- **拉取式渲染 + 16k 环形缓冲**：引擎被拉才出帧，音频线程阻塞等数据，UI 线程通过无锁 FIFO 发 MIDI。
- **只刷真正变化的行**（3.4.8）：面板是单缓冲（`virtual_size` 就是 320×170，没有第二页可翻），
  50 fps 整屏 `memcpy` 每帧都在撕裂，别的进程（启动器挂件、桌面时钟）往同一块 fb 上一画就是一闪。
  现在留一份"屏上内容"的影子，只推不一样的行——实机实测**静止 0 行/秒、播放约 33 行/秒（原先 8500）**，
  再每 120 ms 抽查几个点，发现被外部盖住就立刻整屏重推。`SC55_FBSTATS=1` 可看计数。
- **一颗键一个身份**（3.4.9）：TCA8418 不会把 `fn` 发出来，它是**翻译**掉再发的——`fn+A` 出来是
  `KEY_MUTE`、`fn+S` 是 `KEY_VOLUMEDOWN`、`fn+W` 是 `KEY_PREVIOUSSONG`。所以只要代码把方向放在
  `W A S D` 上，这几颗键立刻就有了两个身份，选哪个由固件替你决定。修法不是再摊一张映射表，而是一条规则：
  **同一个物理位置出来的任何码，必须解析成同一个动作**——`KEY_MUTE → A`、`KEY_VOLUMEDOWN → S`、
  `KEY_VOLUMEUP → D`、`KEY_PREVIOUSSONG → W`；而位置压在 `N` 上、会把「下一页」抢走的 `HOME`/`END`
  直接丢弃。音量/静音/亮度搬到没有印字母的位置，`H` 在现场打印当前页键表 + 上一颗键的 raw code，
  猜错也能在机器上定位，不用读代码。`SC55_KEYMON=1` 打印键盘吐出的每个码，`SC55_FNLEGACY=1` 可回旧行为。
- **一个 .deb 916 KB**：无 SDL、无 ALSA 头文件（`dlopen`）、zig 交叉编译，依赖只有 `libc6 + libasound2`。
- **曲名取自 SMF 内部 meta 0x03**，Shift-JIS / GBK 自动转 UTF-8，内置约 5 千字字形。
- **自己看住背光**：桌面空闲屏保会把 `brightness` 写 0（于是"用着用着黑屏、声音还在"），
  播放器每秒巡检并写回记忆值，`fn+U` / `fn+I` 手动调 15–100 %。

## 四个页面

| 图 | 页面 | 说明 |
|---|---|---|
| 1 | **PANEL** | 引擎驱动的琥珀点阵液晶、实时 L/R 电平、`GS OUT` 灯、窗内走带与曲名；右侧八组参数键 |
| 2 | **LCD**（`F` 全屏） | 同一块 741×268 点阵整幅 1:1 缩放，上下两条机身信息带；底部 1–16 通道号受像素密度限制会挤在一起 |
| 3 | **PLAY** | **目录浏览**：目录在前（`Cakewalk/`、`GS_SONGS/`…），`Enter` 进入、`..`/`Esc` 退一层，页脚显示当前目录；曲名取 SMF 内部名；顺序 / 乱序、续播、收藏夹、速度 50–200 %、移调、循环、16 通道静音 |
| 4 | **EQ** | 10 段图形 EQ ±12 dB、实时曲线、6 组预设、直通、前级 + −1 dB 限幅 |

另外还有 **DAC**（采样率 / 位深 / 抖动 / 限幅 / DC / 去加重 / 宽度 / 过采样 + 信号链）与
**DIAG**（引擎吞吐、缓冲占用、xrun、FPS），`TAB` 切换。

## 装到机器上

```bash
curl -LO https://github.com/sipjjeo/sc55-pocket/releases/latest/download/sc55-pocket_3.4.9_arm64.deb
scp sc55-pocket_3.4.9_arm64.deb daxiong@cardputerzero:/tmp/
ssh daxiong@cardputerzero 'sudo dpkg -i /tmp/sc55-pocket_3.4.9_arm64.deb'
```

装完 APPLaunch 里出现 **SC55 Pocket**。ROM（版权，需自备 v1.21 套件）放进
`/usr/share/APPLaunch/share/sc55-rom/`；`.mid` 放进 `~/sc55-midi/` 任意子目录，PLAY 页就是一棵可进出的目录树
（`Enter` 进目录、`Esc` 退一层、`R` 重扫当前目录）。整库替换：`tar -czf x.tgz -C <本地Roland目录> .` 上传后
`tar -xzf x.tgz -C ~/sc55-midi` 即可，目录结构原样保留。

## 曲库怎么管（MIDI）

**库在哪**：`~/sc55-midi`（首次启动自动创建，`--midi-dir DIR` 可改）。它的**每个子目录**就是 PLAY 列表里的一个文件夹，所以整套收藏的目录结构原样保留：

```
~/sc55-midi/
├── Cakewalk/          ← 进去就是这个目录里的 .mid
├── GS_SONGS/
├── SC-8850/
└── favorites/         ← 保留名：收藏列表
```

| 想做的事 | 做法 |
|---|---|
| 加几首 | `scp 曲子.mid daxiong@cardputerzero:~/sc55-midi/` → PLAY 页按 `R`，几秒内出现 |
| 加/换整套（保留子目录） | 电脑上 `tar -czf roland.tgz -C "<本地目录>" .` → 传到 `/tmp` → 设备上 `mv ~/sc55-midi ~/sc55-midi.old && mkdir -p ~/sc55-midi && tar -xzf /tmp/roland.tgz -C ~/sc55-midi`（用 `mv` 不用 `rm`，一条命令即可回滚） |
| 删几首 | `rm` 掉文件或整个目录，回 PLAY 按 `R`；目录永远不会被当成曲子播 |
| 整理成分目录 | 随便建子目录，几层都行，`Enter` 一层层进、`..` 或 `Esc` 退 |
| 只放爱听的 | 选中曲目按 `B` 加入 `favorites`，按 `V` 只看收藏 |
| 曲子名不对 | 列表显示的是 **SMF `meta 0x03` 内部曲名**（Shift-JIS / GBK → UTF-8），与文件名无关；文件里没写曲名才回退文件名 |
| 排序与上限 | 目录在前（琥珀色、带 `/`）、文件在后，各自按字母序；单个目录视图最多 512 条（含目录与 `..`） |
| 认哪些文件 | 只认 `.mid` 与 `.kar`，同目录里的封面、歌词、说明文件一律忽略 |
| 旧的 358 首哪去了 | 仍在 `/usr/share/APPLaunch/share/midi`，只有在 `~/sc55-midi` 为空时才会被扫到 |

## 快捷键（一颗键一个身份）

3.4.8 把方向放在 `W A S D` 上，可这颗键盘的固件早就把 `fn+A/S/D/W` 翻成 静音 / 音量− / 音量+ / 上一首
—— 同一颗键两个身份：拇指压着 fn 想调音量，光标却动了；想挪光标，音量被改了。3.4.9 用一条规则根治：

> **按住 fn 不再改变任何键的含义。一颗键只做一件事。**

音量/静音/亮度各自独立成键；中英切换从 `I` 挪走（那个位置是 `fn+I` 亮度）；循环/液晶页从 `L` 挪到 `O`
（那个位置是 `fn+L` 翻页）；`fn+K` / `fn+N`（HOME/END，压在 `N` 上）直接不响应。

**全局（任何页面）**

| 键 | 作用 |
|---|---|
| `W` `A` `S` `D` | 上 / 左 / 下 / 右，**不用按 fn** |
| `Q` | 播放 / 暂停 |
| `Z` / `E` | 上一首 / 下一首（跳过目录） |
| `N` / `M` / `TAB` | 上一页 / 下一页：PANEL → PLAY → EQ → DAC → DIAG |
| `,` / `.` | 音量 − / +（5 % 一档，带 OSD） |
| `/` | 输出静音 / 解除 |
| `F` | 全屏真机面板（再按回面板） |
| `C` | 循环液晶配色主题 |
| `Y` | 中 / 英界面切换 |
| `G` | GM Reset（拉回 GM1 基线） |
| `H` | **键位说明浮层**：当前页能用的键 + 上一颗键的 raw code，不用猜 |
| `fn+U` / `fn+I` | 背光 +10 / −10 %（15–100 %，持久化） |
| `Esc` | 离开当前页；在 PANEL **长按 0.8 秒退出** |

`fn` 组合在固件里照旧存在，应用只是与它对齐：`fn+A` = 左、`fn+S` = 下、`fn+D` = 右、`fn+W` = 上、
`fn+Q` = 播放暂停、`fn+E` = 下一首、`fn+L` = 上一页、`fn+M` = 下一页。确实要回旧行为（`fn+S` `fn+D`
`fn+A` 调音量/静音）就用 `SC55_FNLEGACY=1` 启动。

**PLAY（曲库浏览）**

| 键 | 作用 |
|---|---|
| `W` `S` / `↑` `↓` | 选行（超过第 7 行自动滚动） |
| `Enter` | 目录：进入 · 文件：加载并播放 |
| `..`（每个子目录第一行） | 返回上一层 |
| `Esc` | 退一层；已在库根则回 PANEL |
| `Space` / `Q` | 播放 / 暂停 |
| `A` `D` / `←` `→` | 后退 / 前进 3 秒 |
| `1` … `9` | 静音 / 取消静音第 1–9 通道 |
| `O` | 循环 `LOOP` ⇄ 单次 `ONCE` |
| `P` | 顺序 `SEQ` ⇄ 乱序 `SHUF` |
| `X` | 续播 `AUTO` ⇄ 放完停 `HOLD` |
| `B` | 收藏 / 取消收藏当前行 |
| `V` | 全列表 ⇄ 只看收藏 |
| `R` | **重扫当前所在目录**（不用重启） |
| `+` / `−` | 速度 50–200 %（5 % 一档） |

**PANEL / LCD**：`W` `S` / `↑` `↓` 选参数行（PART/LEVEL/PAN/REV/CHO/KEY）、`A` `D` / `←` `→` 实时改并下发
GS SysEx、`Enter` 等同 `→`、`Space` GS Reset、`+` `−` 音量、`O` 切换 8 页液晶、LCD 页方向键平移 741×268。
**EQ**：`A` `D` 选频段、`W` `S` 调 ±0.5 dB、`P` 换预设、`Enter` EQ 开关。
**DAC**：`W` `S` 选行、`A` `D` / `Enter` 改值。

任何页面按 `H` 都能看到这份表（自动只列当前页），浮层底部还会显示「上一键 code → 动作」，
键帽对不上时一眼就能核对。

## 版本要点

- **3.4.9** **按键不再打架**：按住 `fn` 不再改变任何键的含义，方向（`W A S D`）和键盘固件吐出的媒体键
  不再抢同一颗键。具体：`fn+A/S/D/W` = 左/下/右/上（原来是 静音/音量−/音量+/上一首）；音量搬到 `,` `.` `−` `=`，
  静音搬到 `/`，中英搬到 `Y`，循环/液晶页搬到 `O`，`fn+K` `fn+N`（压在 `N` 上的 HOME/END）不响应。
  新增 **`H` 键位说明浮层**（按页给表 + 显示上一颗键的 raw code）；`SC55_KEYMON=1` 打印所有键码。
  自测 **A28** 覆盖整套规则（媒体码 ↔ 字母等价、废弃键、新键、浮层），`--accept` 30 PASS。
- **3.4.8** **闪烁彻底消掉**：不再 50 fps 整屏重刷，只推真正变化的行（静止 = 0 次写，播放 ≈ 33 行/秒，
  原先 8500 行/秒）；每 120 ms 抽查一次画面，被启动器挂件/桌面时钟盖住就立刻重推覆盖。
  **方向键不用再按 `fn`**：`W A S D` = 上左下右，`N` / `M` = 上一页 / 下一页，`Q` = 播放暂停，
  `Z` / `E` = 上一首 / 下一首；`SC55_AUTOPLAY=1` 会自动下潜到第一个有曲子的目录播放；自测新增 **A28**
- **3.4.7** **目录浏览**：列表目录在前、`Enter` 进入、`..` / `Esc` 退一层、页脚显示当前目录；
  `R` 重扫当前所在目录；曲库根固定为 `~/sc55-midi`，旧路径只作空库兜底；自测新增 **A27** 覆盖整条导航链；
  `fn+W` / `fn+E` 上一首/下一首**自动跳过目录**；README 新增「曲库怎么管」与按页面快捷键表
- **3.4.6** 液晶全屏页底部提示跟随界面语言（英文界面不再混中文）
- **3.4.5** 主面板液晶窗永不空白（标定不再当闸门）、待机玻璃、面板窗恒为真机面板
- **3.4.4** 背光守护（修"自动黑屏但还在放"）、`fn+U` / `fn+I` 调亮度
- **3.4.3** 1:1 点阵液晶：整幅面积平均 + 三值化，默认琥珀配色
- **3.3.x** 默认顺序播放、乱序、收藏夹、SMF 曲名、fn 组合键对齐官方布局

完整按键表、构建方式与已知限制见上文英文部分（同一份 README）。

## 许可

`vendor/gs55` 与上游同 **GPLv2+**；本项目其余代码 **GPLv2+**。SC-55 / Sound Canvas / GS 为
Roland Corporation 商标，本项目与其无隶属关系。